---
name: clean-edges-contour-split
description: Colour edges must be smooth like the art; cut triangles along the boundary (maroon_refine.py), never ship per-triangle sawtooth
metadata:
  type: feedback
---
User (2026-11-18, garland maroon job): "edges are not clean in beard", "mouth should not have black", "compare face with this art all should match smooth with edges".
Per-triangle colouring of a Tripo mesh gives sawtooth boundaries (sliver triangles ~0.5 mm on brows/beard/lips) no matter how labels are smoothed.

**Why:** the client compares the face to the flat ChatGPT art; jagged brow/beard/lip edges read as leaks.
**How to apply:** after painting, run projects/maroon_refine.py — vertex-share field, cut every disagreeing triangle where two filaments' shares are equal (shared edge points, conforming, watertight, same surface). Then export from bust_rf.npz (MESH/LABELS env in maroon_print_files.py). Also: colour from Tripo's texture, not the projected art ([[tripo-texture-not-art-projection]]); inner mouth dark -> red, never black; show a face-vs-art side-by-side before sending. See [[verify-before-declaring-done]].
