# Fable round 2 (Claude Code cloud): build the experiment tools; no real data

Context: docs/PERFECT_COLOUR_ROADMAP.md (section "Fable review") and your round 1 answer. Real models and art are customer data and stay on the owner's PC. You have NONE of them; do not ask for them.

Your job: build and test, on SYNTHETIC meshes you generate in code, the tools the PC will run on real figurines, so that each experiment there is one command. Use numpy/scipy only, like the rest of `scripts/` (no trimesh in the pipeline, see CLAUDE.md "Architecture note"). Meshes are npz files with keys v (N,3) mm, f (M,3), l (M,) label ids; optional frgb (M,3) uint8 texture colour per face; a palette is a list of hex colours.

Build these, each with selftest cases in `scripts/selftest_spec.py`:

1. `scripts/qa/clay_parts.py MESH.npz OUT.npz [--crease-deg 25 --min-part-mm2 0.5]`
   - Split the mesh into crease-bounded parts: dihedral angle + concavity, with region merging below the minimum area.
   - Output: per-face `part` ids + a parts table (area, mean frgb, neighbours).
   - Plus `--ceiling TRUTH.npz`: give each part its majority TRUE label and report the area accuracy. This is Fable test #1: how good per-part colouring could ever be with these parts.
2. `scripts/qa/colour_spec.py`
   - The spec format: `projects/<job>/colour_spec.json`. Part names -> spool name/hex. Optional `remap` lines ("texture teal -> spool army_green"). Optional per-part minimum width and allowed neighbours.
   - `draft` subcommand: writes a vision-model PROMPT text (no API call) that asks for the spec from an art image, the palette and a list of part crops.
   - `check MESH.npz SPEC.json --parts PARTS.npz --names NAMES.json`: the assertions from round 1 (every named part present, one colour, min width >= 0.45 mm, only allowed neighbours, boundary within 0.15 mm of a crease). Exit code non-zero on FAIL; a JSON report.
3. `scripts/qa/inject_faults.py GOOD.npz OUT_DIR --classes leak,halo,wrong_part,jitter,deleted,strand --n 20 --seed 0`
   - Writes faulty copies + `truth.json` (the faces of each fault, its class, area).
   - Faults must be realistic at print scale: leak 0.5-3 mm across an edge; a halo ring 0.3-0.6 mm; a small part recoloured; edge jitter 0.2-0.6 mm; a small part deleted (merged into its neighbour); 1-2 strands of 0.3 mm.
   - Plus `score FINDINGS.json truth.json` -> recall per class, false alarms. It must accept `scripts/qa/wrong_colour.py --findings-json` output; read that script for the format.
4. `scripts/qa/disagreement.py A.npz B.npz [--circles CIRCLES.json]`
   - Regions where two labellings differ (e.g. the rule-based vs the LightGBM output), cleaned at print resolution.
   - Report: the share of the surface they cover; with circles, the share of circle area inside them.
   - Fable test #3 passes at >= 70 % of circle area within <= 10 % of the surface.
5. `scripts/qa/art_pixel_test.py ART.png MASK.png --palette ... --a gold --b skin`
   - Fable test #2. For the pixels under a mask, the share nearer spool A than spool B in Lab (ΔE2000).
   - Also print the median Lab of the region and of each spool.

Rules:
- Read CLAUDE.md, docs/RULES.md and docs/SCRIPT_REGISTRY.md first. Reuse helpers in scripts/ (meshutil, colour_cleanup, wrong_colour) instead of rewriting them.
- Every tool has a real --help, is idempotent, and is fast on 2 M faces (vectorised; report the time on a synthetic 2 M-face mesh).
- Add the rows to docs/SCRIPT_REGISTRY.md.
- Do not change any existing default.
- At the end, write `docs/FABLE_RUN_ON_PC.md`: the exact commands the PC session should run for tests #1, #2 and #3 and the injected-fault calibration on the real jobs. Use the jobs named in the roadmap: the cgs bride, the family r15, the saree bride/groom, football. Give the pass numbers for each.
- Commit on a branch `cloud/fable-round2`, push it, and do not merge. Finish with the row table (tool / tests / timing / done or not + evidence).
