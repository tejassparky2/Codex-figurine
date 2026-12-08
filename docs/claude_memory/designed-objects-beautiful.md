---
name: designed-objects-beautiful
description: "Keychains, name boards, signs, bases etc. must look beautiful - design the picture in ChatGPT first, then build the relief; never a plain box with text"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 5fae27c3-ba11-4497-b57c-ccb48bc875c2
  modified: 2026-12-08T20:37:12.340Z
---

For designed objects (keychains, name boards, logos, signs, pen stands, coasters: the text-image-to-3mf skill), the
owner wants **beautiful designs, not simple ones**. Owner 2026-12-09, after I showed plain OpenSCAD keychain/plaque
templates: "Make beautiful things not simple like this use chatgpt for image".
**Why:** these compete with MakerWorld-style products ("Peoples can make anything ... clickers pen stand name plate
logos"); a black plate with white Arial text does not sell. His own example: a round cobblestone base with standing
red name and a quote round the side, made with Claude in Blender.
**How to apply:** first get a flat-vector design from ChatGPT (owner's account in Chrome) with the print rules in the
prompt (exactly 3-4 shelf colours, no gradients/shading, thick strokes, die-cut outline, keyring hole), then
`image_to_3mf.py` (or `text_to_3mf.py` for plain names) -> `top_view.py` -> `blender_render_3mf.py`, slice. Prompt template and numbers in
`.claude/skills/text-image-to-3mf/SKILL.md` section 0. Plain templates only for fits/mechanical parts.
Public copy of the skill (community, MIT): https://github.com/tejassparky2/Image-Text-to-3mf-Glb (local clone C:\Users\tejas\Documents\Image-Text-to-3mf-Glb); keep both in step.
Related: [[base-no-heart-unless-asked]], [[bases-on-a1]], [[renders-no-props]].
