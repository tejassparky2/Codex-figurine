---
name: fable-improves-opus-runs
description: "CURRENT RULE (owner 2026-12-20/22): the session does the work itself, on Opus 5.6; Fable only if the owner asks. Older role splits (Fable builds, Opus 5.5 xhigh workers) are history"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-15T15:11:48.567Z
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

**Update (owner, 2026-12-04, moving to the other account):** "replace opus extra effort with fable because fable take all usage at once but that method worked". Keep the family-70th method and split (coordinator + one worker on the live model, own folder, model-specific tools, REPORT.md, coordinator verifies/exports), but run the worker as **Opus at extra-high effort** (`Agent model: "opus", effort: "xhigh"`), not Fable. Method + brief template: docs/SCULPT_TRACE_METHOD.md.

**Result (2026-12-05):** the Opus xhigh worker took the couple r6 to GATE PASS (43/43). Its last spot (bride temple, no sculpted crease) passed only with a DESIGNED straight line (plane through the edge ends + mean normal), after a day of snapping/smoothing failed; see docs/SCULPT_TRACE_METHOD.md rules.

**Update (owner, 2026-12-15, usage limits reset): CURRENT RULE.** "you can use fable agent only for build main task but everything should be run by opus 5.5 fable 5.2 for hard task and build good things".
- **Fable 5.2** (`Agent model: "fable"`): ONLY hard tasks and building good shared tools: new reusable scripts and methods (e.g. change_reduce, a clay eye-opening tracer, detectors), and a fix that has already failed 2+ rounds on a live model.
- **Opus 5.5** (`model: "opus"`, effort xhigh for workers): everything else. Running jobs, colour rounds with proven scripts, exports, READY files, checks, renders, reports. The coordinator is Opus.
- Workers already running keep their model; the rule applies to new spawns.

**Update (owner, 2026-12-04 late):** "Not only fable sessio opus or agent opus anyon can make model related code if it helps". Model-specific code for a live job is allowed for ANY session or agent (main Opus session, Opus agent, Fable) whenever it helps the output; keep it in the job folder and log it.

**Update (owner, 2026-12-20 ~22:00, scarf lady after Fable r6-r6c): "don't use fable agent use opus 5.5".** The "fix failed 2+ rounds -> Fable" exception was tried on the scarf lady face (r6, r6b, r6c: 2 h, lash bevel worked, teeth/eyes/leaks not) and the owner called the result "Worst". Live-model colour rounds now go to **Opus 5.5 xhigh** workers, also after failed rounds. Fable only if the owner asks for it.

**Update (2026-12-22): CURRENT RULE.** The owner moved to Opus 5.6 ("use all features it provides so we can do better") and wants the session itself to do the work, not agents. Fable only if he asks. Measured: 5.6 is stricter than 5.5 on his circles, not proven sharper; see [[opus-5-6-measured]].
