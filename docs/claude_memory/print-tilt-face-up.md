---
name: print-tilt-face-up
description: Owner always prints figurines tilted back ~34.5 deg about X (face up) so tree supports never touch the face
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-22T09:28:52.353Z
---

Owner (2026-11-22, barista in Snapmaker Orca): "always tilt model like this so support won't build on face which causes marks on face". The tilt measured from Orca's size readout (70.19 x 106.954 x 133.532 mm from 70.19 x 53.95 x 150) is **-34.5 deg about X**: the figure leans back, face toward the sky. Same angle as the garland couple on 2026-11-18. Tree supports (auto) then land on the back, cup and arms, never the face. He also paints support enforcers under the shoe soles.

**Why:** support contact on the face leaves marks that are impossible to clean on a 20 mm face.
**How to apply:**
- Plan every job for printing tilted at -34.5 deg: tell him the tilt in print instructions.
- Check the height-swap and pause plans at the TILTED Z, not upright. Tilting moves the colour bands; see [[tilt-breaks-height-swaps]].
- Check that nothing painted ends up under an overhang facing the bed where supports would touch it (face, apron text).
- A file with a fixed number of tool heads and no swaps (e.g. the barista) is unaffected by the tilt.
- 2026-11-27 hiker: owner REFUSED upright ("I want it tilted"); he sliced at -53 deg (0.86 scale). At any tilt > ~5 deg the hiker has 5 colours on the same layers (skin hands, grey mat, navy, blue, black), so no 4-head pause plan existed. Fix offered: merge one colour (mat+scarf -> blue, or straps+shoes -> navy), which leaves ONE pause (T3 -> white). Find the tilted plan first (superseded on 2026-12-01, see below).
- The rule is written for every agent in figurines/CLAUDE.md, Codex-figurine AGENTS.md/CLAUDE.md/FIGURINE-AGENT-PROMPT.md/wedding-u1-skill PLAYBOOK.md.
- 2026-11-28 army-doctor couple: the owner DOES weigh hand-painting against the tilt. Upright needed 297 mm2 of yellow hand-paint; at -39 deg it needed ~480 mm2 plus the ankles. His answer: "if this needs more painting lets print straight only". So always quote the hand-paint area for upright AND tilted side by side, and let him choose. With 5 colours on 4 heads some paint is unavoidable at every angle; this couple's minimum is ~160 mm2 upright and ~400 mm2 at -39 deg.
- **2026-12-01 owner rule (family 70th): "If tilt makes pauses swap not possible we print straight".** So: try the tilt first; if no 4-head pause plan exists at the tilt, plan the part UPRIGHT instead and say so. Multi-person models are split per person and glued on the base (local segmentation or Tripo segment, whichever works better). See [[minimize-hand-painting]].
