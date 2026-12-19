"""Run model-written Python with no network and no view of this repository."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

MEMORY_BYTES = 4 * 1024**3
CPU_SECONDS = 60
WALL_SECONDS = 60
MAX_OUTPUT_CHARS = 20_000
MAX_FILE_BYTES = 64 * 1024**2


def _python_prefixes() -> list[str]:
    """The venv, the base install, and any alias path the venv's python link goes through."""
    prefixes = [sys.prefix, sys.base_prefix]
    link = Path(sys.prefix) / "bin" / "python"
    while link.is_symlink():
        link = link.parent / os.readlink(link)
        prefixes.append(str(link.parent.parent))
    return [p for p in dict.fromkeys(prefixes) if not Path(p).is_relative_to("/usr")]


def command(python: str = sys.executable) -> list[str]:
    """prlimit + bwrap command line. The program is read from stdin."""
    binds: list[str] = []
    for path in ("/usr", *_python_prefixes()):
        binds += ["--ro-bind", path, path]
    for link in ("/bin", "/lib", "/lib64", "/sbin"):  # merged-/usr systems
        if os.path.islink(link):
            binds += ["--symlink", os.readlink(link), link]
        elif os.path.isdir(link):
            binds += ["--ro-bind", link, link]
    return [
        "prlimit", f"--as={MEMORY_BYTES}", f"--cpu={CPU_SECONDS}", f"--fsize={MAX_FILE_BYTES}", "--core=0",
        "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
        "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "HOME", "/tmp",
        "--setenv", "LANG", "C.UTF-8",
        "--setenv", "OPENBLAS_NUM_THREADS", "1",  # thread stacks would eat the address-space limit
        # tmpfs comes first so that a venv kept under /tmp still shows up on top of it
        "--tmpfs", "/tmp", *binds, "--proc", "/proc", "--dev", "/dev", "--chdir", "/tmp",
        python, "-I", "-",
    ]  # fmt: skip


def _cap(text: str) -> str:
    if len(text) <= MAX_OUTPUT_CHARS:
        return text
    return text[:MAX_OUTPUT_CHARS] + f"\n[output cut at {MAX_OUTPUT_CHARS} characters]"


def run_python(code: str, timeout: float = WALL_SECONDS) -> str:
    """Run `code` in a fresh sandboxed process and return stdout and stderr."""
    # Output goes to a size-limited file, so a runaway print loop cannot fill the server's memory.
    with tempfile.TemporaryFile() as out:
        note = ""
        try:
            done = subprocess.run(
                command(), input=code.encode("utf-8", "replace"), stdout=out, stderr=subprocess.STDOUT, timeout=timeout
            )
            if done.returncode:
                note = f"[exit code {done.returncode}]"
        except subprocess.TimeoutExpired:
            note = f"[stopped: time limit of {timeout:g} s]"
        out.seek(0)
        text = _cap(out.read(4 * MAX_OUTPUT_CHARS + 4).decode("utf-8", "replace"))
    return "\n".join(part for part in (text.rstrip("\n"), note) if part) or "[no output]"
