# Report, job 83: the rooms and the things of the stage
Branch duet/job83-places, pushed after each place; no pull request, no merge, no paid run. All 13 places stand. Numbers: look.js, folk=0,
main light, worst of the three views; chroma = mean LAB chroma of the three stills; over 60 = largest share of the three.
| place | light | draw calls | triangles | mean chroma | over 60 | rounds |
|---|---|---|---|---|---|---|
| kitchen | day | 125 (181 in the extra back view) | 30,768 | 14.0 | 0.0% | 3 |
| street | day | 147 | 23,038 | 12.0 | 0.0% | 2 |
| airport | day | 53 | 7,250 | 13.9 | 0.0% | 3 |
| bus | night | 50 | 5,998 | 12.1 | 0.0% | 2 |
| office | day | 111 | 10,222 | 13.3 | 0.0% | 3 |
| coffee | evening | 69 | 10,196 | 17.0 | 0.0% | 2 |
| park | day | 38 | 11,592 | 21.0 | 0.0% | 3 |
| bedroom | night | 57 | 3,670 | 13.4 | 0.0% | 1 |
| hall | evening | 43 | 3,826 | 16.6 | 0.0% | 2 |
| hill | night | 18 | 1,278 | 16.3 | 0.0% | 3 |
| square | day | 89 | 21,104 | 12.7 | 0.0% | 2 |
| canteen | day | 53 | 6,104 | 12.7 | 0.0% | 2 |
| field | night | 26 | 4,226 | 17.8 | 0.0% | 3 |
stock.js joins many solids of many colours into one mesh and one ink hull (colour on the vertices, vcMat): kitchen 383 calls/188k triangles
to 125/31k. node check.mjs: all 13 keep the contract. node check.mjs selftest: 9 planted faults, each caught (red); the good place passes.
What still looks cheap, one line a place:
- kitchen: the other side stands in shade in every light (the key light comes from the front); upper cupboards are plain slabs.
- street: house fronts are flat boxes with no depth at doors and sills; the side views end on a flat picture of houses.
- airport: the outside through the glass is one flat picture; the ceiling is plain.
- bus: the six spots must stand in one line in the aisle; seats are plain blocks; the night windows are mostly dark.
- office: rows of desks with plain chairs read a little like a classroom; the town is seen at street height, not from high above.
- coffee: the counter is only at the edge of the front view; the walls are bare.
- park: a large plain stretch of grass in the front view; trees are clusters of balls.
- bedroom: six spots crowd it; the lamp's warm pool lands on the ceiling.
- hall: the coats are boxy; the mirror is hidden behind people in the front view; one wall always in shade.
- hill: the climbing road reads as a ramp; the town and runway are a picture.
- square: its houses are the street's houses again; the water is a turning see-through sheet with drops.
- canteen: as plain as the office; the hatch shows little of the kitchen behind it.
- field: the trees and runway are flat; the grass is very dark at night.
Done differently or missing:
- Park: look.js only stands people, so a seat spot is free ground before a bench and carries seat: [x, y, z]. Weather: place({weather})
  or ?weather=wet on the page (run.mjs passes it); look.js unchanged; stills are dry. Kitchen: other side in K.back with a fourth view
  'back'; things.fridge.move(x); the fridge light (fixed in ink.js) stays off away from the wall. No file outside my list changed.
Not checked: every light by eye (main light for all, plus wet street, wet square, kitchen night; the rest by numbers); things.js by eye
(sizes only, in node); heads cut by things by eye only; check counts fewer triangles than the renderer for the field (2,392 vs 4,226).
