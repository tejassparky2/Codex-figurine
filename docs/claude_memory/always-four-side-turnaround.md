---
name: always-four-side-turnaround
description: Every figurine delivery includes a four-side turnaround render, front/right/back/left, without being asked
metadata:
  type: feedback
---

Deliver a **four-side turnaround** — front, right, back, left — with every
figurine, every variant, as standard. Tejas asked for it as a standing rule
("4 side render of both always"), not a one-off.

**Why:** the customer is buying an object they will see from every side, and a
single hero angle hides exactly the places that go wrong — the back of an
apron, a seam, a colour that only appears in profile. The back view is what
killed Meshy's barista and it was only visible because a back render existed.

**How to apply:** use `projects/barista/sheet.py` as the pattern. The one thing
that must not be skipped: **lock a single lens across all four views**. Fitting
each angle separately makes the figure a different size per frame, which
defeats the purpose — the customer cannot compare the back to the front if the
back renders 8% larger. Camera and lights orbit together so every face is lit
the same. Hero stills ([[hero-render-recipe]]) are separate and additional, not
a substitute.
