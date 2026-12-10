# anime_elf_staff A4: eyes like the ART + owner circles + silver-hair variant (35 min HARD box, renders only)

Owner 2026-12-10 (circled the eyes on art | model): "Please match eye shape, pupils and lashes close to the art and can
we make hairs and eyebrows silver instead of white?" Second image circled: the skin-coloured patch on the raised-arm
sleeve next to the gold cuff, and the belt middle (buckle area messy).
Start `work/figure_a3e.npz` (+ `staff_a3b_col.npz` unchanged). Tools: `work/tools/a3d_lash.py`, `a3e_*.py`,
`a3e_customer.py` (customer camera; the ART camera = yaw -20, use it for every compare). Art `approved/elf_staff_art.png`.

## 1. Eyes = the art (design on the face frame, conforming cut, mean-vertex labels, refine before cut)
Measure in the art (crop both eyes, normalise by eye width) and copy:
- OPENING: the art's eye shape (rounder, taller: the iris almost touches the upper lid and sits on the lower lid;
  only a little white shows at the inner/outer sides). Fit our opening to the art's proportions inside the sculpted
  eyeball (it may extend onto the eyeball, not past the lid crease).
- IRIS/PUPIL: art iris diameter / eye width and position (looking slightly to her right, same both eyes). Print it
  BLACK (brown would be a 5th colour; RULES: never brown) and keep the catchlights as in the art: one BIG white
  catchlight upper right + the small dot lower left if the art has it, same in both eyes.
- LASH: the art has a THICK SMOOTH black upper liner hugging the lid, thickening to the outer corner and ending in a
  winged flick with 2-3 short curled lashes at the outer end; thin lower lash line on the outer half only if the art
  shows it. NO tall spikes standing above the lid: the sculpted spikes that are not lashes in the art -> skin is NOT
  ok either (they would show as skin bumps), so blacken only the part of each sculpted spike that joins the liner and
  clip the rest to the spike ridge (no flecks beside the ridges).
- Both eyes mirrored about the face midline (same shape, same lash).
Show: art eye crop | A3e | A4 at the art camera, both eyes, plus side views y-49/+21.
## 2. Owner circles
- Raised-arm sleeve: the skin/beige patch on the white sleeve beside the gold cuff -> white (sleeve), cuff edge
  traced along the sculpted cuff rim, smooth.
- Belt: clean black band along the sculpted belt edges; buckle = the sculpted buckle frame in WHITE (art silver),
  no specks/smears; tongue black.
- While there: white specks on the gold cuff + cape trim -> gold where they sit on the raised trim (relief), smooth
  trim edges (csmooth) if time allows.
## 3. Silver hair variant (render only, owner decides)
Hair + brows as their own class (texture silver class / hair region: everything white above the collar except eye
whites, plus the ponytails). Pause scan (`work/tools/a4_silver_scan.py`): silver hair is ONLY possible with 0 stops if
the gold trims print SILVER (or no trims); silver + gold trims = no plan (5 colours over 27-90 mm). Render the
customer hero (art camera, lit) for: V1 white hair + gold trims (current), V2 silver hair + brows + SILVER trims/gems
(staff stays red/gold), side by side with the art. Use silver #A7A9AC-ish for the preview.
Output `work/figure_a4.npz` (+ `a4_hairmask.npy`), renders `renders/a4_*`. Report + PROVEN rows. No export/slice/git.
