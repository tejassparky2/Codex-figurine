# anime_elf_staff A3b: eyes + brows ON THE SCULPT, ribbon red, clean edges, checks (URGENT, 40 min)

Start: `work/figure_a3_col.npz`, `work/staff_a3_col.npz`, tools `work/tools/a3_*.py`, A3 report (below). Renders only,
no export/slice/git. Checkpoint to "main" at ~20 min. Owner rules this week (bust job): features coloured EXACTLY on
the sculpted geometry, outlines SMOOTH and EVEN, both sides matching ("Not smooth and even" was rejected).

Coordinator review of `renders/a3_face.png`: the eyes are wrong. The grey sculpt has big round sculpted EYEBALLS
(spheres) inside a raised lid rim, sculpted lash spikes on the upper lid, and raised brow pads. A3 painted from the
texture: double lash (texture spikes + designed band with a skin gap), white wedges, gold specks at the lash ends,
opening smaller than the eyeball.

## Fix
1. Eyes (both the same construction, mirrored about the face midline):
   - Fit a sphere to each sculpted eyeball (reuse `projects/seated_sweatshirt_mala` r1c eyefit approach: sphere fit on
     the eyeball surface, rms report). Eye WHITE = the visible eyeball surface inside the lid rim crease.
   - IRIS: big black disc ON the eyeball (Pixar RULES 4.9, size ~0.55-0.6 of the visible opening height, same gaze
     both eyes; if the sculpt has an iris dish use it). ONE white catchlight on the art's side (upper RIGHT as viewed
     in both eyes), r 0.3 R.
   - LASH/LID: the raised upper lid rim + the sculpted lash spikes = black, traced by shape (relief / top-hat as
     ssm r1d `d1_grow.py`), then smoothed (gauss ~0.15-0.2 mm, closing) so the outline is clean; lower lid: only if
     sculpted. Remove ALL texture black/red/brown within 4 mm of each eyeball that is not eyeball/iris/lash -> skin.
   - No gold anywhere on the face (drop the 3 false face gems).
   - decal_refine 2 levels in the eye windows + conforming_cut + mean-vertex labels; protect mask.
2. Brows: the raised sculpted brow pads -> WHITE (hair), exactly the pad (s_brows2 plateau method or relief), smooth
   outline, both brows matching.
3. Staff ribbon -> RED by shape (r > collar_r beside the rod, t below the orb bezel; or the strip component left of
   the rod). Re-check every staff part against the spec: red rod/orb/ribbon/collar ring; gold crescent, bezel, collar
   section with rings, bottom 6 mm.
4. Trims/cuffs/hems/belt: relief trace of the raised bands + `csmooth.py` designed smooth line, conforming cut.
5. Checks: colour_cleanup (protect masks), autocheck (report), hair_edge_score, view_sawtooth on the face
   (`--views=`), pause plans (figure -45 must stay 0 stops with 4 colours; staff 0), gem area (cuffs/collar only).
Renders: face yaw 0/+-35/+-60 next to the grey sculpt (same camera), eye close-ups, hero FRONT assembled, 4-side
turnaround, staff close-ups (crescent/orb/collar/ribbon, tip), hands, art side by side. Report + PROVEN rows.
