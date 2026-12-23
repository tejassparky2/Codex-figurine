---
name: face-lines-check
description: Before ANY print file or face picture goes out, run scripts/qa/face_lines.py on every face, open the sheet and answer every row; check_ready.py --faces refuses the file otherwise
metadata:
  type: feedback
---

Every face is looked at place by place (hairline, lashes, inner eye corners, lip line, mouth corners) with `scripts/qa/face_lines.py --report --sheet`; each row repaired or answered in writing, then `check_ready.py --faces R.json`.

**Why:** owner 2026-12-24 drew 8 circles on the scarf lady's face after every check had passed: "Now fix them quickly and make sure from next all get catch". I had looked at the face too small (25 px a mm) and passed torn edges of 0.1-0.2 mm.

**How to apply:** also before sending a face PICTURE, not only the file. The list has many harmless rows: it is there to make me look. Repair with `scripts/auto/poly_paint.py` (draw the patch, smooth edge cut in); his circles on a screenshot become places with `scripts/qa/circle_spots.py`. Mouth corners follow the approved picture (dark = black). Related: [[face-against-art]], [[no-open-rows-before-sending]], [[log-every-circle]].
