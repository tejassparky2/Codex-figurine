# couple_green_saree r1m: whole-model clean-up with ALL proven tools (owner 2026-12-14)

Owner, on the li hero (circles: groom hairline/forehead, groom glasses arm by the hair, bride eyes + brows, groom
collar x2): "So many uncolored edges so many colors leaks even on dress on groom bride eyes and eyebrows still worst
our auto detector not catching? Are you using all those days of things we made on all previous models?"
Circles: color_r1m/owner_circles_li_hero.jpg. Coordinator sweep: renders/start_collar.png, start_heads.jpg.

## Honest state (read this)
- color_r1j/REPORT.md rows 9-17 + 20 were OPEN when the READY files were built: stole front/back edges, mala bead
  outlines, collar front + back gold, bride back border, blouse neckline, bangles/back necklace/hem, hair sides. The
  detector (k1 edge audit) FOUND them; the crease fixer (k7) refused them (no crease / steps). They shipped anyway.
- Rounds r1k/r1l only touched brows, eyes, irises.
This round fixes EVERYTHING, whole body, both people, with the proven methods. No row may stay "open".

## Inputs
Start: color_r1k/work/groom_li.npz, bride_li.npz (r1j + traced bride brows + even irises + nath tick fix).
Tools to reuse (read first): docs/PROVEN_METHODS.md (ALL rows), docs/SCRIPT_REGISTRY.md, docs/SCULPT_TRACE_METHOD.md,
docs/GEMINI_METHOD.md, color_r1j/REPORT.md + its scripts (j1-j3, k1 edge audit, k4 specks, k5 spots, k6 sweep, k7
crease fix), color_r1k/REPORT.md + l1_clay.py (uncoloured-clay check), k7_cut.py (conforming cut), rv.py.

## Fix list (all of it)
A. Where there is NO crease (stole edges, collar, bride back border, neckline, hems, bangles): PROVEN C7 = designed
   smooth line (constant-width border >= 0.5 mm traced along the sculpted border where it exists, a smooth designed
   curve elsewhere; csmooth sigma 0.35-0.5) + conforming cut. Never leave "k7 refused" as an outcome.
B. Gold jewellery by SHAPE (C6): groom mala beads + bride necklaces by relief / sphere fit
   (projects/seated_sweatshirt_mala/color_r1/s2_mala.py sphere fit; Gemini height-above-surface locks): gold = the
   bead geometry exactly, NO gold patches on the white collar (front AND back), no white slivers inside beads.
C. Hairlines (C5): groom forehead/temples/around the glasses arms, bride hairline: hair colour to the sculpted hair
   edge, no skin strips on hair clay, no black on forehead skin; hair_edge_score + face_trace --polish-only.
D. Faces (both): brows = the whole sculpted brow incl. tail crest, with a SMOOTH outer outline that encloses the crest
   teeth (no serration, no unpainted ridge); L/R even. Eyes: keep the li shapes but no white on the sculpted lid
   (r1l found 0.5-0.57 mm2 white-on-lid per eye: turn it to skin), lash along the lid into both corners, irises as li.
   Groom brows: whole pad, smooth outline, clean where they meet the frame.
E. Everything the uncoloured-clay check (l1_clay.py, extend it to the whole body: borders, collar, buttons, cuffs,
   beads) and the edge audit (k1) report, both directions.
F. T10: nothing accepted may get worse (glasses frame, bindi, nath, earrings, hands).

## Make the detector catch the owner's circles (T9)
Add every circle above as a fixture (circles.json style: point + radius + expected colour) and show that your
final checks FLAG the start meshes there and PASS the final meshes. Report which check caught which circle.

## Checks before reporting (B1, B4)
autocheck 0 undeclared; k1 edge audit: no open rows; l1 clay check ~0 per feature; hair_edge_score OK;
view_sawtooth; watertight, 0 open / non-manifold; B4 sweep: both people at 40 px/mm, yaw 0/+-30/+-60/+-90/+-120/
+-150/180 + 35 deg above/below; YOU look at every sheet. Report table: every r1j open row + every owner circle ->
fixed / not fixed + number + render.

## Rules
Work ONLY in color_r1m/. No git, no export, no slicing, no paid calls. Heavy steps: python scripts/f1/waitfor.py
--ram 3. Python C:\Users\tejas\.venvs\e3d\Scripts\python.exe. Time box 60 min; at 25 min write
color_r1m/work/checkpoint_groom.npz + bride and a line in REPORT.md (the coordinator sweeps them).
Deliver: work/groom_m.npz, bride_m.npz (keys v, f, l, cap), renders: m_owner_circles.jpg (owner's hero view
before/after with circles), m_collar_stole.jpg, m_faces_vs_art.jpg, m_owner_view.jpg (yaw +35, li | m | clay),
sweep sheets, hero with gold (hero_r1f/studio_gold.py; couple assembly as color_r1k/studio). REPORT.md with the
PROVEN-row table.
