# Round r3n (2026-12-16): eyes of both people reworked (owner: "Bust both bride and groom eyes need rework")
State: renders sent, waiting for the owner's OK. NO print files. Only the eye areas changed (labels elsewhere = r3m). Both parts watertight, 1 body.
| What | Before (r3m) | Now | How |
|---|---|---|---|
| Groom iris | r 1.55 mm, ~57 % of the eye width, ragged edge | r 1.30 = the SCULPTED disc, 46 / 50 % (art ~45 %), true circle cut | `tools/n1_eyes.py`, `pipeline.conforming_cut.split` on the signed circle |
| Groom lash | 7.2 / 6.4 mm2 thick band | 2.8 / 2.4 mm2 thin line (0.45 mm on the lid underside, pointed at both corners) | n1, geodesic band from the eyeball/lid edge |
| Bride iris | r 1.02, centred on its dish, white on both sides in the hero view | r 1.30, right edge kept on the sculpted edge, grown toward him (art: iris touches that corner) | n1 |
| Bride lower lids | sculpted comb of tiny lashes | smooth lid | `tools/n2_rim.py` 1.25 (biharmonic + Laplace fill; 0.75 left a ridge) |
| Bride upper lash | - | unchanged (r3m band) | |
Measured first with `tools/meas.py` (scripts/eye_opening.py). `tools/n3_finish.py` limits label changes to the eye boxes (it caught a 0.05 mm2 white speck in his brow from the traced face set) and removes crumbs < 0.05 mm2.
Failed: tracing the bride's opening on the r3m mesh (r3k mesh used, faces matched by centre); lash 0.30 mm read as no lash.
Not run: eye_rules.py, autocheck, B4 sweep, fragile gate, pause plan. Seen, not touched: ragged saree edge and a blouse hem on her back (left / back view).
Before READY: remove 646 zero-area faces (bride), eyelid self-crossing check, pause plan, fragile gate, glue fit, Terracotta Orange stock, ~957 mm2 gold by brush.
