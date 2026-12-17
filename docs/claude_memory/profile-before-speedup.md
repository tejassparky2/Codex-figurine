---
name: profile-before-speedup
description: Speed work starts with a profiler on the WHOLE chain (cProfile + wall clock per step), never with a guess; the 2-3x win on 2026-12-18 was file text I/O nobody had measured
metadata:
  type: feedback
---
Before any "make it faster" work, time every step of the real chain and profile the slow ones (`python -m cProfile -o x.prof`, sort by self time). Fix what the numbers show.

**Why:** owner 2026-12-18: "why this didn't happen when i was saying let's do fast and effective". Earlier speed work (scripts/speed.py: CuPy, Numba, GPU renders) sped up the maths, which we GUESSED was slow. Nobody measured the chain end to end. The profiler showed 60-80 % of a print file's time was reading/writing 100 MB of mesh TEXT with Python regex/formatting and one-core zip compression, repeated in 5-6 tools. Fixing that (scripts/fast3mf.py, scripts/fastzip.py, scripts/ready_checks.py) took a bride print file from ~260 s to 114 s with byte-identical results.

**How to apply:** every new tool: time it on a real 2 M-face job; anything over ~10 s gets a profile line in docs/SPEED.md. Every speed change gets an old-vs-new identical-output test (selftest_fast3mf.py, selftest_fastzip.py pattern). See [[gpu-render-nvidia]], [[quick-render-engine]], [[quality-first-then-speed]].
