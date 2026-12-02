---
name: figurines-stage-specific-paths
description: In the figurines repo, stage specific paths — never `git add -A`, the user keeps untracked work alongside the code
metadata:
  type: feedback
---

In `C:\Users\tejas\Documents\figurines`, always `git add <specific paths>`.
Never `git add -A` or `git add .`.

**Why:** the user keeps their own in-progress work untracked inside the repo.
On 2026-09-16 a `git add -A` swept `site/index.html` — a 61 KB website for their
business, "Sparky 3D Craft Co", written during the session — into a commit about
a colour-pipeline experiment. Caught it in the commit's file list and amended it
out with `git rm --cached` plus `--amend`, leaving the file byte-identical and
untracked.

**How to apply:** stage `docs/auto_coloring.md`, `scripts/<name>.py` and so on
by name. `projects/` and `archive/` are already gitignored, but untracked
directories at the repo root are not, and are likely to be the user's.
