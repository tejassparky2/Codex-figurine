---
name: face-against-art
description: Every face, animals too, is compared with the approved picture (scripts/qa/art_face.py) before pictures or a print file go out
metadata:
  type: feedback
---

Owner 2026-12-23, dog Muffin, print file already sent: "There so many leaks in dog face why it's not catched?", then "Please match to art trace and color correctly".
**Why:** all checks compared the paint with the clay; nobody compared the dog's face with the approved picture, so a pink strip where the picture has a black lip passed as clean, and I passed a torn nose edge by eye as too small.
**How to apply:** on every face, animals too: `scripts/qa/art_face.py` (lists every patch where the picture shows another colour), repair or answer each row, and show approved picture | model side by side. Trace lips, eyes, nose from the picture, put the edge on the sculpted line. See [[teeth-same-as-art]], [[clay-is-the-target]], [[no-open-rows-before-sending]].
