I traced the enclosed spaces on each plan and computed the areas from the traced polygons. These are visual estimates from downscaled sheets, so expect roughly ±10% error, not survey accuracy. I have not verified the polygons by overlay against the drawings.

**Method**
- **Scale:** 10.79 overview px per foot, checked against the overall dimension strings on each plan (e.g. 106'-9½" basement, 98'-5" first floor, 107'-5" second floor).
- **Coordinates:** the polygons are in the 0–1000 normalized sheet frame, and each area is the union of the room polygons converted to sq ft.

**Judgement calls**
- **Excluded:** the basement foundation bays and plunge pool (open to Bear Run), the first-floor loggia and terraces, the exterior stairs, the second-floor bridge (open to the stair tower and canopy), and the third-floor terrace.
- **Included:** interior stairs and built-in fixtures, which are not deducted.
- **Not traced:** a small room north of the living room (about 34 sq ft) on the first floor.
- **Label mismatches:** the traced living room (about 1,130 sq ft) is smaller than its 48'-0" × 33'-8" label (about 1,616 sq ft). The servants' room traces to about 71 sq ft against an 11'-5" × 9'-4" label (about 107 sq ft). I kept the drawn geometry rather than forcing it to the labels.

```json
{
  "floor_0_sqft": 369.1,
  "floor_1_sqft": 1522.2,
  "floor_2_sqft": 1000.8,
  "floor_3_sqft": 225.2,
  "include_0": [
    [[244.9,287.9],[244.9,332.2],[250.3,333.4],[249.7,355.5],[245.5,367.8],[244.9,393.6],[255.9,393.6],[255.9,398.5],[266.4,398.5],[266.4,393.6],[280.9,387.4],[296.1,383.8],[311.3,377.1],[325.5,377.1],[325.5,410.0],[374.4,410.0],[374.4,345.7],[329.3,345.7],[329.3,358.0],[313.2,358.0],[313.2,333.4],[314.1,333.4],[314.1,307.6],[282.8,307.6],[271.5,307.6],[271.5,269.5],[260.5,269.5],[260.5,253.5],[198.0,253.5],[198.0,287.9]],
    [[584.4,390.8],[557.9,390.8],[557.9,436.5],[584.4,436.5]],
    [[613.0,481.2],[674.4,481.2],[674.4,447.1],[588.3,447.1],[588.3,468.6],[613.0,468.6]]
  ],
  "exclude_0": [],
  "include_1": [
    [[244.7,270.3],[244.7,406.1],[317.9,406.1],[317.9,364.5],[313.2,364.5],[313.2,291.5],[274.2,291.5],[274.2,270.3],[276.3,270.3],[276.3,253.2],[201.6,253.2],[201.6,270.3]],
    [[173.7,350.9],[234.2,350.9],[234.2,284.0],[181.6,284.0],[181.6,335.8],[173.7,335.8]],
    [[484.2,376.8],[484.2,374.7],[516.3,374.7],[516.3,357.0],[464.2,357.0],[464.2,376.8]],
    [[436.8,360.4],[323.7,360.4],[323.7,481.2],[300.5,481.2],[300.5,565.9],[320.0,565.9],[320.0,660.1],[438.9,660.1],[438.9,565.9],[456.8,565.9],[456.8,578.2],[515.8,578.2],[515.8,520.8],[502.6,520.8],[502.6,425.9],[495.8,425.9],[495.8,383.6],[447.4,383.6],[447.4,414.3],[436.8,414.3]]
  ],
  "exclude_1": [],
  "include_2": [
    [[382.2,288.7],[323.1,288.7],[323.1,333.7],[382.2,333.7]],
    [[424.3,355.1],[439.9,355.1],[439.9,378.8],[525.9,378.8],[525.9,313.4],[465.1,313.4],[465.1,318.0],[385.2,318.0],[385.2,343.9],[424.3,343.9]],
    [[301.4,367.5],[312.7,367.5],[312.7,304.4],[271.9,304.4],[271.9,297.7],[250.2,297.7],[251.1,408.1],[301.4,408.1]],
    [[451.2,383.3],[412.1,383.3],[412.1,429.5],[451.2,429.5]],
    [[408.4,382.3],[323.7,382.3],[323.7,524.2],[408.4,524.2]],
    [[543.3,418.2],[530.2,418.2],[530.2,500.4],[543.3,500.4]],
    [[521.6,409.2],[452.9,409.2],[452.9,522.9],[521.6,522.9]],
    [[451.2,443.0],[410.4,443.0],[410.4,522.9],[451.2,522.9]]
  ],
  "exclude_2": [],
  "include_3": [
    [[356.2,349.5],[356.2,356.6],[394.5,356.6],[394.5,350.4],[421.2,350.4],[421.2,325.5],[356.8,325.5],[356.8,298.0],[321.3,298.0],[321.3,349.5]],
    [[314.4,358.7],[314.4,295.4],[245.3,295.4],[245.3,358.7]],
    [[459.5,361.9],[459.5,325.5],[421.8,325.5],[421.8,361.9]]
  ],
  "exclude_3": []
}
```
