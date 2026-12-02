---
name: man-with-drink-job-status
description: "Man-with-drink (black polo, whisky glass) state on 2026-11-19 night: round 4 coloured with a pink mouth; family job waits on dot colours"
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-20T09:00:26.225Z
---

**Man with drink**, as of 2026-11-19 night:
- **Folders:** figurines `projects/man_black_polo/` and Codex-figurine `claude works/man-with-drink-r4/` (branch claude/man-with-drink-r2, pushed).
- **The customer's target image** is `input/customer_target.jpg`, the round-1 art. Round 2 used a different image, which is why the likeness was poor.
- **Round 4:** 4-view Tripo, task f40b6cef. The side views were edited so his eyes are open. The owner picked it.
- **Delivered (2026-11-20):** `out_r4/Man-with-drink-U1-220mm.3mf`, 220 mm, upper teeth white.
  - The mouth is fully open under the upper teeth (`cut_mouth.py ... 6.0 0.06 0 2.5`), skin inside (black inside was REJECTED: never black in a mouth). The owner removed the pink and rejected the smile creases.
  - Head silhouette matched to the photo (`match_head.py`, `lift_ears.py`). Whisky half full (106 mm). Brows: full sculpted shape painted (trimming them looked bad: raised skin edges).
  - **Current mesh: `cs_match21.npz`**: the mouth was fitted to lines traced on the art (`art_mouth.py`: TPS warp of the teeth/corners onto the art lines plus a crescent cut along them, then `weld_micro.py`). `mouth_compare.py` draws art vs model at the same scale; use it before any mouth change. Grey (silver) inside the gap was REJECTED ("looks bad"), and recessing the teeth crumpled them. Versions are kept in out_r4/versions/ (v19 hollow, v21 artfit). Earlier hollows cs_match13/18/19 did not match the art.
  - `render_outputs.py` renders the EXPORTED 3MF (export before rendering a variant), and now keeps sharp cut rims flat-shaded. Smooth normals drew fake sawtooth spikes.
  - Codex's mouth was tried as cs_match17: its formulas re-applied to our uncut chain. The owner REJECTED it ("not good") and it was reverted the same day.
  - Codex's raw 3MFs are crinkly at triangle level (smooth-shaded renders hide it). Take its formulas, never its vertices.
  - Not sliced or printed.
- **Family #00025 (2026-11-21):** coloured: `projects/family_portrait_compare/output_r2/` (Codex-figurine branch claude/family-00025). All dots black, flat (customer: "paint it like kaala tika"). 4 heads, no pauses; baby's light-blue sleeves and red beads print white for hand-paint.

- **Couple army/doctor (2026-11-20):** coloured, 150 mm (`projects/couple_army_doctor/out/`). Waiting on the green spool choice: shelf has only bright Grass Green; the preview uses dark olive.

**Why:** the session ended for the night. Resume from here.

**How to apply:** ask what the customer said about round 4 and the pink mouth. "Hero render" means the straight front ([[hero-render-recipe]]).
