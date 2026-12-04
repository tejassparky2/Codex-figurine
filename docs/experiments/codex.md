# Codex colour-edge experiments

## Replay benchmark

Run from the isolated worktree with the project's e3d interpreter. This example scores and renders the unchanged early models.

```powershell
$py = 'C:/Users/tejas/.venvs/e3d/Scripts/python.exe'
$jobs = 'C:/Users/tejas/Documents/figurines/projects'
& $py scripts/replay_colouring.py --projects $jobs --out projects/replay_early --autocheck --render
& $py scripts/replay_colouring.py --projects $jobs --out projects/replay_late --stage reference --metadata-from projects/replay_early/metadata
```

A candidate script takes an input NPZ and an output NPZ. Pass it with `--method` and compare against `--against projects/replay_early/summary.json`. The same script and arguments run on each selected model. `--gate` exports and slices copies in the result directory for jobs with a JOB.yaml and a saved print plan. `--jobs` accepts job directory names for a smaller run.

The replay uses the same fixture checker as `circles.py check`. It freezes job JSON and YAML files before measuring, then verifies the fixture metadata and early-model hashes when comparing runs. The report keeps historical fixture snapshots. The combined score counts each circle ID once, using the primary document and filling unsigned expectations with the archived judgments when available. The 13 unresolved family circles remain visible. A job with zero circles has zero circle coverage. The surface measurements count connected patches and measure boundary wiggle and RMS in millimetres, and the family also runs its original leak_score. The eye measurements compare visible black and white areas inside the saved sculpt openings where registered frames exist.

### 2026-12-04 · Experiment 1 · Keep the replay benchmark

**Hypothesis.** A blind replay can distinguish repairs that fix owner-visible defects from a quieter general leak counter.

| Job | Early | Later checkpoint | Early autocheck findings | Object checks, early → later |
| --- | ---: | ---: | ---: | ---: |
| Couple gown and sherwani | 15/43 | 32/43 | 822 | 1/1 → 1/1 |
| Family 70th | 34/127 | 56/127 | See the local replay | 3/7 → 3/7 |
| White tee and jeans | 0/3 | 3/3 | 169 | 0 checks |
| Teal bust | 0 circles | 0 circles | 264 | 0 checks |

The couple's first 29 circles pass 11/29 on the round-one 130 mm parts and 29/29 on r5u. Fourteen more appeared during the run. On those newer circles, early passes 4/14 and r5u passes 3/14. The retained family early input is the original printable mesh with the saved early broad labels. The file named final_cut now holds r15. Family leak_score on the early and r15 files reports 148 → 2 body islands, 14.92 → 2.60 mm² body-island area, 4.50 → 0 mm² of disallowed colours and face raggedness 43.3 → 23.8. The white-tee checkpoint fixes all three circles with the same four counted surface islands. This is why the fixture and surface measurements both appear in the report.

The archived early white tee is scaled from 120 mm to the 130 mm fixture frame, as is the early bust. The approved art is a front reference. The seven side and back angles pair paint with the grey sculpt at identical yaw. The old white tee shows both the sculpted and painted denim rips, which survive in the source art although the job spec called for plain jeans. The early white-tee eye windows show absolute left/right differences of 1.16 mm² black and 1.08 mm² white.

**Next.** Test fully enclosed paint islands on smooth surface patches, then a narrow geodesic cut that requires measurable crease support. Use model-specific code for geometry or art decisions that shared methods leave unresolved and record the affected checks.
