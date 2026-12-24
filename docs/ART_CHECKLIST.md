# Art checklist: must pass before ANY Tripo spend

Run it on the **full-resolution** approved image(s) — zoom to 100 %, don't judge from a thumbnail.
Record the result in `projects/<slug>/SPEC.md` (or the job README). If any line fails, fix the art
with a ChatGPT edit ("change X, keep everything else exactly the same"), then re-check every line,
including the faces (edits drift faces).

**Why:** the audit of past jobs found that most paid regenerations were bought in the 2D art:
wrong arms in ChatGPT back views cost 3 extra Tripo runs on one couple; four-finger palms forced a
full H3.5 regeneration on the family job; raised bindis, wispy hair and cropped art each cost runs.
No colouring step can repair these. (`reports/Figurine colouring pipeline improvements.md`,
memories: solid-hair-no-stray-strands, bindi-always-flat-paint, chatgpt-side-views-lose-pose,
tripo-fails-truncated-crops, fix-hands-add-finger.)

## Every image
- [ ] **Fingers counted on every visible hand: 5 each** (thumb included). Write the count per hand.
- [ ] Hands are large enough and not hidden or fused with clothing; any hand that only shows a stub
      will come back as a lump.
- [ ] **No bindi, tilak, kaala tika, mole or skin dot.** Note where each one goes; it is painted
      flat after colouring.
- [ ] **Hair is a solid mass with one clean edge.** No wisps, flyaways, baby hairs, loops.
- [ ] **Beards/moustaches solid**, no stubble or salt-and-pepper speckle.
- [ ] Clothes plain solid colours, borders and trims only (no all-over motifs, buttis, paisleys).
- [ ] The whole figure is in frame: nothing cut off by the image edge or by lettering.
- [ ] Style matches the request (Pixar = chibi: head ~1/3 of height, big round eyes, toy body).
- [ ] Standing semi-realistic couple, any size: each person 6.5 heads tall, body slightly wider, still realistic (not chibi), measured on the art; natural version shown beside it (RULES 3.12).
- [ ] Faces still match the customer-approved likeness after every edit (compare side by side).
- [ ] Baby/child faces: no dimples or creases that will sculpt as dents, unless the owner wants them.

## Multi-view input (only if giving Tripo more than the front)
- [ ] Each extra view made in a **fresh chat** from the approved front only.
- [ ] **Same pose in every view**: who faces whom, where each arm and hand goes — trace every arm
      from hand to shoulder in front and back.
- [ ] Couples turned toward each other or hugging: **front + back only**, or front alone. Never sides.
- [ ] Back view adds nothing (no new hug, no swapped arm).

## Before pressing Generate
- [ ] This checklist passed and is recorded.
- [ ] The owner approved this exact file (approval gate). Its path goes in `projects/<slug>/approved/`.
- [ ] Task id will be written to `tasks.json` the moment it exists.

## Right after Tripo (free checks, before colouring)
- [ ] **In Tripo's own viewer, before downloading: turn it to the BACK, both sides, above, below.** Every arm traced shoulder to hand, 5 fingers per hand, ears, feet, back of hair / clothes / straps. Missing or melted = not accepted: new run with FRONT + BACK pictures (owner 2026-12-23; RULES 3.8b).
- [ ] The same on the mesh: `scripts/qa/model_look.py MESH OUT.jpg --check projects/JOB/model_check.json --people a,b`, close-up of every hand, list filled in.
- [ ] Weld the GLB and count open edges before buying convert_model.
- [ ] Count fingers on the **mesh** for every hand (grey clay render, close-up).
- [ ] No raised dots where bindis/moles were; no hair strands as clay.
- [ ] Face compared with the approved art (front clay render beside the art).
- [ ] Back of the texture checked for colour bleed (e.g. one garment's colour on another's back).

- **Hands from both sides (order 55, 2026-12-24: "it generated him with 9 fingers 5 front 4 behind").** Count each hand over the FRONT and the BACK picture together: 5 fingers in all. Fingers curled round in front = the back picture shows a plain palm. Check again on the Tripo model from behind; repair: `projects/coder_six_arms_order55/ready/v5/h1_palms.py` + `h2_smooth.py`.
