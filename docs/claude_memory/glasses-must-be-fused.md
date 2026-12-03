---
name: glasses-must-be-fused
description: "Glasses must be strong before ANY print file goes out: slim rims like the r3 print (~1.2-1.3 mm face-on), joined to skin near the face; separate pairs print standing up with separate arms; never a thickness comparison alone (family #00025 v11 broke, 26 h print)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-03T08:59:05.339Z
---

Owner, 2026-12-02: family #00025 v11-neon broke at the glasses while the tree supports were removed, losing a 26-hour
print. The owner had asked beforehand to make it "strong as the previous model". The check only compared frame
thickness with the earlier r3 print and said OK; nothing was reinforced.

The owner's reference for "strong and good" is that earlier **r3** print:
- rims about 1.2-1.3 mm wide face-on;
- partly fused to the face;
- glossy, printed upright as part of the figurine.

**Why:** thin rims (0.7-1.1 mm) standing off the face, with supports touching them, snap. The owner also rejected
frames that are wide face-on ("frame should not be very wide in front") and the textured-plate pattern on a front
that was printed face down.

**How to apply:**
- **Glasses printed as part of a figurine:** use `projects/family_70th_birthday/color/glasses_fuse/fuse70.py`.
  - Rims at least 1.25 mm wide face-on and 1.6 mm deep.
  - Join rims to SKIN only (or to same-colour brows), where the face is within 1.8 mm: 0.5 mm back from the lens
    openings, not on the outer quarter of each side.
  - Arms at least 1.5 mm thick.
  - Then run the topology repair before export.
  - Check 3/4 renders for eye corners hidden by the joins, and for lashes swallowed into the rim.
- **A replacement pair, printed separately:** use `projects/family_portrait_compare/new_frames/build4.py` and
  `export4.py` (v4, 2026-12-02).
  - The one-piece v3 printed and BROKE ("no depth or strong"). It was 2 mm deep, touched the face over only 26-30 mm²,
    and was 0.95 mm wide at the lower inner corner by the nose.
  - v4 adds:
    - rims at least 3.2 mm deep, the back following the face wherever it is within 3 mm (61-64 mm² of glue contact);
    - thin spots widened to 1.25 mm face-on;
    - arms 2.2 x 2.75 mm or more;
    - a bigger hinge block.
  - Measure with `rim_sections.py` (weakest cross-section, aim for at least 2.7 mm²), not a face-on projection.
  - Slim traced rims and a curved front; the outline seen from the front stays slim.
  - Separate arms on a wide joint block (glue face about 2.6 x 2.5 mm).
  - The front prints STANDING UP, never face down on the textured sheet. Arms print on their bottom edge.
  - Arms run over the hair to the ear (glue hidden on black).
  - Cover any old joint marks.
- **Supports on figurine glasses (2026-12-02, grandpa: "strong enough to survive support and shipping?"):**
  - Check where the slicer's tree supports actually touch: slice with supports, `tools_ac/support_contacts.py`,
    then `tools_ac/support_joined.py` (is the frame joined to the head at each touch?). Old grandpa: 43 % joined;
    the 200 touches under the upper rims, inside the lenses, were all on free rim.
  - Fix by JOINING, black and hidden behind the frame: `GMAX_ARM=5 GMAX_LOW=4 GMAX_UP=4 fuse70.py` (arms to the
    head, lower rims to the cheeks, upper rims to the brow line; never the outer ends, which showed as black "wings"
    in 3/4 views). Arm joins must not show through a lens (the boy got a blue bar across each eye; now clipped).
  - Do NOT add self-supporting fins under the frame: 45-60 deg fins coloured as skin/hair (EXP 2026-12-02) made
    skin curtains under the lenses and skin dots on the rims. The Tripo frames stand 2-5 mm off the face.
  - Fable, same night: r3 survived because it was printed TILTED face-up (supports missed the glasses); its rims were
    free rings, 12-17 % joined. For the lens tops: a flat frame-colour lintel under each upper rim + support blockers
    (`paint_supports`) -> grandpa 99 % of touches on joined frame, lens tops bridge <= 11.3 mm. Blockers ALONE fail.
- **Fragile parts gate** (owner, 2026-12-02: "add the gate ... find and make it strong"; READY 2026-12-03): `scripts/fragile_gate.py` (or `fig.py gate --fragile --slice`) +
  `scripts/fragile_fix.py` (EXPERIMENTAL: merges brows into the rim with black, visible from the front; owner OK on
  renders first). Full history, what worked, what failed, thresholds: `docs/FRAGILE_PARTS.md`.
- **70th, 2026-12-03:** owner chose the fix as it is ("let's go for 3"), accepting black between brow and rim.
  Touches inside the lenses 200/128/19 -> 0/0/0; grandpa still fails narrowly at one hinge. After any re-export,
  re-paint the blockers with `color/tools_ac/paint_blockers.py` (the export drops them), then run the fragile gate
  on the exported 3MF.
- **2026-12-03 evening, measure at the OWNER'S settings:** the owner slices with tree supports ANYWHERE (not plate
  only), 0.16 mm, and tilts ~44 deg about X + 11 deg about Y. Gate with `fragile_gate.py --slice-set
  process.support_on_build_plate_only=0 --slice-set process.layer_height=0.16`, or best with their own G-code
  (`--gcode-dir`: plate_1.gcode + their saved project as sliced.3mf). Grandpa (their G-code) and boy (-45): 0 touches on
  glasses. Grandma straight: 6 free touches under the left arm at the hinge, found via `slice.bad_touch_xyz`, fixed with
  `color/tools_ac/blocker_box.py` (blockers on a straight stretch anchored at both ends) -> 0 free.
- **2026-12-03 night, "strongest" (owner: "i want glasses to be strongest so it survives support remove and
  shipping"):** make rims DEEPER, not wider: `color/tools_ac/deepen_frame.py` adds frame straight behind each rim's
  own front outline (1.6 -> 2.6 mm deep), so the level front view and grandma's brow gap do not change. Grandma's
  weakest rim 1.7 -> 2.6 mm², boy 2.0 -> 3.6 mm². Gate a deep rim only with the fixed `fragile_gate.py`
  (`_curve_skeleton`): before, its sheet-like skeleton read as a 76 mm free span and FAILED a stronger part.
  Delivered as `-strong` files beside the sent ones until the owner OKs the renders.
- The v4 separate pair passed the Bambu CLI check and still printed as SPAGHETTI on the A1: a slicer check does not
  prove a small standing part prints on a bed-slinger.
- In manifold3d booleans, build the model with an explicit `face_id`. `as_original()` scrambles the colours.
- Never answer "is it strong enough?" with a comparison alone: reinforce, then measure.

Related: [[print-tilt-face-up]], [[auto-check-before-sending]].
