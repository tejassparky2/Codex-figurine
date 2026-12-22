---
name: fix-hands-add-finger
description: "For 4-finger Tripo hands, add the missing finger to the original hand; whole SDF replacement hands looked \"twisted\""
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-01T08:27:15.376Z
---

On 2026-11-30 the owner rejected the rebuilt SDF baby hands in family #00025 v6: "Hand don't looks good looks twisted". They looked like flat starfish paddles, with fingers splayed straight, a lump at the wrist and seam rings on the forearm.

What fixed it in v7:
- **Raised hand:** keep the ORIGINAL Tripo hand, which has the natural cupped pose, and add only the missing little finger with `claude works/family-00025/tools/add_finger.py` in Codex-figurine.
  - Write the finger in the hand frame and curl it toward the palm normal. CURL is negative in that script.
  - Find its position from cross-sections (`tools/sections.py`), and mark the new faces red in a check render before trusting it.
- **A hand that must be built from scratch:** use curl about 14 and spread about 0.3, so the fingers sit together and relaxed.
  - Cut at the real wrist, not 5 mm up the forearm.
  - Size the wrist stub to meet the forearm flush, and check the radius profile along the arm axis. Rings mean the stub sticks out of the arm.
- Never Taubin-smooth a boolean wrist seam: it crumples it.

**Why:** an SDF hand never matches the sculpt's style, and every visible seam reads as "twisted".

**Re-posing a whole arm fails the same way (2026-12-01, family 70th, mom's hidden right arm).**
- v1: cut at the elbow, swing it, re-join with a hull. Result: seams, and the palm still faced forward ("twisted").
- v2: smooth bend of 35° plus 65° of pronation, no cut. Result: an elbow bulge and a wavy outline ("still jagged, not right").
- The owner then kept Tripo's ORIGINAL arm.
- What does work is Gemini's method on the family baby arm (`Codex-figurine/neon works/family-00025-v7/01_extract_h35_baby_hand.py`):
  - transplant a genuinely sculpted part from another Tripo generation;
  - hide the join inside clothing (a sleeve, or a garment edge).

**How to apply:**
- Before replacing a hand, try adding to the original. Always look at the hands close up from several sides. See [[verify-before-declaring-done]].
- For a wrong pose, offer these instead of a procedural re-pose:
  - keep the original;
  - transplant a sculpted donor part (Tripo Free Retry costs 0 credits, a single-figure run about 60);
  - regenerate.

**A hand resting on somebody's back, shoulder or waist (owner 2026-12-22, family of 4: "it looks like frog").**
- Five rounds failed: open hand copied from dad, her own fist laid flat, then smoothing it.
- What worked: a hand Tripo had SCULPTED LYING ON A BODY in another of our models (beach couple, his hand on her waist), unrolled and laid on the new back with `projects/family_four_heart/arms_fix/wrap_hand.py` (mirror for a left hand, size factor). No credits.
- Look through our own GLBs for such a hand first; he allows Tripo when we have none.
