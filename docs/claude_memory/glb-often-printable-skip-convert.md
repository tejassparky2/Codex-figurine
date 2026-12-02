---
name: glb-often-printable-skip-convert
description: "Weld Tripo's textured GLB and count open edges before paying for convert_model — it is often already watertight"
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-10-19T08:49:17.223Z
---

Tripo's textured GLB is documented in `gen_textured_for_color.py` as unprintable
("many shells, thousands of open edges"). On the navy shirt man (19 Oct 2026)
that was false: welding by vertex position gave **0 open edges, 1 body, 131
non-manifold** — the same sliver count the paid `convert_model` output carries —
and `verify_3mf.py` passed it through trimesh.

Stage 3 makes two paid Tripo calls. The second (`convert_model`) can often be
skipped entirely. Welding and counting edge use is free and takes seconds.

Taking geometry from the GLB also removes the nearest-vertex colour fusion,
since colour and geometry become the same mesh — face colours quantise straight
to the palette and matched `palette_from_input --from-model` to within 0.06%.

**Why:** Tripo generation is the only expensive step in the whole pipeline.

**How to apply:** before running `convert_model`, weld the GLB and count open
edges; only pay if it is genuinely broken. Full detail in EXP-070 of
`docs/auto_coloring.md`. See also [[tripo-fails-truncated-crops]] and
[[figurines-live-api-status]].
