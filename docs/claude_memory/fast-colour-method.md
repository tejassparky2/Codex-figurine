---
name: fast-colour-method
description: DEFAULT way to colour every new model since 2026-12-22 (both styles); docs/FAST_COLOUR_METHOD.md, never skip edge_finish.py
metadata:
  type: feedback
---

Owner 2026-12-22, after two models coloured in one evening: "How was it this quick and good save the method but still there are some uncolored edges".

**Why:** no per-model code: `tex_cut.py` colours the body in 20 s (texture = colour, sculpted fold = edge), named points repair the rest, eyes are cut as shapes. The uncoloured edges came from skipping the last step.
**How to apply:** `python scripts/quick_start.py JOB`, then `docs/FAST_COLOUR_METHOD.md` step by step. Review BEFORE `scripts/auto/edge_finish.py`, compare both eyes and all brows after it, then send. Related: [[quick-pixar-recipe]], [[clay-is-the-target]], [[opus-5-6-measured]].

Before every print file (owner 2026-12-22: "one last check on all angles and all parts zoomed everywhere"): `scripts/qa/zoom_sweep.py`, look at every sheet.
Then `scripts/auto/height_recolour.py` (colours that change by height) and `scripts/print_chain.sh` (painted part -> checked READY file). Files over 30 MiB do not reach his phone: repack the 3MF tighter, same contents. New website order: `scripts/publish_file.py link` before `set`.
