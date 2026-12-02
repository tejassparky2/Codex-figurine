---
name: fable-improves-opus-runs
description: "Roles: Fable improves the pipeline; Opus runs jobs. Since 2026-12-02 Fable may also make model-specific tools for a live job when that gives a perfect output (owner: output perfection first)"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-01T19:29:06.604Z
---

Owner (2026-12-02): "I want fable to improve pipeline not work on it, working is your job, improving is fable's" and
"better than saying fable build this model, say it to enhance/improve full pipeline so all models get better coloured in future".

- **Fable 5.2 (improvement agent):** research methods and build reusable tools, rules and tests for the whole workflow, both styles and all products.
  - Benchmark on several past jobs (Pixar: hiker, garland; semi-realistic: cap bust, army/doctor couple, family #00025).
  - Never edit a live job folder.
  - Report each step with the new default commands.
- **Opus 5.5 (executor):** run the customer jobs using Fable's tools. Feed back measured lessons (what failed, what worked) so the next tool is better.

**Update (owner, 2026-12-02 04:50):** "If Fable can't make a good reusable tool it's ok, let it make tools for the specific model, but let the output be perfect." A perfect output for the current job comes first. Fable may now work on a live model with model-specific tools, in its own folder (e.g. `<job>/color_rNN/`). Opus verifies the result, exports and gates it.

**Why:** a job-scoped brief makes Fable patch one model; the owner wants every future model coloured right first time.

**How to apply:** when briefing Fable, scope it to the pipeline, not the current job. Pass the live job's circles only as test cases among others. Design doc: docs/WORKFLOW_V2.md, docs/RULES.md. Tools so far: scripts/circles.py (owner circles → fixtures on the exported 3MF), scripts/object_score.py. Related: [[measure-colour-rounds]], [[keep-improving-coloring]].
