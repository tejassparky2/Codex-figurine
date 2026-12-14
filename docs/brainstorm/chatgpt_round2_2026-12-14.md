# ChatGPT, brainstorm round 2 (2026-12-14), as pasted by the owner (download files NOT received yet)

- It compared Gemini's recommendations with its own round-1 plan, merged them into one design, and wrote three runnable prototype modules.
  The modules are C++ and Python, with pinned dependencies, install notes and tests.
- Status it reports:
  - exact multi-label mesh cutting: implemented;
  - triple-junction handling: implemented;
  - four-tool G-code reconstruction: implemented for the commands it supports;
  - multi-view edge and contour checker: implemented;
  - island and forbidden-contact detection: implemented;
  - A-Z automatic reviewer: 26 checks specified;
  - learning from earlier human corrections: regression method specified.
- Benchmarks it reports:
  - synthetic 2 M-triangle torus: 3.03 s, peak memory 545 MiB;
  - 10/10 unit tests passed;
  - the stricter sphere test rejected a sliver triangle.
- Its verdict on Gemini:
  - adopt signed distance fields, incidence gating and TPS registration, combined with shared surface boundaries;
  - keep the approved 0.40-0.45 mm lash width;
  - Gemini's widening and its unrestricted morphological clean-up could damage real details.
- Its own caveat: the code has only passed synthetic tests and a clean rebuild. It has not been tried on real Tripo models, the Orca profile, past corrections or U1 G-code.

Our notes (2026-12-14):
- Today's lesson: SCULPTED features follow the clay (memory clay-is-the-target). Art SDF and TPS registration apply only to SMOOTH designed features (bindi, borders, irises), not to brows, lids or hair.
- The most useful new piece is exact multi-label cutting with triple junctions. Our `pipeline/conforming_cut.py` cuts two labels at a time.
- The C++ part needs a compiler, which this PC lacks (cl.exe). That is the same blocker as nvdiffrast and PyTorch3D. Check whether it has a pure-Python fallback.
- Our equivalents: `scripts/qa_az.py` (14 checks) and `projects/lash_coupon/tools/gcode_predict.py`.

## Files received (2026-12-14 afternoon)
- Full text: `docs/brainstorm/chatgpt_round2_full_2026-12-14.md`.
- Code: 558 lines, unpacked locally in `external/chatgpt_qa_round2/` (git-excluded).
  - `cut.cpp`: exact multi-label cut with GMP rationals.
  - `rays.cpp`: G-code bead ray-caster.
  - `mesh.py`, `audit.py`, `edges.py`, `printcheck.py` and `report.py` wrap them.
- The C++ needs Linux g++ + GMP. WSL Ubuntu is installed on this PC but does not start (`HCS_E_SERVICE_NOT_AVAILABLE`, the Windows "Virtual Machine Platform" feature is off: needs admin + reboot).
- Decision: port the multi-label cutter to Python (`scripts/multicut.py` + `selftest_multicut.py`) and trial it on the bride's eye corners (skin / lash / white triple points).
- To adopt into qa_az:
  - spec check N, "paint follows clay": the miss behind the owner's "all left out";
  - J, forbidden contacts;
  - I, gaze measured from the fitted iris ellipse, not the clipped centroid;
  - Z, evidence completeness;
  - the circle-replay methodology in section 5.

## ChatGPT round 3 (2026-12-14 afternoon): `Clay_QA_Python`
- Full text: `docs/brainstorm/chatgpt_round3_2026-12-14.md`. Code unpacked locally in `external/chatgpt_round3/` (git-excluded), 1,255 lines of pure numpy/scipy. Its 10 tests PASS on this PC (I ran them myself).
- Modules: relief.segment (quadratic base fit with IRLS, multiscale relief, 7 masks), eye (soft-L1 sphere fit, crease DP for the top and bottom lid paths, lower rim stays skin), snake (DP surface snake with pinned ends, square or taper caps), review (measure = paint-follows-clay with signed offsets; cut_gate = parent-relative sliver gate), locks.
- Key advice:
  - replace the global Q > 0.01 gate with a parent-relative one: keep the 5,470 inherited slivers, reject only new ones;
  - never crop a sculpted feature to a width rule;
  - check against SEMANTIC masks, not all black;
  - the outer lid foot is uncertain and comes with flags.
- Being trialled on the real heads (stage 3 vs 4c) alongside Gemini's toolkit.
