# The family-70th method ("trace to the sculpt"), and how to run it with Opus at extra-high effort instead of Fable

Owner, 2026-12-04 (moving to the other account): "please write how we solved family one by using fable but this time
replace opus extra effort with fable because fable take all usage at once but that method worked so why not use by
just replacing model".

Owner, same evening: "Not only fable sessio opus or agent opus anyon can make model related code if it helps".
**Anyone may write model-specific code** for a live job when it helps the output: the main session, an Opus agent,
a Fable agent. It is not reserved for the worker.

So: keep the method and the way the work was split. Run the colouring worker as **Opus 5.5 at extra-high effort**
(`Agent` with `model: "opus"`, `effort: "xhigh"`), not Fable. Fable used the whole usage allowance in one go; the
method is what worked, not the model.

## 1. What worked on the family (rounds 13 -> 15, 2026-12-02)

The family 70th went from "still many leaks" (round 13) to "far better than before" (round 14) to "Good now"
(round 15, approved). Measured round 13 -> 14: face islands 7 -> 1, body islands 479 -> 2, raggedness 38.5 -> 23.0,
autocheck findings 1128 -> 686. Full reports: `projects/family_70th_birthday/color_r14/REPORT.md` and `REPORT_r15.md`;
the scripts are in the same folder (tracked in git).

### The idea
Round 13 took face features from the Tripo **texture** and then smoothed them: edges wandered and leaked. Round 14
took them from the **sculpt**. The Tripo geometry has every feature crisply sculpted: eyeballs between the lids, an iris
and pupil ring, lash teeth, brows and sideburns as raised plateaus, teeth recessed behind the lip, hair standing proud
of the skin. Measure each feature on a **height map in its own local frame**, put its outline on the **sculpted edge**,
and **cut the triangles along that outline** (`cut.py`, a conforming split that stays watertight). An edge is then a
clean curve, not a row of triangle teeth. The texture is only a seed.

### Per feature (script names in `color_r14/`)
| Feature | How it is traced | Script |
|---|---|---|
| Eye opening | Sphere fitted to each eyeball; the opening = surface within 0.2 mm of the sphere; left and right outlines mirrored and averaged (both eyes the same size) | `eyemap.py`, `eye_trace.py`, `s1_eyes.py` |
| Iris + catchlight | Black disc on the sculpted pupil ring, radius = half the opening height, same both eyes; white dot upper right 0.30 x iris radius. Round 15: the ART wins on where the iris sits (white on both sides), the sculpt still gives the opening | `pupil_fit.py`, `s1_eyes.py`, `r15_a_eyes.py` |
| Lashes | One even band on the upper lid (1.0 mm adults, 0.85 mm children, tapered) + the sculpted lash teeth | `s1_eyes.py` |
| Brows, sideburns | Raised plateau above a membrane stretched over the skin; outline snapped to the crease at its foot (watershed). Thin tails: a ridge (top-hat) trace, not a grown plateau | `brow_trace.py`, `s2_brows.py`, `r15_b_brows.py`, `s7_local.py` |
| Teeth | Band between the lower-lip line and the height step under the upper lip; lips stay skin | `mouth_trace.py`, `s3_teeth.py` |
| Hair / skin, beard, moustache | Min-cut in a 3 mm band round the old edge: cost = length in mm, cheap in a concave crease, so the cut settles on the foot of the hair; then cut smooth; new islands / slivers < 0.4 mm undone | `snap.py`, `s4_hair.py`, `r15_c_hairline.py` |
| Skin / clothes | The same cut for hands, fingers, sleeves, necklines, hems | `s5_skin.py` |
| Glasses | The frame as one connected object, outline re-cut | `frames.py`, `s6_finish.py` |

### The rules it learnt (keep them)
- Trace the sculpt first; a brow painted flat ABOVE the sculpted brow is the classic texture mistake.
- A min-cut eats thin objects (glasses rims) and floods a narrow strip next to a fixed feature: count fixed
  neighbours as boundary; never min-cut thin objects. With black hair, a fixed black brow must not count as hair.
- A wider band does not find a raised piece far from the old edge: use the plateau trace.
- A "strand texture" prior (ridged = hair) is unreliable: wrinkles and brows read as hair. Thrown away.
- A ridge trace near an ear paints the ear rim: hand-place outlines for wisps beside an ear.
- **Every local fix was rendered next to the grey sculpt before keeping it**; five attempts were dropped that way.
- Fixtures for a leak are "not B", not "clean boundary A/B" (the second fails when B leaves the circle).
- **Where the sculpt has NO crease, design the line instead of snapping or smoothing** (couple r6.B1, 2026-12-05).
  The bride's temple hair|skin edge crossed smooth skin; snapping to a crease, on-mesh smoothing (r 1.6-3 mm, 120-400
  steps) and widening all failed for a day (wiggle 0.66 -> 0.22, limit 0.12). What passed in 2.3 s on a 5 mm crop
  (`color_r6/s_b1k.py`): cut along ONE plane through the two edge end points that contains the patch's mean normal
  (a straight line seen from the surface; max shift 0.21 mm), then clean the end (flick teeth, one sliver), then flip
  crumbs < 1e-4 mm2 to their neighbour. Wiggle 0.22 -> 0.002. Check the grey sculpt first: if it shows no crease,
  go straight to the designed line.
- **Crumbs from your own cuts:** after any cut, compare the island/speck counts with the previous export; the first
  B1 export passed the gate but added 3 specks (178 -> 181 islands) from sub-1e-4 mm2 crumbs.

### How the work was split (this is the part to copy)
1. **Coordinator (this session, Opus):** turns the owner's circles into fixtures (`circles.json`, ids `rNN-*`), writes
   the brief, reviews from ALL angles (`color/tools_ac/turnaround.py`: each person alone, 8 yaws + high/low), sends
   what it finds back to the SAME worker (`SendMessage`, so it keeps its tools and context), then builds parts,
   exports, gates (`--slice`), verifies, renders, and sends to the owner.
2. **Worker (was Fable):** works on the live model with **model-specific tools allowed** (owner: "let the output be
   perfect"), in its **own folder** (`<job>/color_rNN/`), never touching `color/`, `models/` or `renders/`. Input one
   npz, output one npz + `protect.npy` + a `REPORT.md` (method, numbers before/after, every newly failing fixture
   looked at, what is not done). Rebuild chain `run_chain.sh`, checks `checks.sh`.
3. Coordinator verifies the worker's npz independently (leak_score, autocheck, fixtures, turnaround), then exports.
   Known export pitfall: `fix_parts_topology` with MICRO 0.005 collapsed the worker's cut slivers into non-manifold
   edges; MICRO 0.0003 + `tools_ac/split_pinch.py` + `drop_micro_bodies.py` fixed it.

## 2. Running it now with Opus extra-high effort

Spawn the worker like this (one worker; continue it with `SendMessage`, do not start a new one per round):

```
Agent(description="Couple colour round, sculpt trace", model="opus", effort="xhigh",
      prompt=<the brief below, filled in>)
```

Brief template (write it fully; the worker knows only this):
- Goal: make the colours of `<input npz>` match `<approved art png>` with zero leaks, edges on the sculpt, both eyes
  identical; output `<job>/color_rNN/final_rNN.npz` (`v, f, l, parent`) + `protect_rNN.npy` + `REPORT.md`.
- Read first: `docs/SCULPT_TRACE_METHOD.md` (this file), `projects/family_70th_birthday/color_r14/REPORT.md` and
  `REPORT_r15.md`, `docs/RULES.md` 4.3-4.10 (mouth, hair, edges, eyes) and 4.8c (check the sides).
- Reuse the family scripts in `projects/family_70th_birthday/color_r14/` (copy into the work folder, adapt per model).
- Owner circles = fixtures `<ids>` in `<job>/circles.json` (list them with what is wrong in each).
- Palette and labels (e.g. couple: 0 skin #E6BAA8, 1 black #0E0E10, 2 white, 3 gold #FFCC33, 4 purple #854C83).
- Allowed: model-specific tools. Not allowed: touching `color/`, `models/`, `renders/`; any Tripo/paid call;
  hand-painting; `git add -A`; pushing models, meshes, renders.
- Must: render every change next to the grey sculpt and from yaw 0/+-35/+-60/+-90/180 before keeping it; log what
  failed with numbers; report fixtures before/after.

## 3. Where the couple stands, and what this method would still add there

- Couple round **r5u** sent 2026-12-04 (gate PASS, 29/29 fixtures, files `projects/couple_gown_sherwani/models/
  parts_r5u/`, sheets `renders/r5u_*`). Waiting for the owner's OK; after OK: `tilt_project.py` READY files
  (-45, `--support-base 2`, all 0.16 mm layers, groom `--pause 76.17:...`).
- The couple already uses the family EYE / BROW / TEETH tracing (`color/r5/s1_eyes.py`, `s2_brows.py`, `s3_teeth.py`,
  `cut.py`, `snap.py` copied from `color_r14`). What it did NOT get is the family's **hair / beard / skin-clothes
  min-cut on the sculpt creases** (`s4_hair.py`, `s5_skin.py`): the couple's hairlines, beard edges, collar, strap and
  cuffs were fixed by box paints, floods, mirrors and decals (r5 rounds), which is why every round found new ragged
  or straight-cut edges. If the owner circles more, run section 2 on `projects/couple_gown_sherwani/color/whole/
  r5u.npz` with the beard edge, hairlines, collar line, cuffs and the bride's neckline/strap/cape through the
  `s4_hair` / `s5_skin` cuts, and keep the r5 fixtures (29) passing.

### Outcome (2026-12-05)
- Couple r6 GATE PASS: 43/43 fixtures (r5u scored 28 on the r6 set), 0 leaks both parts, print_gate --slice PASS x2.
  Round history r4 -> r5u -> r6 took about two days; the r6 groups that moved fastest were the ones traced on the
  sculpt (hairlines, brows, beard | collar line); the slow ones were the spots with no crease (B1) and the weld
  degenerates from conforming cuts (fixed at the source in `cut.py`). Owner OK on the renders -> READY files.

## 4. Running long jobs on this PC (lessons 2026-12-05)
- **Claude Code crashed twice** while Gemini face_trace (4.7 GB), Codex, the couple gate (Orca, 4-9 M-face meshes)
  and several Claude windows ran together: commit memory 3.3 GB free of ~28 GB (no crash event in the Windows logs,
  so memory is the likely cause, not proven). Fix: page file 16-32 GB (owner OK, set 2026-12-05); start every heavy
  step with `scripts/f1/waitfor.py --ram 3` (`--orca` before slicing); one heavy job per team at a time; run gates in
  the background (`run_in_background`) so a crash of the session does not kill them.
- **After a crash, read every log before re-running**: the "lost" B1 gate had already finished (it logged to
  `gate_r6c.log`, the script's new name, not `gate_r6b.log`). `ls -t` the parts folder first.
- `preview_sheets.py` `eyes.png` can miss the eyes when `intake/measure.json` eye points do not match the exported
  part frame (couple r6: it rendered hair). Do not send it; use `color_r6/sheet.py` face crops (grey | before |
  after at yaws 0, +-35) instead.
- READY face start (`--fine-from`, RETIRED 2026-12-05: all prints are 0.16 mm now): rotate the part by the tilt and take the min tilted z of skin faces above the
  chin height (girl 0.6 H -> 42, fine from 40; bride chin ~0.68 H -> 78, fine from 74; groom beard from ~0.55 H ->
  64.8, fine from 60).
