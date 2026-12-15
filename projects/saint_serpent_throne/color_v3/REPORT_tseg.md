# Saint round tseg (Tripo Studio segmentation vs r9b). Saved by the coordinator. Commit 92d6377. Renders only.
Recommendation: HYBRID = Tripo's ownership of surfaces (coils whole on the cobra) on the r9b shape/colours/pot, seat block moved to the cobra,
one front-to-back sliding joint. Final: work/tseg_saint.npz, tseg_cobra.npz, tseg_pot.npz; script work/tseg/tseg_run.sh; NOTES_v3 "tseg".
| Row | r9b | Tripo as exported | Hybrid |
|---|---|---|---|
| Assembly saint/snake | 0.0 mm3 | FAIL >= 1055 mm3 overlap every direction | PASS 0.0 mm3 (0.5-40 mm, pushed straight back) |
| Pot slide | 0.144 | FAIL 24.3 | 0.012 / 0.002 |
| Stops saint / cobra+base / pot | 2 / 1 / 0 | 2 / 0 / 0 | 1 / 0 / 0 (tilt -45, window 56.09-71.38, red -> black) |
| Hand-painting | 0 | 0 | 0 |
| Walls < 1.2 mm saint / cobra | 93.2 / 190.9 mm2 | 36.1 / 30.9 | 149.6 / 74.3 (0.4 / 0.7 more than 1 mm from the seam) |
| Front px changed vs r9b | - | 523 | 169 (14 above the hem) |
Why Tripo's own split fails: the brown seat block went with the saint (96 % of the 26.9 mm2 blocking area); the coils were not the problem.
Open: glue_fit FAIL on the pot cap (p95 0.87 / 0.82 mm, accepted before); fragile gate not run (due before READY);
rear of both hip coils is orange (389 mm2, same in r9b): owner asked, black?
