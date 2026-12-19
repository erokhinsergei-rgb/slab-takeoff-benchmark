I measured each level from the plan crops and computed the areas from the polygons in Python. The polygon edges were read by eye from the crops, so the areas are approximate.

- **Scale:** I took 1/4" = 1'-0" as about 100.5 sheet pixels per foot. That comes from the overall dimension strings.
- **Counted as enclosed:** only spaces with walls or glazing on every side.
  - Basement: wine cellar, boiler room, bath and the stair room.
  - Level 1: kitchen, living room (to the glazing lines), entry/coats and the servants' sitting room.
  - Level 2: dressing room, hall, master bedroom with its baths, guest bedroom, the NE bath and the stair to Level 3.
  - Level 3: study, bath, gallery, interior stair and sleeping alcove.
- **Not counted:** the foundation bays and plunge pool (open to Bear Run) and all terraces, loggia and exterior stairs.
- **Deducted:** the wine-rack masses (basement) and a few piers and a partition (Levels 1–2). Walls are excluded by tracing the polygons to their inside faces.
- **Judgement calls:**
  - The Level 1 entry and living room are treated as enclosed. I assumed a door line at the entry and glazing along the south and east edges of the living room.
  - The servants' sitting room is cut at its south stone wall, not at the full 9'-4" in its label.
  - Level 3 is the smallest and most uncertain, because the gallery's enclosure is unclear.

```json
{
  "floor_0_sqft": 262.4,
  "floor_1_sqft": 1625.4,
  "floor_2_sqft": 920.7,
  "floor_3_sqft": 396.8,
  "include_0": [
    [[198.2,253.8],[271.3,253.8],[271.3,306.3],[281.1,306.3],[281.1,332.6],[314.5,332.6],[314.5,358.6],[329.5,358.6],[329.5,345.9],[374.3,345.9],[374.3,409.8],[325.6,409.8],[325.6,377.3],[311.6,377.3],[311.1,383.2],[284.7,393.7],[244.7,393.7],[244.7,381.8],[247.4,370.2],[250.5,356.5],[248.9,345.6],[250.5,337.4],[247.4,333.3],[244.7,332.4],[244.7,288.0],[198.2,288.0]],
    [[283.5,308.5],[314.2,308.5],[314.2,332.0],[283.5,332.0]]
  ],
  "exclude_0": [
    [[270.6,306.3],[281.1,306.3],[281.1,358.6],[270.6,358.6]],
    [[281.4,333.3],[292.1,333.3],[292.1,358.6],[281.4,358.6]]
  ],
  "include_1": [
    [[255.3,289.5],[313.2,289.5],[313.2,344.1],[322.7,344.1],[322.7,327.7],[376.3,327.7],[376.3,357.8],[436.9,357.8],[493.7,357.8],[500.6,354.3],[515.8,354.3],[515.8,373.5],[496.4,373.5],[495.8,382.3],[495.8,410.3],[496.4,495.7],[503.2,495.7],[503.2,520.9],[515.3,520.9],[515.3,571.4],[456.3,571.4],[456.3,583.7],[450.6,583.7],[450.6,684.1],[304.2,684.1],[304.2,481.3],[323.2,481.3],[323.2,406.9],[313.2,406.9],[255.3,406.9]],
    [[181.6,297.7],[234.8,297.7],[234.8,351.6],[181.6,351.6]]
  ],
  "exclude_1": [
    [[311.1,364.6],[322.7,364.6],[322.7,380.3],[311.1,380.3]],
    [[304.2,565.3],[316.9,565.3],[316.9,583.7],[304.2,583.7]],
    [[439.5,565.3],[456.3,565.3],[456.3,571.4],[439.5,571.4]]
  ],
  "include_2": [
    [[246.9,303.8],[313.2,303.8],[313.2,353.7],[425.3,353.7],[425.3,316.1],[441.1,316.1],[441.1,381.6],[325.8,381.6],[325.8,368.7],[311.1,368.7],[311.1,407.6],[256.9,407.6],[256.9,399.4],[246.9,399.4]],
    [[325.8,381.6],[450.6,381.6],[450.6,522.3],[325.8,522.3]],
    [[455.8,409.0],[473.7,409.0],[473.7,424.7],[518.5,424.7],[518.5,523.7],[455.8,523.7]],
    [[319.0,293.6],[382.7,293.6],[382.7,340.0],[319.0,340.0]],
    [[385.3,318.8],[424.2,318.8],[424.2,341.4],[385.3,341.4]],
    [[339.5,339.3],[374.2,339.3],[374.2,353.7],[339.5,353.7]]
  ],
  "exclude_2": [
    [[411.1,381.6],[415.3,381.6],[415.3,496.3],[411.1,496.3]]
  ],
  "include_3": [
    [[245.6,294.3],[314.5,294.3],[314.5,360.5],[324.3,360.5],[324.3,375.6],[310.0,375.6],[310.0,408.1],[300.2,408.1],[300.2,420.8],[268.0,420.8],[268.0,370.9],[245.6,370.9]],
    [[320.8,297.8],[378.9,297.8],[378.9,320.6],[350.6,320.6],[350.6,345.4],[334.2,345.4],[334.2,351.2],[320.8,351.2]],
    [[324.3,361.6],[473.8,361.6],[473.8,388.3],[324.3,388.3]],
    [[355.7,326.8],[421.0,326.8],[421.0,351.2],[394.1,351.2],[394.1,361.6],[355.7,361.6]],
    [[421.9,328.0],[454.1,328.0],[454.1,361.6],[421.9,361.6]]
  ],
  "exclude_3": []
}
```
