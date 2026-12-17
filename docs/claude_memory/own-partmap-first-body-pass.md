---
name: own-partmap-first-body-pass
description: scripts/auto/partmap.py (SAM 3 + texture + clay cut) is the free first body colour pass on new orders; stop tuning it
metadata:
  type: project
---

Built 2026-12-17 on the owner's request ("Yes build it"). Wrong area: couple bust 6.6 % (Tripo colour mode 7.0 %), gown couple held out 5.1 % in one run. 6-7 min, no credits. Faces are poor (beard, eyes, brows, stray gold/white patches).

**Why:** the owner asked "is this better way or we over doing?"; agreed answer = useful start, not a finish; the rounds go into faces.
**How to apply:** on the next new order run it first with prompts taken from the art, then edge cleaning and the face step. Judge it by how many owner rounds the order needs. No more tuning, rented GPU or training before that. Details `docs/PARTMAP.md`. See [[tripo-colour-mode-first-pass]], [[simple-3-step-default]].

Owner 2026-12-18 (after the part map was used on 4 orders on 12-17, "That's why coloring was fast and good recently"): "see how we can tune and improve it more for better results" -> tuning is now OPEN. "If it takes few minutes and giving good quality it's still good. For this mainly quality and improvements first then speed": never cut views / prompts / resolution for time; a change is kept only if it scores better against his approved colours on the other jobs (held out), measured with scripts/qa/partmap_score.py.
