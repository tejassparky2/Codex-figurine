# Perfect colouring: where the work stands (read this to continue)

Goal (owner 2026-12-15): given art + Tripo model + texture, colour with no leaks, no uncoloured edges, no jagged
lines; colours LOCKED in their region; which spool a region gets does not matter. Face first. Reusable tools only,
everything scored on the accepted figurines, no paid services, quality before speed.
Owner words: `docs/OWNER_REQUESTS.md` (2026-12-15 entries). All numbers: `scripts/qa/CHECKPOINT_perfect_colour.txt`.

## How to continue in 5 minutes
1. `git fetch origin; git merge origin/figurines`. Python = `C:\Users\tejas\.venvs\e3d\Scripts\python.exe`.
2. Accepted figurines (13) = the ML cache. It is NOT in git (meshes). If the temp folder is gone, rebuild:
   `python scripts/ml/data.py <CACHE_DIR>` (reads projects/, writes <name>.npz + <name>.json).
   Last location: `C:/Users/tejas/AppData/Local/Temp/claude/s/807956082965/scratchpad/ml/cache`.
3. Scoreboard: `python scripts/qa/colour_bench.py run CACHE WORK NAME --cmd "<method command with {inp} {out} {palette}>"`
   then `python scripts/qa/colour_bench.py table WORK`. A method never sees the accepted paint.
   Score = `scripts/qa/edge_score.py`: share of edge length within 0.2 / 0.4 / 0.8 mm of the accepted edges
   (recall, precision, F), missing / extra edge length, regions after the best renaming of colours.
   Finished score files are copied to `docs/perfect_colour/bench/<method>/<figurine>.json` (+ `cmd.txt`, `zones.json`).
   Last WORK dir: `C:/Users/tejas/AppData/Local/Temp/claude/s/388240270332/scratchpad/pc/bench`.
4. `python scripts/selftest_spec.py` must stay green (27 cases on 2026-12-15).
5. PC rules: 16 GB RAM, at most 2 heavy jobs, wait while free RAM < 3 GB, one GPU job. The family (6.8 M faces) runs alone.

## Tools made in this work (all shared, none per-model)
| Tool | What it is | State |
|---|---|---|
| `scripts/qa/edge_score.py` | edges + regions score vs an accepted colouring | use it |
| `scripts/qa/colour_bench.py` | run any method on every accepted figurine, rank | use it |
| `scripts/qa/inject_faults.py` | put known faults into an accepted model, score a checker | use it |
| `scripts/qa/clay_parts.py` | crease-bounded parts + per-part ceiling | test tool |
| `scripts/qa/disagreement.py` | rule-vs-ML disagreement map vs owner circles | test tool |
| `scripts/qa/art_pixel_test.py` | are art pixels nearer spool A or B | test tool |
| `scripts/auto/edge_lock.py` | snap / de-strand / smooth edges | ONLY `--no-snap --no-tex` (smoothing) is safe |
| `scripts/ml/edge_model.py` + `auto_colour.py --edge-model` | learned price of an edge | experimental, default OFF |
Experiment scripts kept here for the record: `clay_signal.py`, `relief_auc.py`, `anatomy.py`, `face_inject.sh`,
`lock_grid.sh`, `cluster_eval.py`, `lm_test.py`, `analyse_inject.py`.

## What was measured (do not repeat)
See the table at the end of this file; it is updated after every experiment.
