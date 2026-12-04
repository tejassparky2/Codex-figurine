---
name: codex-figurine-repo
description: "The user's Codex workflow repo (github tejassparky2/Codex-figurine) is cloned at Documents/Codex-figurine, registered as skill wedding-figurine-u1, and runs from the e3d venv with a Windows EGL shim"
metadata:
  node_type: memory
  type: reference
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-25T12:50:09.128Z
---

- **Repo:** https://github.com/tejassparky2/Codex-figurine, cloned 2026-11-18 to `C:\Users\tejas\Documents\Codex-figurine`.
- **Why it matters:** the user says Codex did the garland couple better and asked to use its A–Z workflow (`wedding-u1-skill/NEW-MODEL-PROMPT.md`) for new models.
- **Skill:** a junction at `~/.claude/skills/wedding-figurine-u1` points to `wedding-u1-skill`.
- **Python:** `C:\Users\tejas\.venvs\e3d\Scripts\python.exe`.
  - That venv already had the pinned numpy 2.3.3, scipy, trimesh 4.12.2, PyMaxflow, embreex and moderngl.
  - Added: opencv-contrib-python 5.1.0.95, reportlab 4.4.9, pymeshlab 2025.7.post1, pymeshfix 0.18.1.
  - Later the same day, after the user freed disk space (21 GB free), installed the FULL `reviewed/requirements.txt` (which includes `requirements.lock`): mediapipe, onnxruntime, fal_client, pymupdf and the rest. pip check is clean.
  - GOTCHA: the lock lists both opencv-python and opencv-contrib-python. Installing opencv-python second overwrote cv2 and left `cv2.ml` without RTrees_create, which `reviewed/paint.py` needs. Fix: `pip install --force-reinstall --no-deps opencv-contrib-python==5.1.0.95`. Re-run it after any reinstall of the lock.
- **Windows shim:** the repo calls `moderngl.create_standalone_context(backend='egl')`, which is Linux-only. `site-packages/sitecustomize.py` in the e3d venv drops that argument on win32. Since 2026-12-05 the same file also forces the NVIDIA RTX 3050 ([[gpu-render-nvidia]]); never overwrite it without reading it.
- **PyMeshLab:** 8 plugins fail to load (booleans, alpha wrap, 3MF I/O…). Decimation, the only thing `repair.py` uses, works.
- **Verified:** `scripts/layer_colors.py` reproduced the README's 1,875 bands on the wedding guide.
- **What it is:** colouring and inspection tools on an EXISTING textured mesh (graph cut, random forest, GrabCut on contacts, depth-buffered masks, 10-view PDF, leak audit, Orca paint diff). It does not fix face geometry. Masks and cameras are wedding-specific and must be re-traced for each new model.

- **Layout since 2026-11-18** (set up by the cloud session, see [[codex-figurine-cloud-session]]):
  - Claude works only in `claude works/<job>/`; Codex works in `codex works/`.
  - `jobs/<job>/` holds the owner's neutral brief and `judge/`. Never edit another agent's folder or the judge.
  - Every job follows `FIGURINE-AGENT-PROMPT.md`: nothing ships until `wedding-u1-skill/coloring/approved_match.py` returns PASS. Exit codes: 0 PASS, 1 FAIL, 2 CANNOT_JUDGE, 3 NEEDS_REVIEW.
  - Before a job, read `improvements/INDEX.md`. After it, write `submission.json` and run `python scoreboard/score.py run <job>`.

Related: [[clean-edges-contour-split]], [[tilt-breaks-height-swaps]].
- **GOTCHA (2026-12-01): the clone was single-branch** (`remote.origin.fetch` was `+refs/heads/main:refs/remotes/origin/main`).
  - The owner's other sessions push work to other branches: `ccr-*` cloud sessions, `claude/family-00025`,
    `claude/couple-army-doctor`, `claude/man-with-drink-r2`, `ai-lab/orchestrator-v1` and the Codex branches.
  - Fixed: the refspec is now `+refs/heads/*:refs/remotes/origin/*`.
  - Run `git fetch origin --prune` in PowerShell (bash git had no credentials), then read the branches with
    `git show origin/<branch>:<path>`.
  - The owner says to read ALL branches before colouring: the proven per-job tools live there.
