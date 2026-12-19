I measured the four levels from the plan sheets. The areas are estimates. Several enclosure calls were judgement calls, listed below, and I could not check the outlines against the sheets visually. Areas are polygon areas from the traced outlines, scaled at about 100.5 sheet px per ft.

| Level | Area (sq ft) | What is counted |
|---|---|---|
| 0 Basement | 626.6 | wine cellar, bath, boiler room, the stair room at top left, and the plunge pool with the room and stair above it |
| 1 First floor | 1,709 | living room with dining nook, entry and hatch stair; kitchen; servants' sitting room |
| 2 Second floor | 876.2 | dressing room, upper bath, hall with its stair, master bedroom, both baths, guest bedroom |
| 3 Third floor | 406.5 | study, bath, gallery, stair and sleeping alcove |

Judgement calls that could move the scores:
- **Basement:** I excluded the three foundation bays because they are open to Bear Run on the south. I included the plunge pool because it is walled on all sides. The wine-cellar partition (the thick wall between the double doors) is deducted as a masonry mass.
- **Level 1 entry:** I treated the entry as part of the living room volume, bounded by the wall mass on the east side.
- **Level 2:** I left out the curved stair landing and the bridge. Both look open to the outside, but the landing is a close call (about 7% of the level).
- **Level 3:** the study and gallery are drawn as one connected space.
- **Exclusions:**
  - Basement: the partition.
  - Level 1: the wall stub between living room and entry, plus the freestanding pier at the south end of the living room.
  - Levels 2 and 3: none, because I traced the outlines around the walls instead.

```json
{
  "floor_0_sqft": 626.6,
  "floor_1_sqft": 1709.0,
  "floor_2_sqft": 876.2,
  "floor_3_sqft": 406.5,
  "include_0": [
    [[198.6,254.5],[270.5,254.5],[270.5,306.2],[283.4,308.3],[313.7,308.3],[313.7,333.0],[314.3,333.0],[314.3,357.7],[329.5,357.7],[329.5,346.1],[374.2,346.1],[374.2,410.3],[325.5,410.3],[325.5,377.4],[311.7,377.4],[311.7,382.5],[303.2,386.8],[284.7,392.7],[266.3,393.6],[255.8,392.7],[244.6,392.7],[244.6,368.0],[248.8,367.1],[249.9,357.7],[250.5,337.3],[247.9,333.0],[244.6,333.0],[244.6,287.8],[198.6,287.8]],
    [[520.9,391.5],[584.6,391.5],[584.6,436.4],[558.2,436.4],[558.2,447.1],[575.0,447.1],[575.0,468.4],[520.9,468.4]],
    [[521.6,480.8],[613.3,480.8],[613.3,468.4],[588.3,468.4],[597.6,447.1],[674.2,447.1],[674.2,456.7],[679.0,456.7],[679.0,531.8],[521.6,531.8]]
  ],
  "exclude_0": [
    [[270.3,306.2],[281.2,306.2],[281.2,357.7],[270.3,357.7]]
  ],
  "include_1": [
    [[323.0,328.4],[376.0,328.4],[377.0,356.9],[396.0,356.9],[437.0,358.2],[496.0,356.1],[496.0,425.6],[489.0,425.6],[489.0,500.9],[503.0,500.9],[503.6,520.7],[515.5,520.7],[515.5,630.5],[447.7,630.5],[447.7,684.1],[309.5,684.1],[309.5,583.2],[316.6,583.2],[316.6,565.4],[296.3,565.4],[296.3,480.0],[324.0,481.4],[324.0,407.5],[325.0,381.5],[325.0,364.7],[323.0,364.7]],
    [[182.3,288.4],[197.8,288.0],[201.5,274.0],[239.1,274.0],[239.1,291.8],[234.6,291.8],[234.6,337.7],[182.0,337.7],[182.0,319.4],[182.0,297.6]],
    [[244.9,272.1],[274.4,272.1],[274.4,291.3],[312.7,291.3],[312.7,343.8],[317.2,343.8],[317.2,364.9],[310.5,364.9],[310.5,380.2],[317.9,380.2],[317.9,406.5],[256.0,406.5],[256.0,401.2],[244.9,401.2]]
  ],
  "exclude_1": [
    [[438.6,381.5],[447.4,381.5],[447.4,411.4],[460.0,411.4],[460.0,426.9],[438.6,426.9]],
    [[438.8,565.4],[456.5,565.4],[456.5,583.2],[438.8,583.2]]
  ],
  "include_2": [
    [[249.5,295.3],[271.9,295.3],[271.9,304.1],[322.5,304.1],[322.5,291.5],[380.9,291.5],[380.9,334.4],[334.2,334.4],[334.2,338.7],[322.5,338.7],[322.5,320.5],[313.7,320.5],[313.7,353.3],[378.0,353.3],[378.0,355.9],[424.7,355.9],[424.7,344.5],[385.8,344.5],[385.8,318.0],[441.3,318.0],[441.3,379.1],[325.4,379.1],[325.4,368.5],[310.8,368.5],[310.8,406.4],[301.7,406.4],[301.7,420.3],[268.9,420.3],[257.3,411.4],[257.3,371.0],[249.5,371.0]],
    [[325.4,382.4],[408.2,382.4],[408.2,520.0],[310.8,520.0],[310.8,489.7],[325.4,489.7]],
    [[413.1,383.2],[451.0,383.2],[451.0,429.1],[413.1,429.1]],
    [[413.1,444.8],[450.1,444.8],[450.1,523.3],[410.1,523.3],[410.1,503.6],[413.1,503.6]],
    [[454.1,425.0],[518.6,425.0],[518.6,516.0],[454.1,516.0]]
  ],
  "exclude_2": [],
  "include_3": [
    [[245.3,295.1],[314.3,295.1],[314.3,358.3],[323.6,358.3],[323.6,302.2],[379.7,302.2],[379.7,321.3],[352.1,321.3],[352.1,346.4],[333.7,346.4],[333.7,358.3],[355.8,358.3],[355.8,326.1],[420.3,326.1],[420.3,351.2],[394.5,351.2],[394.5,361.9],[421.2,361.9],[421.2,326.1],[459.9,326.1],[459.9,361.9],[473.7,361.9],[473.7,387.0],[324.5,387.0],[323.6,375.1],[309.7,375.1],[309.7,407.3],[300.5,407.3],[300.5,420.4],[267.4,420.4],[267.4,410.9],[256.3,410.9],[256.3,371.5],[245.3,371.5]]
  ],
  "exclude_3": []
}
```
