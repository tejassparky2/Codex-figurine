# Start prompt: continue the "perfect colouring" work on this PC (any account)

Paste the block below into a new Claude Code session opened in C:\Users\tejas\Documents\figurines.

```text
You are continuing the figurines project on the owner's PC. A previous account ran out of its weekly limit; everything it did is committed and pushed.

FIRST:
1. git fetch origin; git merge origin/figurines
2. Read, in order:
   - CLAUDE.md;
   - SESSION_LOG.md (the last 8 entries);
   - docs/OWNER_REQUESTS.md (the last 40 lines);
   - docs/PERFECT_COLOUR_ROADMAP.md (all of it, especially "Fable review");
   - docs/ML_PLAN.md;
   - scripts/ml/CHECKPOINT.txt (the last 60 lines);
   - docs/FABLE_ROUND2_PROMPT.md;
   - docs/SCRIPT_REGISTRY.md;
   - docs/PROVEN_METHODS.md.
3. Python: C:\Users\tejas\.venvs\e3d\Scripts\python.exe. Run the selftests before changing shared code and after.

GOAL (owner): "perfect coloring" = every colour stays exactly in its region with clean, non-jagged edges, MAINLY THE FACE: eyelashes, eyebrows, hair edges, teeth (lips, eye corners). Which spool a slot prints does NOT matter (owner: "blue model, green spool in the blue toolhead, no problem"). Score with region purity and edge metrics, independent of which colour a region has. The measure is owner review rounds per job: today 3-5, target 1 round with nothing circled. Focus on SEMI-REALISTIC (wedding couples, faces, jewellery, borders): that is where most rounds go.

OWNER RULES you must keep:
- The ART decides which colour each sculpted part gets; the CLAY decides every edge.
- Only faults a 0.4 mm nozzle / 0.16 mm layer will print count.
- Reusable shared scripts only; no per-model code without a strong need.
- Never delete old rounds or models: they are training data.
- Customer photos, art and models never leave this PC: no cloud, no Drive, no uploads.
- PC: 16 GB RAM, no upgrade. At most 2 heavy jobs at once. Wait while free RAM < 3 GB. One big mesh in memory at a time. One GPU job at a time (RTX 3050, 4 GB).
- No READY / print files and no Tripo spend without the owner's OK.

WORK, in this order:
1. Check `git branch -r` for origin/cloud/fable-round2. If it exists, review it and run its selftests; merge only what passes. Then use its tools. If it does not exist, build the 5 tools in docs/FABLE_ROUND2_PROMPT.md yourself, in scripts/qa/, with selftests:
   - clay_parts;
   - colour_spec;
   - inject_faults;
   - disagreement;
   - art_pixel_test.
2. Run Fable's kill tests on the real jobs (data paths: scripts/ml/data.py and docs/DATA_MANIFEST.md):
   - #2 art pixels: the couple_gown_sherwani bride gold area. Are the art pixels nearer gold than skin? Pass >= 80 %.
   - #3 disagreement: the rule-based vs the LightGBM output (scripts/ml, `auto_colour.py --ml`), against the owner circles (cgs 55 circles, football 16, family). Pass: >= 70 % of circle area within <= 10 % of the surface.
   - #1 per-part ceiling: clay_parts with each part's true majority label, on the 13 figurines. Pass: cgs bride >= 85 %, family >= 80 %, mean >= 97 %.
3. FACE EDGE KIT first (the owner priority): for the semi-real faces (saree bride/groom, cgs bride/groom, family), measure the lash, brow, hairline, teeth, lip and eye-corner boundaries against the clay crease (mm) and their wiggle at 0.4 mm, then improve the shared tools (decal_refine, face_primitives, r2_eyes-style fits) until the edges sit on the clay and are smooth. Render 3x close-ups at yaw 0/±35 and look at every one. (A light part -> slot colour_spec is optional, only to keep regions separate.)
4. Injected-fault calibration:
   - inject faults into accepted finals;
   - score wrong_colour.py and colour_spec check per fault class;
   - tune thresholds ONLY with held-out jobs;
   - target recall >= 90 % per class at <= 3 false alarms per model, and football >= 8/16 circles.
5. Report to the owner in plain English, with tables:
   - each test's pass/fail with numbers;
   - which roadmap steps are now worth building (M1 art vote, re-texture from flat art, face landmark kit, confirm UI) and which are dead;
   - ask before any spend.

HOUSEKEEPING after every meaningful step:
- append to SESSION_LOG.md (what you did, numbers, what failed);
- commit specific paths only (never `git add -A`; `git add -f` for project .py/.md/.txt);
- push: `GIT_TERMINAL_PROMPT=0 git -c credential.interactive=never push -q origin master:figurines`;
- never push meshes, npz, GLB, 3MF, renders, photos or customer data;
- commit messages end with "Co-Authored-By: Claude <noreply@anthropic.com>".
- Use background agents for long runs, but keep the RAM rules. Write checkpoints to scripts/qa/CHECKPOINT_perfect_colour.txt every ~30 min, so another account can continue.

OPEN ITEMS THAT NEED THE OWNER (do not do them alone):
- Saint job (projects/saint_serpent_throne): round 4 is closed. Next: new art with the serpent's body coiled behind him like input/ref_narasimha_coil_back.jpg -> owner approval -> Tripo (~70 credits, after his OK; the Tripo MCP uses Studio subscription credits) -> colour with the saved rules.
- The owner should turn ChatGPT's "Improve the model for everyone" setting off (privacy: customer photos).
```
