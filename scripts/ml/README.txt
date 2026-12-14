scripts/ml: the ONE shared learning module for the two reusable colour tools (2026-12-14)
==========================================================================================

Owner, 2026-12-14: "Keep training our script with intelligent like ml so it get perfect", "train it with all
models currently we have".  Rule kept: the ART / texture says WHICH colour, the CLAY says WHERE the edge is.

Files
  features.py      per-face features at print scale (mm voxel pooling, not k-rings): texture Lab at 3 scales,
                   normals, normal coherence + signed offset at 0.6 / 2 / 5 mm, max convex / concave dihedral,
                   distance to the nearest clay crease (25 / 50 deg), ambient occlusion (embree, sampled), height.
  colour_model.py  P(label | face) for ANY palette: rows are (face, candidate colour) pairs; LightGBM binary;
                   per-face softmax; -log p becomes the graph-cut unary in auto_colour.py (pairwise unchanged).
                   evaluate(): area accuracy, boundary distance both ways (mm), printable wrong regions.
  fault_ranker.py  P(real fault | finding) for wrong_colour.py findings: the detector's own numbers + the clay at
                   the finding + the colour model's disagreement with the current label.
  data.py          the labelled registry (read-only from projects/): owner-approved finals, the owner's own repaint
                   (couple green saree groom), printed paint (teal bust, kylo READY 3MF), the elf's accepted a18l
                   round, saint r2 hand/hood fixes (eyes excluded: owner rejected the r2 eyes).
  train.py         ctx / lofo-colour / lofo-fast / curve / fault-data / lofo-fault / fit-colour / fit-fault.
  models/          generated model files (gitignored, never pushed; listed in docs/DATA_MANIFEST.md).
  freeze_before.txt  pip freeze before lightgbm 4.7.0 + scikit-learn 1.10.0 were added (2026-12-14).

Use (both default OFF until they win on hold-out; see CHECKPOINT.txt and SESSION_LOG for the numbers)
  python scripts/auto/auto_colour.py IN.npz OUT.npz --job JOB.yaml --tex raw.npz --ml
  python scripts/qa/wrong_colour.py MODEL.npz OUT --job JOB.yaml --ml [--ml-colour scripts/ml/models/colour_lgbm.txt]

Rebuild (work dir outside projects/; RAM rules: one big model at a time, >= 3 GB free; owner 2026-12-14: at most
2 heavy jobs on the PC, Codex counts as one -> while another team runs, use only the LIGHT steps marked [L])
  W=<scratch dir>
  python scripts/ml/data.py $W/cache                 # registry -> cache npz (+ texture per face)          heavy
  python scripts/ml/train.py ctx $W                  # features + 60 k sampled faces per model, 10-60 s each heavy
     (ctx = candidates from the job's own colour list = the colours the approved model uses)
  [L] python scripts/ml/train.py lofo-table $W --out $W/lofo_table.json     # LOFO on the cached tables; saves
        $W/lofo_models_all/colour_<group>.txt (each figurine's model never saw it); ~1 min per figurine
  [L] python scripts/ml/train.py lofo-table-noelf $W --out ...             # the same without the elf
  [L] python scripts/ml/train.py codex-cols $W ; lofo-table-cx / lofo-table-nocx   # + Codex features3d columns
  [L] python scripts/ml/train.py eval-full $W --groups lofo_models_all --out ...   # every 5th face of the FULL
        mesh, area accuracy ML vs today's unary, no mesh load (rows rebuilt from the cached per-face tables)
  [L] python scripts/ml/train.py curve-table $W --groups cgs,saree,saint,football,elf --out ...  # learning curve
  python scripts/ml/train.py lofo-colour $W --scales 12 --out ...   # full graph cut ML vs today          heavy
  python scripts/ml/train.py fault-data $W [--max-faces 2000000]    # wrong_colour --ml-dump per pair      heavy
  [L] python scripts/ml/train.py lofo-fault $W --out $W/lofo_fault.json
  python scripts/ml/train.py fit-colour $W ; python scripts/ml/train.py fit-fault $W   # -> scripts/ml/models/

Results (2026-12-15, leave-one-figurine-out on 13 figurines; full numbers in CHECKPOINT.txt)
  Colour: ML better on the elf (+7.2 pt of area: 96.8 vs 89.6), white tee, family, mala; worse on the saree
  (-2.4 / -6.0), serpent (-2.7), football, kylo, saint.  Graph cut (5 models): ML worse on 4 of 5.  -> DEFAULT OFF.
  The elf in training helps (saree bride 67 % -> 90 % of area).  Teal (owner remap) poisons training -> never trained.
  Codex features3d columns: mixed (saree bride +21 pt, saint -1.7 pt in the 5-group runs).  Learning curve flat after
  ~5 figurines at today's level.
  Fault ranker: AUC ~0.5 on hold-out (today's order too); not a gate.  Keep wrong_colour's rule gate.
  Next data that would help most: painted multi-colour figurine 3MFs WITH the art they were painted from (owner
  downloads, licence checked), then our own future rounds; Objaverse CC GLBs (Codex has 50 locally) only add
  unlabelled geometry/texture.
