---
name: no-open-rows-before-sending
description: "Never build READY files or send renders while the round's own report still has OPEN fault rows; every round (even face-only) ends with the whole-body B4 sweep"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-13T18:34:12.259Z
---

Never build READY files, and never send "fixed" renders, while the round's own REPORT still lists OPEN fault rows
(couple_green_saree r1j: rows 9-17 + 20 open — stole edges, collar gold, mala outlines, bride back border, neckline —
the detector found them, the crease fixer refused them, and the READY files shipped anyway).

**Why:** owner 2026-12-14, circling collar gold, hairline and face faults on the hero: "So many uncolored edges so
many colors leaks even on dress ... our auto detector not catching? Are you using all those days of things we made on
all previous models?" Face-only rounds (r1k/r1l) never looked at the dress, so known leaks reached the owner again.

**How to apply:**
- Before ANY send: read the latest REPORT's open rows; each must be fixed with the next proven method (no crease ->
  PROVEN C7 designed smooth line; jewellery -> C6 by shape), or named to the owner explicitly as not fixed.
- Every round, even one that changes only brows/eyes, ends with the coordinator's whole-body sweep (B4, T3) of both
  people at 40 px/mm; the hero render alone hides faults until the owner zooms.
- Turn each owner circle into a fixture and prove the checks flag it (T9). Related: [[apply-proven-methods-by-default]],
  [[auto-check-before-sending]], [[measure-colour-rounds]].

Owner 2026-12-21 (scarf lady r8e: "Clearly visible uncolored edges jagged lines why are you not catching it"): bare_edge on the face was HOLD 13.5 mm2 and the pictures still went out; brows were skipped as "accepted". RULE: face pictures go out only when bare_edge on the face box is PASS (or each listed row < 0.05 mm2 and invisible in the zooms); an "accepted" feature is NOT exempt from bare_edge.
2026-12-30 owner: "Make sure everything prints perfectly glues perfectly and swings good then don't say i didn't checked this that". **How to apply:** before a file goes out, check every point yourself (print lines layer by layer, true weight, way in, glue faces, swing with errors) and redesign what fails; the message then says what is true, with at most the one thing only a real print can show. A design that can be tried dry before the glue beats a longer calculation.
