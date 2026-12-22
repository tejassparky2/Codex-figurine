# Judge: what the owner circles (built from his 144 circles + docs/CIRCLE_LOG.md)

Each numbered item shows ONE spot, three tiles, same camera: LEFT bare clay (the sculpt) | MIDDLE the paint, same zoom | RIGHT the paint, 3x wider.
Blue corner ticks mark the middle: judge the paint inside and just round the ticks; the rest is context. Flat filament colours; 0.4 mm nozzle.
FAULT when at the spot you see:
1. LEAK: a colour past the sculpted line into the neighbour part (hair on skin, skin on hair / clothes, gold on skin, clothes colour on a hand).
2. BARE EDGE: a strip between the paint edge and the sculpted fold left in the neighbour's colour (skin rim along hair, brow / lash / collar / jewel wall left skin).
3. JAGGED: saw-teeth, steps, notches, frayed boundary where the sculpt shows a smooth line (hairline, beard, brow, cuff, hem).
4. OFF THE CLAY: paint edge not on the sculpted line of the clay tile, or sculpted clay (strands, brow ridge) sticking out past its paint.
5. SPECKS: dots, slivers, thin lines of a wrong colour inside another colour.
6. WRONG PART: a whole sculpted part in the wrong colour (thumb in clothes colour, bangles skin, a tooth skin, lips black).
7. FACE: eye white not a clean shape, iris not round, doubled catch-light, ragged / spiky lash, brow ragged or uneven, teeth not one clean band,
   moustache / beard thin, broken or with skin gaps.
OK when the paint is clean: smooth edges on the sculpted lines, no stray colour. Shading and clay facets are not faults. Faults far from the ticks do not count.
Write answers.json: {"<no>": {"fault": true|false, "type": "leak|bare edge|jagged|off clay|speck|wrong part|face|none", "sure": 0-3, "why": "<= 12 words"}} for EVERY item.
With art_vs_model.jpg (approved art | model front): also list under "regions": [{"what": "...", "art": "colour", "model": "colour"}] every part whose colour differs from the art.
