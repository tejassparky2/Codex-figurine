# Brainstorm round 3: paint that follows the SCULPT (give the same prompt to ChatGPT and Gemini)

Paste everything below the line. Do not upload customer models, photos or renders. The prompt is self-contained.

---

We print multi-colour figurines on a Snapmaker U1: 4 tool heads, FDM, 0.16 mm layers, 0.4 mm nozzle, tilted 45 degrees face-up.

**The models:**
- Tripo AI sculpts, 1-4 M triangles, about 0.03-0.08 mm edges on the face.
- Units are mm; the figure is 130-200 mm tall and the head is about 25 mm.
- Colours are painted per triangle (Orca `paint_color`), with 4-6 labels: skin, black, white, gold, green, red.

**Our own code** (Windows 11, Python 3.12, numpy / scipy / numba / moderngl / CuPy, RTX 3050 6 GB):
- a GPU face-ID renderer at any camera;
- a conforming 2-label cut along the zero set of a vertex field;
- an exact multi-label cut ported from your round-2 `cut.cpp`;
- signed-distance tools and crease min-cut + Gaussian contour smoothing;
- an A-Z reviewer (14 checks);
- a G-code as-printed reconstruction.

**C++ is allowed** (owner 2026-12-14): g++ via MSYS2/MinGW on Windows, or Linux (WSL), with GMP. Python wrappers are preferred so we can call it from the pipeline.

## What went wrong in round 2 (real results, 2026-12-14)

We scored brows, lashes and eye whites against the 2D ART: IoU, art-SDF, TPS-warped outlines. They matched the art, and the owner still rejected them in one look: "Eye eyebrows lashes hair edges all left out".

- **Brows.** The clay brow ridge runs about 0.8 mm longer than the art brow, so its tails were unpainted skin.
- **Lashes.** A designed constant-width lash band sat above the sculpted upper lid, which was left skin.
- **Eye whites.** They spilled past the eyeball at the outer corners (white "wings" seen from 45-90 deg). After the fix, they ran over the sculpted LOWER lid rim by 0.3-0.5 mm.
- **Hair.** Sculpted fringe strands hanging over the forehead had skin-coloured tips and undersides.
- **Owner rule (now permanent):** a SCULPTED feature is painted on its CLAY: the whole relief, walls and tails included. Art matching applies only to SMOOTH designed features (bindi, irises on a smooth eyeball, cloth borders).

What worked in round 4 (clay-traced, one head):
- **Brows:** the whole ridge, crease min-cut + csmooth sigma 0.5, min width 0.42 mm.
  - Length 6.0 -> 6.8 mm; as-printed survival 0.76 -> 0.87.
  - Brow IoU vs the art FELL (0.31 -> 0.28), which is expected.
- **Upper lid:** black = all raised lid clay. Lash area 4.3 -> 9.0 mm2; survival 0.87 -> 0.91.
- **Eye white:** eyeball sphere fit, white only on the sphere inside the lid opening. The upper-lid spill dropped to 0, but the lower-lid spill remains.

What failed:
- **Clay-traced eyes on a man with glasses:** lash survival 0.86 -> 0.79.
- **Fringe tips painted black:** 2 notches where strands fuse into the scalp.
- **Hairline windows near the glasses hinge:** notches.
- **Re-cutting finished labels with smoothed multi-label scores:** boundaries 4-7 % smoother, but corners rounded and lash/brow tips went fringy.
- **Your C++ cutter's Q > 0.01 gate would reject every real Tripo mesh:** one head has 5,470 input faces with Q <= 0.01.

## What we want from you this round

Give working code: Python (numpy / scipy / numba; optional CuPy or moderngl), with C++ for hot loops where it pays off (state the build line for MSYS2 g++ on Windows). Use this data contract: npz with `v (N,3) float mm`, `f (M,3) int`, `l (M,) int labels`, `person (M,)`. Every module needs a synthetic test we can run, and a timing estimate for 2 M faces.

1. **Relief segmentation of sculpted facial features.** Write a function that returns per-face masks for `brow_ridge`, `upper_lid` (lash clay), `lower_lid_rim`, `eyeball`, `hair_mass`, `hair_strand` (a strand hanging free of the scalp) and `scalp_boundary`.
   - Input: a head mesh plus 3-5 landmarks (eye centres, nose tip, mouth corners, face normal).
   - Requirements:
     - height above a robust fitted base surface (which base surface, and how to fit it on a face with deep sockets?);
     - curvature at 2-3 scales; creases as the boundaries;
     - must handle Tripo noise (micro-faceting, 0.02-0.05 mm bumps) and thin, near-degenerate triangles.
   - How do you find the lower-lid crease between the eyeball and the lid rim when it is only 0.05-0.1 mm deep?
2. **Eyeball vs lid separation.** Give a robust sphere or ellipsoid fit per eye when 40-60 % of the ball is covered by lids, and a rule for where white must stop (top and bottom), with tolerances. Return the opening as one closed curve with exactly two corners.
3. **Free strands and fused tips.** Hair strands hang over the forehead and fuse into skin or into the glasses frame. How do you paint the whole strand without notches where it fuses?
   - geodesic or thickness rules (shape diameter function?);
   - which side wins at the fusion seam;
   - how to keep the result >= 0.42 mm wide where it prints.
4. **Contours that follow creases but stay smooth.**
   - Today: min-cut on a crease-weighted graph, then Gaussian contour smoothing.
   - Problems: staircases where the clay itself steps (hairline at the temple), and teeth at the ends of features.
   - Wanted:
     - an active-contour or geodesic-snake formulation ON the surface that trades crease attraction against curvature;
     - pinned end points (lid corners, brow tips) and an explicit end shape (taper vs square).
5. **Near-degenerate triangles.** What is the right gate on real Tripo meshes for the exact cut:
   - a local remesh only along the cut corridor (which library: CGAL, geometry-central, pymeshlab, gpytoolbox?);
   - or a sliver rule that ignores input slivers and only rejects slivers created by the cut?
6. **"Paint follows clay" check (your spec item N), as code.**
   - Raised clay that is unpainted (mm2), paint off the relief (mm2), and signed crest/foot offset p95 per feature.
   - Run it on a synthetic head with a known brow ridge, a lid rim, strands, and wrong paint injected (tail left skin, white over the lower rim, a skin strand tip); show that it catches each one.
7. **Order of operations.** Given relief masks (1), eye geometry (2), strands (3) and contours (4), what is the minimal pipeline? Say which steps are LOCKED and re-applied last, so later clean-up (islands, leaks) cannot undo them.

Constraints that are fixed (owner rules):
- Lash band 0.40-0.45 mm where a band is designed.
- Minimum printed black width 0.42 mm.
- No colour island < 0.5 mm2.
- No hand painting.
- Never change a feature the owner did not ask to change.
- A regression lock outside the edit zone: 0 mm2 changed.

Format: one markdown file (decisions + reasons) and one zip of Python modules with tests. Say plainly what you did not test.
