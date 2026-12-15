# Krishna colour round r1d (owner 2026-12-15 ~17:00: "Until then color krishna one to print")

Goal: take Krishna from r1c to a file the owner can approve for printing in ONE render round.
RENDERS ONLY: no READY file, no 3MF export, no slicing (owner approves the renders first; RULES / memory slice-only-after-approval).
Time box: 60 min, checkpoint lines in color_r1d/CHECKPOINT.txt at 20 and 40 min.

## Read first (short)
- CLAUDE.md, docs/PROVEN_METHODS.md, docs/SCRIPT_REGISTRY.md, docs/SIMPLE_DEFAULT.md.
- projects/krishna_flute_seated/README.md, color_r1c/REPORT.md (what was done and what failed, with numbers).
- Owner rules that matter here: ART decides WHICH colour a sculpted part gets, CLAY decides every edge; print resolution
  (0.4 mm nozzle, 0.16 mm layer) is the bar; colours stay in their region with clean non-jagged edges, face first;
  change only what is listed; reusable scripts first (extend shared tools, no new per-model hacks unless needed).

## Start mesh
color_r1c/work/krishna_r1c.npz (1,847,170 faces, 1 body, 130 mm). Labels: skin Apricot, black, white, Silk Gold,
Yellow, Green (see JOB.yaml). Pause plan: STRAIGHT, 3 stops at 52.80 / 77.76 / 104.48 mm. Keep it valid (re-check the
pause plan at the end with the same tool r1c used; report if any stop changes).

## Fix list (in this order; each row = done / not done + number + sheet)
1. Beard around the mouth: the art has beard all round the lips; r1c leaves skin patches beside the goatee and under the
   lower lip larger than the art. Follow the CLAY (beard sculpt texture vs smooth skin) for the edge, the art for which side.
2. Brow tails: outer strands at yaw +60 / +90 (r1c open). Smooth taper, no strands.
3. Eyes: apply the new designed corner rule, variant A (white fill to the corner, no extra black join), owner's choice:
   scripts/auto/face_features.py --parts corners (see CHECKPOINT 10/11 in scripts/qa/CHECKPOINT_perfect_colour.txt).
4. Beads / bumps = ONE colour: run scripts/qa/bump_gate.py on the mesh (new today); fix with --fix (and --fix-beads where
   it helps) so every printable bead, ball, stud, ring is a single colour. This also targets the r1c "+91 tiny yellow
   islands in gold round the new beads" and the green between the necklaces at the R shoulder (panel edge).
5. Crown edge (gold | black hair): r1c crease cut FAILED (flooded strands with gold). Try ONLY if 1-4 are done and time
   is left; otherwise list it with the reason. Never flood hair strands.
6. Run scripts/qa/face_gate.py and bump_gate.py on the result and report pass/fail per class with numbers.

## Deliver (color_r1d/)
- work/krishna_r1d.npz
- renders (lit, filament colours, plain light background; memory previews-normal-not-shadow): r1d_hero_front.png,
  r1d_turnaround.jpg (front/right/back/left, one locked lens), r1d_face_vs_art.jpg (art | r1c | r1d at yaw 0 / +-35 and
  the chin), r1d_beads.jpg (necklaces, armlets, crown beads close-up, >= 60 px/mm), r1d_sides.jpg (head yaw +-60/+-90).
- REPORT.md: row table (done / not done + evidence + reason), gate numbers before/after, pause plan check, open list.
- Append one line to SESSION_LOG.md; commit specific paths only (git add -f for project .py/.md/.txt); push with
  GIT_TERMINAL_PROMPT=0 git -c credential.interactive=never push -q origin master:figurines. Never push meshes/renders.

## PC
Python: C:/Users/tejas/.venvs/e3d/Scripts/python.exe. Use all CPU/GPU for ONE heavy job at a time; keep >= 3 GB RAM free.
The venv python.exe is a launcher: check the child python3.13.exe when judging whether a job is alive.
