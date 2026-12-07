# couple_green_saree round r1c: ZERO LEAKS (fresh worker, Opus high effort)

Owner, 2026-12-08: "continue with different approach use opus 5.5 high effort see all my past models lessions i want 0 leak".

## Goal
Both parts (groom, bride) must end with **0 undeclared autocheck leaks** (islands and strands >= 0.5 mm²), plus a full
gate PASS: `fig.py gate --slice`, `verify_3mf`, hair_edge 0 flags, fixtures. Nothing else may get worse: the faces, the
nath, the glasses strength, the fixtures and the 2-stop bride / 1-stop groom pause plans. Not READY files: renders for the
owner's OK come first.

## Why a different approach
r1b ran global autocheck fix passes. Leaks went 36 -> 12 (groom) and 15 -> 5 (bride), and each pass removed one or
two. The couple r6 lesson (`projects/couple_gown_sherwani/color_r6/s_acfix.py`, docstring) explains why: autocheck's
own face-level fix makes the views fight each other (6,212 face changes for 2,649 net, a ragged sideburn). Couple r6
reached **0 leaks** another way: one leak at a time, a crop-local fix of the object that causes it.

## Method (do it in this order)
1. **Read first.**
   - `docs/PROVEN_METHODS.md`: apply every row; end the report with its row table.
   - `projects/couple_green_saree/color_r1/LESSONS.md` (Top 15), `color_r1/REPORT.md` (r1 + r1b), `color_r1/BRIEF.md`.
   - The zero-leak runs: couple r6 (`color_r6/s_acfix.py`, `color_r6/REPORT.md` section i; SESSION_LOG 2026-12-05
     ~12:40 and ~13:45); teal bust r7 (`projects/teal_shirt_bust/color/tools/run_r3.sh`, SESSION_LOG ~line 1369:
     0 leaks, 9 declared); white_tee_jeans (0/0); Codex `scripts/guarded_leaks.py` (only edits that agree with the 3D
     paint neighbourhood) and `docs/SPEED_QUALITY_CHALLENGE.md` (combo runs with 0 leaks on the bride).
   - `scripts/autocheck.py` header: what counts as an island and a strand (THIN_MM 0.22, ISL_MM2 0.6, GRAZE).
2. **Leak table.** Run autocheck on the current parts. For every leak write one row in `color_r1c/leaks_table.md`:
   - id, part, kind, colour pair, area, 3D position, the view;
   - which OBJECT causes it (border, eye white, lash, brow, sindoor, bangle, slit, ...);
   - a crop render next to the grey sculpt.
3. **Classify each row.**
   - **(a) Paint error:** fix it.
   - **(b) Real designed geometry that only reads thin from one view** (a sculpted button seen edge-on, a border band
     at grazing angle): measure it face-on. Propose a declaration in `color_r1c/declared_proposed.json` with the
     measurement and the reason. The coordinator installs it.
   - Never declare a paint error. Never weaken a check.
4. **Fix at the object, crop-local.** Pattern: s_acfix (a 2 mm ball crop, mode filter + smooth3d between the two
   colours, protect masks held), then splice back. By kind:
   - **Border strands (stole, dhoti, saree, pallu):** redraw the border as a constant-width designed band (>= 0.6 mm,
     along the sculpted crease or a csmooth line) over its whole length. Do not patch it pixel by pixel. Hidden
     undersides take the object's colour.
   - **Eye-white pieces enclosed by lash and iris:** merge pieces under 0.6 mm² into the lid/lash. Keep each eye white
     one piece (RULES 4.10).
   - **Lash and brow strands:** brows as designed pads (csmooth), lash at least 0.45 mm at its thinnest; at the ends,
     taper by cutting square, not into a hair-thin tip.
   - **Sindoor:** one clean stadium, at least 0.75 mm wide along its whole length, or a declaration with the reason.
   - **Slit edges / waist leftovers:** follow the sculpted slit crease; the dhoti shows only inside the real slit.
   - **Specks:** `colour_cleanup.py` with the protect masks, per person.
5. **Re-check after each batch.** Run autocheck, hair_edge and the fixtures. Track the count per batch in
   `color_r1c/progress.tsv` (batch, groom leaks, bride leaks, fixtures, minutes). Stop a method that does not lower
   the count after two tries; take the next one.
6. **Finish.**
   - Export (MICRO 0.0003 + split_pinch + drop_micro_bodies), full gate --slice on both parts, verify_3mf, the fragile
     gate on the groom (glasses must stay as strong as r1b), and the pause plan check (bride -25 / turn -30, 2 stops;
     groom -45 / turn -75, 1 stop).
   - Renders: 4-side turnaround per person in filament colours, face close-ups at yaw 0/+-35/+-60/+-90, above and
     below, the nath, hands, and before/after crops of every fixed leak.

## Automatic leak detection (owner, 2026-12-08: "Use auto leak detector")
Find leaks with the automatic detectors, never by eye alone. Run ALL of them on both parts at the start, after every
batch, and at the end. Put their counts in `progress.tsv`.
- `scripts/autocheck.py`: islands and strands >= 0.5 mm² from the gate views. This is the count that must reach 0.
- `scripts/leak_score.py` (if it runs on parts) or the job's leak_score: islands, unowned colours, raggedness.
- `scripts/object_score.py`: a missing rim, a fused brow, an object in the wrong colour.
- `scripts/hair_edge_score.py --style semi_real`: jagged hairlines, slivers, specks.
- `scripts/approved_match.py` / `pipeline/art_agreement.py`: the model against the approved art, with the edge
  tolerance built from the ART edges only (Dot's fix: a streak thinner than about 0.7 mm used to escape when the band
  came from the model's own bad edges; `selftest_art_agreement.py`). Report every mismatch band.

**Automatic repair = autocheck (owner: "It's one which circles leaks and fix it"). This is the main tool:**
0. `scripts/autocheck.py part.npz --palette .. --protect NARROW.npy --kinds island,strand,contact --fix out.npz
   --rounds 6 --sheet dir --report r.json`. It circles every leak on the sheets and fixes them.
   - r1b locked BOTH HEADS WHOLE (s8_autofix.py), so no face leak could ever be fixed. Use a NARROW protect instead:
     only the designed faces (eye whites, irises, lash, brows, bindi, sindoor, nath, glasses frame + fuse fill) and
     nothing around them.
   - After each --fix: render both faces at yaw 0/+-35 and the nath against r1b. If a designed feature changed or an
     eye got worse (the gown couple r3 lost both eyes to an unlocked --fix), revert that spot and fix it crop-local.
   - Loop detect -> fix -> detect until the count stops falling, then go to step 1.
1. Then try `scripts/guarded_leaks.py` (Codex): it applies only the autocheck fixes that agree with the 3D paint
   neighbourhood, with `--decided` = the protect masks for the designed features. Re-run the detectors.
2. Fix what remains crop-local, per object (Method step 4).
3. If autocheck --fix makes a spot worse (views fighting: couple r6 had 6,212 face changes for 2,649 net and a ragged
   sideburn), revert that spot and fix it crop-local; keep its fixes everywhere else.

## Rules
- Work only in `projects/couple_green_saree/color_r1c/` (exports into `models/parts_r1c/`). Read anything; write nowhere else.
- No commits, no pushes, no paid calls. `scripts/f1/waitfor.py --ram 3` before heavy steps; one heavy job at a time.
- Do not re-design what the owner already saw and r1b fixed (her back, the nath v2, his eyes/brows, the glasses) unless a
  leak sits in it; then change only that spot.
- You cannot write REPORT.md (harness): return the full report as your final message (leak table before -> after,
  progress.tsv, checks, the PROVEN_METHODS row table, deviations, open questions).

## Inputs (filled by the coordinator from the r1b report)
See `INPUTS.md` in this folder.
