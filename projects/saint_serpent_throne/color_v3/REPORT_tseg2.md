# Saint round tseg2: print files. Saved by the coordinator. Commit b417f85. SENT to the owner 2026-12-16.
Files (models/print_ready/, local only): Saint-150mm-U1-tilt45-READY 11 h 10, 127.4 g, 1 stop 63.5 mm T3 Red -> Black (10 h 41 in);
Serpent-seat-150mm-U1-tilt45-READY 16 h 22, 216.3 g, 0 stops; Pot-U1-upright-READY 14 min, 1.5 g. PRINT_NOTES.txt has heads + gluing.
| Row | Result |
|---|---|
| Coil backs black | done, 475.6 mm2 |
| Glue fit | PASS all pairs; 95 % within 0.12 mm (pot was 0.87 / 0.82); 0.12 mm inside, 0.03 mm at the visible edge |
| Thin glue edge < 1.2 mm | saint 149.6 -> 90.5, serpent 74.3 -> 49.7, pot 5.5 -> 23.2 mm2 (worse) |
| Pins | 3 for the saint (one way only), 1 for the pot; 9 mm of 1.75 mm filament; pot can still turn ~1 deg |
| Fragile gate with supports | PASS x3 |
| Slice + verify_3mf | PASS x3 |
| fig.py gate | FAIL: no circles.json/objects.json, not sliced by the gate, autocheck spots; the two hem spots checked by the coordinator (renders/tseg2_hem_spots.jpg): same edge as tseg, 0.2-0.3 mm, not printable |
Open: supports touch the glue faces (scrape before gluing); 23 mm2 support marks facing front on the saint; serpent autocheck did not finish;
fragile_gate.py --slice and slice_cli.py do not find the U1 preset since the Orca update (use --gcode-dir).
