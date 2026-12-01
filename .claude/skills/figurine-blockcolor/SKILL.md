---
name: figurine-blockcolor
description: Flat colour blocks with designed edges on a figurine - contacts and face primitives (free, the default), and Tripo mesh segmentation as the paid fallback (40 credits, owner approval). Use when asked for flat colour blocks, clean geometric seams, smooth designed edges on small objects (buckles, brows, teeth, eyes), or when a texture-guessed edge leaks and cannot be tuned out.
---

# Flat blocks and designed edges

Rules: **`docs/RULES.md`** (4.3-4.10 for what a face and an edge must look like). Tools and their measured
record: `pipeline/README.md` Steps 3 and 7.
Place in the default order:
`JOB.yaml -> intake -> plan -> colour ->` **`contacts pre -> crease cut -> contacts post -> specks`**
`-> soles -> parts -> export -> gate -> preview -> base`.

The owner's request (round 10, family 70th): "do how you do in Blender". A small object is a DESIGNED shape with
its own outline. It is not whatever the texture gave. The default is free and local.

`PY=C:\Users\tejas\.venvs\e3d\Scripts\python.exe`.

## Default (free): contacts and face primitives

```sh
$PY scripts/contacts.py methods                         # the format, and where each method worked or failed
# before the crease cut: grow / proud / cut
$PY scripts/contacts.py apply contacts.json a.npz b.npz --palette palette.json --names JOB.yaml --stage pre
# ... the job's crease cut, ONCE ...
# after it: eyes, lash, teeth, brows, dots from the measured landmarks and the style's ratios (nothing typed)
$PY scripts/face_primitives.py projects/<job>/JOB.yaml intake/measure.json -o face_contacts.json
$PY scripts/contacts.py apply face_contacts.json c.npz d.npz --palette palette.json --stage post
$PY scripts/contacts.py apply contacts.json d.npz e.npz --palette palette.json --names JOB.yaml --stage post
$PY scripts/contacts.py specks e.npz final.npz          # merges undesigned pieces under 1.5 mm2; never touches designs
# measure
$PY scripts/object_score.py check final.npz --palette palette.json --objects objects.json
$PY scripts/circles.py check final.npz --palette palette.json --circles circles.json
```

Each contact names ONE method; there is no default method.

| Method | Use it for | Record |
|---|---|---|
| `primitive` | buckle frame, buttons, teeth crescent, hairline join | worked; triangles are cut exactly on the outline, painted through the front shell |
| `refit` | brow, moustache, teeth: the rough piece replaced by a designed band or pinned crescent | brow wiggle 0.85 -> 0.01 rad/mm in the selftest |
| `grow` | raised features only partly coloured | worked for brows (0.35 mm, 12 deg) |
| `proud` | a thumb or fist resting on a garment | worked; read its base-fit warning on hair |
| `cut` | one clear crease (hand into a pocket) | FAILED on teeth, buckle, thumb; the tool reverts a cut that makes the edge more ragged |

Sub-triangle designs from a 2-D class map (irises, lash lines) go through `scripts/decal_refine.py`. It is the
one copy: the five copies in Codex-figurine job folders are its trimesh original and must not be copied again.

Limits, said plainly: a primitive is flat-projected, so a long shape on a strongly curved surface stretches at its
ends (split it, or use a `stroke` through `points3d`). Brows still need a rough brow colour in the labels.
Glasses, hairline and moustache are not designed from the sculpt yet.

## Owner rules for designed features (RULES.md has the full text)

- Eyes per style: 4.9 (Pixar) and 4.10 (semi-realistic). Never brown, never enlarged, never texture eyes.
- Teeth = one smooth white crescent pinned at the mouth corners; never black, pink or grey in a mouth; no smile
  lines; lips stay skin (4.3).
- Hair, brows, moustache solid and smooth; two-tone hair prints one grey (4.4).
- Glasses: complete solid rims and hinges, nothing frame-coloured on lenses, cheeks or nose (4.5).
- Bindi, tilak, kaala tika, mole: flat paint, never a bump (3.6).
- Smooth edges like the art, cut along the boundary, never triangle sawtooth (4.6).
- Re-fit every number on every new mesh; never reuse another model's millimetres (8.4).

## Paid fallback: Tripo mesh segmentation (40 credits, owner approval first)

Allowed for the people split when ours is poor (RULES 5.6), or when the owner wants one flat colour per
geometric part. The tool is the retired `segment_paint_3mf.py` (code in `scripts/legacy/`, stub at the old path):

```sh
$PY scripts/segment_paint_3mf.py <n>_textured.glb --geometry <n>_geometry.3mf -o seg/<n>_blockcolor.3mf \
   --palette "#2C8B85,#DDA070,#1A1A1A,#F0EFEA" --height 150 --granularity detailed --mixed-frac 0.95 \
   --black-chroma 8 --color-space lab --luma-weight 0.35 --obj --seg-model <v1.0-20250506 | v2.0-20260430>
```
Its output is colorgroup: it is NOT a deliverable. Bring the labels into a working `.npz` and finish with the
default order above (export, gate, preview).

Measured facts that still hold:
- **Try the free route first.** On one model `--black-chroma 8` reached 5.4 % black / 10.4 % white; the 40-credit
  hybrid reached 5.3 % / 10.1 % (EXP-022).
- **Strict block drops any feature with no geometry of its own.** On one model the whole cranium and face came
  back as one part with the hair fused in; hair, moustache and brows went skin-coloured. Logos and printed text
  are texture, not geometry. Say so in the handoff.
- Tripo returns parts in a unit box: map back with ONE global affine and read the match error (`scripts/align.py`).
  `100.00% unclaimed` / `0.0% of faces differ` means the mapping failed and you got the per-vertex result.
- Never call `mesh_completion` / `quick_cap` for colouring: nothing is split, the segmentation is only a label map.
- Segmentation model: `v1.0-20250506` (geometric, API default) or `v2.0-20260430` (semantic, beta). If v1 starts
  failing, switch to v2 (CLAUDE.md "Live API status").

## Then verify, always

`fig.py gate` on the exported files, `verify_3mf.py` on every file, `preview_sheets.py` for the renders. Any
feature this pass dropped is stated in the handoff (see `figurine-colorize`).
