# Family #00025 glasses v7: ONE piece on tree supports, Bambu A1 (2026-12-03)
Owner: "I want one piece let the tree support build but frame should be strong to survive removal".

**Print:** `Family-00025-glasses-v7-Bambu-A1-print-1set.3mf` (dad + mom pair, one piece each). About 2 h, 8.2 g.
A1 0.4, Textured PEI, 0.12 mm, tree supports (plate only), support blockers painted on the visible front and the lens
walls, enforcers on the hidden back away from the lenses. Pairs lie tilted 60 deg face up. Do not re-arrange.
`Family-00025-glasses-v7-1set.3mf` = the same plate without slicer settings.

| | v4 (printed, failed) | v7 |
|---|---|---|
| weakest rim section | dad 2.89, mom 2.72 mm2 | **dad 3.76, mom 3.97 mm2** |
| supports on the visible front | yes | **0** |
| supports trapped inside a lens | - | 0.4 mm (noise) |
| unsupported overhang summed (gcode_overhang) | 268 mm2 | 11.1 mm2 (strict check still FAIL 5: worst layer 1.25 mm past the one below, limit 1.0) |
| Bambu warning | empty | empty |

Removal: cut tree branches at the trunk with flush cutters, then peel the tips off the hidden back. Do not twist the
frame. Not printed yet. Chosen from 17 sliced plates (`candidates*/trial_*/row.json`): standing / upside down / tilt
30-60, blockers, enforcers, enforcer margin. Made by:
`export7.py out --candidates --enforce --enf-margin 3 --only tilt60` then `trial7.py`.
