---
name: printproof-3mf-decoder
description: "Printproof (MIT, github SamiSalah221/3mf-to-glb) installed at C:\\Users\\tejas\\tools\\printproof: independent paint_color decoder 3MF -> GLB, and sliced G-code -> as-printed GLB"
metadata:
  node_type: memory
  type: reference
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-04T21:00:38.780Z
---

Installed 2026-12-05 at the owner's request ("Install those opensouce if useful"). It is not on npm (`npx printproof` gives a 404), so it was built from GitHub: commit 1c71fda, `npm ci --ignore-scripts`, then `npm run build:lib`. 355 MB of node_modules live in that folder, outside the repo.

Run:
`node C:\Users\tejas\tools\printproof\dist-lib\cli\index.js in.3mf -o out.glb --pivot original`
- A `.gcode` or `.gcode.3mf` input gives the as-printed model (every bead and layer line).
- `--recolor "1=#hex"` and `.obj` output are also supported.

**Measured on couple r5u bride:** 24 s, the same 1,778,938 faces, and per-colour area identical to our labels to 0.001 %. So it is a valid second opinion on whether the slicer sees the paint we wrote. It also documents the paint subdivision-tree format bit by bit (docs/3MF-COLOR-RESOLUTION-TECHNICAL-SPEC.md in its repo).

Uses:
- a cross-check of delivered 3MFs next to verify_3mf;
- a G-code "as printed" preview to check pauses and head swaps;
- AR previews for customers.

DitherForge (rtwfroody/ditherforge) was looked at and NOT installed. It dithers colours, which makes the speckle the owner rejects on figurines. Related: [[verify-before-declaring-done]], [[previews-in-slicer-colours]].
