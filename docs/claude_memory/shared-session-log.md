---
name: shared-session-log
description: "Several Claude sessions share the figurines folder - read SESSION_LOG.md first, update and commit it after every step"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-02T17:49:00.927Z
---

On 2026-11-30 the owner said: "another claude session goona also work on this folder and project so always write push note what all we learnt know and do so both session can work with upto date".

**Why:** parallel sessions otherwise redo work or contradict each other. Since 2026-12-02 the repo HAS a remote: after the commit, push it (`git push origin master:figurines`, see [[push-everything-to-github]]).

**How to apply:**
- At the start of any task, read `SESSION_LOG.md` in the repo root.
- After every meaningful step, update its job state, rules learned and next steps, then commit:
  - `git add SESSION_LOG.md <changed files>`;
  - never `git add -A`.
- Keep customer names out of it and use job IDs. See [[figurines-stage-specific-paths]].
