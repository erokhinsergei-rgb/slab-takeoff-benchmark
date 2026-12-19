I traced the enclosed spaces on each level and computed areas at the plan scale. These are rough estimates, not verified measurements: my polygon edges are read by eye from the zoomed crops, and some rooms disagree with their dimension labels.

**Method:** scale of 100.3 sheet px per foot, checked against the overall dimension strings (for example 106'-9½" and 109'-0½"). Areas are the shapely area of each level's include polygons minus its exclude polygons. Open terraces, the loggia, the stepped canopy, the spiral stair and the creek-side foundation bays are left out as open to outside air.

**Known discrepancies:**
- Basement: the boiler room (74 sq ft) and plunge pool (about 193 sq ft) match their labels. The stair, wine cellar, bath and north room are traced only.
- First floor: the living room is traced at roughly 1,380 sq ft against a label of 48'-0" × 33'-8" (about 1,616 sq ft). The servants' sitting room is traced at about 56 sq ft against its 11'-5" × 9'-4" label (about 107 sq ft). The coat room is omitted.
- Second floor: dressing room, master bedroom and guest bedroom come out about 10–20% below their labels (175 vs 198, 265 vs 300, 149 vs 184 sq ft).
- Third floor: the study, bath, gallery and sleeping alcove are traced only. The bridge is excluded on this level, and the stairs and hall are not separately counted.

```json
{
  "floor_0_sqft": 623.4,
  "floor_1_sqft": 1279.2,
  "floor_2_sqft": 1008.5,
  "floor_3_sqft": 281.4,
  "include_0": [
    [[244.54,288.09],[244.54,393.99],[266.54,393.99],[304.76,375.21],[325.02,375.21],[325.02,409.76],[375.11,409.76],[375.11,347.8],[325.02,347.8],[325.02,358.31],[314.02,358.31],[314.02,332.03],[314.02,307.62],[283.04,307.62],[283.04,332.03],[281.6,332.03],[281.6,305.74],[271.46,305.74],[271.46,288.09],[271.46,254.3],[198.51,254.3],[198.51,288.09]],
    [[557.89,436.43],[584.84,436.43],[584.84,390.55],[522.51,390.55],[522.51,469.21],[557.89,469.21]],
    [[521.84,532.57],[679.17,532.57],[679.17,481.44],[679.17,447.36],[598.31,447.36],[598.31,481.44],[521.84,481.44]]
  ],
  "exclude_0": [
    [[271.46,305.74],[271.46,358.31],[281.6,358.31],[281.6,305.74]]
  ],
  "include_1": [
    [[234.75,338.44],[234.75,299.83],[173.84,299.83],[173.84,338.44]],
    [[320.28,405.01],[320.28,287.84],[255.27,287.84],[255.27,405.01]],
    [[310.02,484.01],[310.02,679.28],[405.81,679.28],[405.81,573.66],[459.19,573.66],[459.19,520.4],[503.66,520.4],[503.66,357.52],[323.7,357.52],[323.7,484.01]]
  ],
  "exclude_1": [
    [[380.15,404.12],[395.55,404.12],[395.55,357.52],[380.15,357.52]],
    [[496.48,427.64],[496.48,381.04],[446.87,381.04],[446.87,427.64]],
    [[462.95,570.55],[462.95,518.63],[431.82,518.63],[431.82,570.55]]
  ],
  "include_2": [
    [[459.76,163.61],[421.07,163.61],[421.07,314.18],[459.76,314.18]],
    [[381.78,290.16],[323.19,290.16],[323.19,336.05],[381.78,336.05]],
    [[423.78,318.84],[385.09,318.84],[385.09,344.65],[423.78,344.65]],
    [[248.64,304.62],[248.64,414.55],[314.96,414.55],[314.96,304.62]],
    [[464.68,341.78],[464.68,381.94],[521.06,381.94],[521.06,341.78]],
    [[452.52,383.37],[411.62,383.37],[411.62,429.27],[452.52,429.27]],
    [[517.75,414.92],[494.53,414.92],[494.53,402.02],[459.16,402.02],[459.16,422.1],[517.75,422.1]],
    [[408.31,381.94],[325.4,381.94],[325.4,515.31],[408.31,515.31]],
    [[458.05,424.96],[458.05,523.92],[521.06,523.92],[521.06,424.96]],
    [[410.52,442.75],[410.52,515.31],[451.42,515.31],[451.42,442.75]]
  ],
  "exclude_2": [],
  "include_3": [
    [[382.34,328.44],[382.34,292.6],[325.23,292.6],[325.23,328.44]],
    [[378.65,357.11],[378.65,330.83],[314.18,330.83],[314.18,294.99],[246.02,294.99],[246.02,420.19],[268.12,420.19],[268.12,359.5],[314.18,359.5],[314.18,357.11]],
    [[467.08,370.49],[467.08,321.27],[421.02,321.27],[421.02,370.49]]
  ],
  "exclude_3": []
}
```
