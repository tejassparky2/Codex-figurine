---
name: studio-pixar-prompts
description: "The live Yours3D studio's Pixar/signature figurine prompts live in yourideas3d/lib/ai/render.ts (PIXAR_BASE + PROMPTS); figurines/scripts/generate_render.py does NOT match them yet"
metadata:
  node_type: memory
  type: reference
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-17T18:54:00.751Z
---

**Source of truth:** `yourideas3d/lib/ai/render.ts`, `PIXAR_BASE` + `PROMPTS`, around lines 52-88. The prompts were passed to this project on 2026-11-18 by the "YourIdeas3D website build" Claude session.

**Studio pipeline:**
1. removeBg on the photo.
2. gpt-image-2 edit at quality "medium" with STEP 1, the DreamWorks-style render. It asks for:
   - a head about 45-50% of the figure;
   - beards as a solid sculpted volume, never stubble;
   - single-colour clothes with only a gold or silver border;
   - a white background, no base or text, and the closing words "simple standing pose".
3. gpt-image-2 edit at quality "low" on that result with STEP 2: "now try changing the proportions - head should be larger about 40% of image, and body smaller. DO NOT CHANGE ANYTHING ELSE".

Customer notes go on a new line at the end of STEP 1.

**POSE-LOCK variant** (hugs, garland exchange, a pet in the lap): replace "simple standing pose" with "Keep the EXACT same pose, positioning and composition as in the source image — this is a restyle, not a re-pose: <pose>. Do not re-stage, separate, or straighten the subjects into a standing pose." STEP 2 then becomes the "ONLY enlarge each person's head to about 40%... keep the exact same pose" version.

**As of 2026-11-18, `scripts/generate_render.py` has an older, different `pixar` + `proportion_fix` text.** It says "Pixar-style vinyl figurine", "arms relaxed at the sides" and quality medium for both passes, so it does not match the studio. Ask the user before changing it.

**Rules from the owner:**
- Do not reword the studio render prompts without asking.
- Never run paid fal or AI tests without explicit approval. ChatGPT in the user's own browser is not a paid API call.

**Known weakness:** "large animated eyes" lost the likeness of an older man whose eyes narrow when he smiles. A possible tweak, not yet adopted: "animated eyes that keep the person's real eye shape and smile squint".

**Likeness fix that worked (velvet_blazer_gta, 2026-11-27, customer "face to match more"):**
1. In ChatGPT, attach a 3x upscaled crop of the real face together with the current render. Spell out the face: its shape, eye shape and smile squint, nose, teeth, hair length.
2. That step gives a strong likeness, but the face comes back photoreal with stubble.
3. Send a second message: "Great likeness - keep this exact face... re-render ONLY the head as Pixar, smooth skin, no stubble". That restores the style and keeps the likeness.

Related: [[pixar-style-means-chibi]].
