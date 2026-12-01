# Job: family 70th (6-person Pixar family figurine)

Brief for agents improving the colouring workflow. This folder is data only (no agent edits it).

## Product
- Six people on one base, Pixar/chibi style, 150 mm tall, printed **upright**, split per person and glued on a base.
- Printer: Snapmaker U1, 4 toolheads; colours beyond 4 per part only by pause-and-swap. Deliver Bambu/Orca `paint_color` 3MF.
- Owner rules (see the figurines repo `docs/RULES.md`): zero hand-painting; Pixar eyes = white socket + big black iris +
  white catchlight upper-right + thick upper lash, never brown irises; no black inside mouths, no smile lines; teeth one
  smooth crescent; brows/hair/moustache solid smooth shapes; glasses complete rims, nothing frame-coloured on cheeks/lenses.

## Files
- `art/approved_family70.png`: the approved 2-D art (the only input to 3D).
- `art/render_with_base.png`: the original render with the base.
- `model/h35_b81115a5.glb`: the Tripo textured model (mesh + UVs + the textures below), Git LFS.
- `tripo-texture/`: the textures of the Tripo model, extracted unchanged from the GLB:
  `basecolor.jpg` (colour), `metallic_roughness.jpg`, `normal.png`. The UVs live in the GLB.

## Tripo model (`model/h35_b81115a5.glb`, stored with Git LFS: run `git lfs pull` after cloning)
- Task `b81115a5-2d98-4544-accd-39a1d97ae53f`, Tripo Studio "HD Model" (H3.5 Preview), Ultra mesh, 4K texture,
  Remove Lighting on, PBR on, 5,000,000 polycount, 60 credits, 2026-12-01.
- GLB `model/h35_b81115a5.glb`, 143.6 MB, Git LFS (over GitHub's 100 MB plain-file limit),
  sha256 `87ca2f6315025d308fe94d49c3ea8e833f1d1995fa82b97fcfd30ad12590f5cd`.

## Hashes (sha256)
    ab9eed128405b07f1ec85c71643a3f6275718b6e1676be41ba256b0c3a9d292b *art/approved_family70.png
    f5018920bca232601e347ec8f233b2d8b6e7219713ee8628f1798bd3423e0afb *art/render_with_base.png
    a2fa612796a52af648e0b67c3a12c1a474d6e5d7dd20eb6cf83f0bd755c28506 *tripo-texture/basecolor.jpg
    aeff5c6c024172980a542ef41f6f0bbf3f298745b98f38c082d3f59349e6193d *tripo-texture/metallic_roughness.jpg
    665201a806193e59dc1bec1490c0539d82ac85edbbeb0c8ac869d0db1b9832a2 *tripo-texture/normal.png

## Status (2026-12-02)
Colour round 12 sent to the owner. Measured history and lessons: figurines repo
`projects/family_70th_birthday/color/experiments/LOG.md` (local), `SESSION_LOG.md`, and `docs/WORKFLOW_V2.md`.
