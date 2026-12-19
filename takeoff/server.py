"""MCP server `takeoff`: the only two tools the model has. Runs over stdio."""

from __future__ import annotations

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import images, sandbox
from .config import SERVER_NAME

mcp = MCPServer(SERVER_NAME)


@mcp.tool()
def crop_image(image: str, x0: float, y0: float, x1: float, y1: float) -> list:
    """Zoom into a region of one drawing.

    `image` is the drawing name, e.g. "fw_03_Basement Plan.png". x0, y0, x1, y1 are normalized
    0..1000 coordinates of the full sheet image: (0,0) is the top-left corner, x grows to the
    right, y grows downwards. Returns a note with the sheet size, the crop box in sheet pixels and
    the scale of the returned image, then the crop as a PNG of at most 1900 px a side. Small
    regions come back at native resolution.
    """
    try:
        note, crop = images.crop(image, x0, y0, x1, y1)
    except ValueError as error:  # the SDK hides the text of any other exception from the model
        raise ToolError(str(error)) from error
    return [note, Image(data=images.png_bytes(crop), format="png")]


@mcp.tool()
def run_python(code: str) -> str:
    """Run a Python program and return what it prints (stdout and stderr, up to 20000 characters).

    numpy and shapely are available. Every call starts a fresh process, so nothing is kept between
    calls. Limits: 60 s, 4 GB of memory. There is no network and no access to the drawings.
    """
    return sandbox.run_python(code)


if __name__ == "__main__":
    mcp.run("stdio")
