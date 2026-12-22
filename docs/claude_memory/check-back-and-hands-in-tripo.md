---
name: check-back-and-hands-in-tripo
description: Before accepting or colouring any Tripo model, check back, arms and every hand in Tripo itself; anything missing = new run with FRONT + BACK pictures, never a repaired arm
metadata:
  type: feedback
---

Owner 2026-12-23, holding the glued family of 4: "Back is worst from next please check model hands everything in tripo itself if it's not there we will give front and back input to tripo".

**Why:** the front-only model had arm stumps behind; the arms we built and glued on leave a gap at the sleeve and look wrong from behind.
**How to apply:** turn the model in Tripo's viewer (back, sides, above, below) before download; then `scripts/qa/model_look.py --check` and fill in the list (`scripts/quick_start.py` refuses to start without it). Missing part = ask him for a new run (credits) with an approved back picture ([[multiview-gemini-pose-chatgpt-flat]]). Groups glued from parts get a flat base top, no pocket. Related: [[fix-hands-add-finger]], [[check-sides-not-only-front]].
