# Round 3 | Paint the sculpt first

**Make the clay the reference for sculpted features.** Your longer brow and raised upper lid passed the visual test despite lower art agreement. Removing the competing art loss is the first fix. The permanent rule has a second consequence. If a feature is longer, wider or more curved than expected, the width rule must never crop its sculpted extent. Keep art constraints on the smooth iris, bindi and designed trim. Keep a separate print-survival check for both types.

The companion archive is a CPU-only Python 3.12 prototype. It generates candidate masks and measurements. It does not authorise an automatic production commit. In particular the tests found uncertainty at the outer foot of the synthetic lids. No customer data was used.

## 1. What to run today

Extract the archive into a separate directory. From PowerShell in that directory, with Python 3.12 installed, run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe tests.py -v
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe demo.py 0.01548
```

The last command is the larger benchmark. The archive includes the two recorded outputs as results.json and benchmark.json. No C++ compiler, WSL, GPU or new geometry package is required. Tests use NumPy 2.3.5 and SciPy 1.17.0. The clean build was tested on Linux with Python 3.12, not Windows.

For an actual model work locally. Do not upload it. Make a copy of landmarks.json with both eye centres in left-to-right image order, nose tip, outward face normal and target person ID. These must be in the same 3D frame as v. Use a face normal pointing toward the viewer. Optional half_width is a single opening half-width in mm when the default 2.6 × eye spacing / 9 is unsuitable. It is a size prior, not the final corner location.

```powershell
.\.venv\Scripts\python.exe relief.py head.npz landmarks.json candidate.npz
```

The input uses v (N,3) in mm, f (M,3) zero-based oriented indices, l (M,) integer labels and person (M,) IDs. Optional blocked (M,) boolean excludes frames or other known obstructions. The result contains seven boolean arrays in the original face order, two curve arrays in world coordinates, two pairs of corner indices and flags. The program does not overwrite l. Use integer IDs from your actual palette.

```python
import numpy as np
from surface import Surface
from relief import segment
from review import measure

z = np.load("head.npz")
S = Surface(z["v"], z["f"])
# lm is the parsed job-specific landmark dictionary
m, eyes, flags = segment(z["v"], z["f"], z["l"], z["person"],
                         lm, pid=lm.get("pid", 0), blocked=z.get("blocked"))
# existing_brow is the actual semantic brow mask, separated from hair and lash
stats = measure(S, m["brow_ridge"], existing_brow)
```

The example deliberately expects an existing semantic mask. Comparing the brow with every black face on the figure would count the entire hair mass as spill. Keep sublabels even when all use black. For a white-only check subtract the approved clipped iris from the opening, or compare the opening against the union of iris and white.

## 2. Test evidence

Ten test methods passed, including a three-level occlusion test for sphere fitting, screening clean and corrupted paint, blocked frames, a turned-under tube, graph snake, two end profiles, inherited and new slivers, island and zone locks. The synthetic facial patch is a curved open surface with a known underlying cap, deep socket transition, two raised lids, two brow pads and a rounded fringe rooted in a hair mass. It is intentionally simpler than a Tripo mesh. The separate tube fixture has a real reverse-facing underside. It does not replicate a fused glasses hinge.

### Wrong paint found with estimated masks

The 112,976-face fixture has 0.065 mm grid spacing, 0.012 mm independent depth noise and scattered 0.045 mm perturbations. The first numeric column is the exact injected surface area measured against the analytic truth at face centres. The next two use independently estimated geometry masks and the worse of the two directional absolute p95 offsets. The trial screen triggers above 0.15 mm.

| Defect | Injected mm² | Clean p95 mm | Defective p95 mm | Result |
|---|---:|---:|---:|---|
| Brow tail left skin | 0.998 | 0.068 | 0.568 | Flag |
| Eye white crossing lower rim | 3.057 | 0.106 | 0.797 | Flag |
| Skin-coloured fringe tip | 0.676 | 0.085 | 0.939 | Flag |

The same three tests flagged the injected faults on the 2,001,050-face fixture. Clean p95 values were 0.028, 0.117 and 0.041 mm. These are two samplings of the same synthetic design. Three successful fault types do not establish production recall. The screening threshold is a starting value. A short tip can disappear in a percentile, so retain the maximum, missing area and named endpoints as independent tests.

For the smaller model, using the estimated opening against a clean analytic opening still gave about 1.68 mm² of apparent off-target area. The conservative guard shrinks the opening. Reporting only zero lower spill would hide this underfill. The synthetic area-weighted IoUs were 0.892 eyeball, 0.861 upper lid, 0.864 lower rim, 0.971 brow, 0.998 hair mass and 0.937 strand. The eye fit returned an ambiguous outer rim foot for each eye. Treat those flags as unresolved. Both tests had zero estimated eyeball area on the known lower rim. The result is not a production pass.

### Timing for two million faces

| Module | Time or planning estimate | Scope |
|---|---:|---|
| synthetic.py and demo.py | 1–5 s estimated to generate | Dense front patch, excluding subsequent analysis |
| surface.py | About 1.20 s measured for graph plus injected fixture setup | Reuse the same graph for all checks |
| relief.py with surface.py and eye.py | 11.19 s measured | Two eyes, base, multiscale fields, brow, hair and seven masks on 2,001,050 faces |
| eye.py | 0.2–2 s per eye estimated within total | Cap fit, chart and two coupled-by-order paths |
| snake.py | 0.05–3 s per short arc estimated | Crop to 5k–30k corridor faces and 40–100 samples. Never solve a path over all 2M faces repeatedly |
| review.py measure | 0.98–1.10 s per feature measured | Both directions with cached mesh. With separate crest masks, budget another 0.5–2 s |
| review.py cut_gate | 0.5–4 s estimated | Input and child quality and parent checks. Batch by source for 4M inputs |
| locks.py and commit | 0.3–3 s estimated | Same-label components, locks and scope test |

These are CPU measurements or labelled estimates. Real windows, nonuniform tessellation and occlusions can change costs. The dense case has 0.01548 mm grid spacing, finer than the target face edges. It tests memory and work count. The smaller case better resembles the requested sampling. Process each person separately and release temporary arrays before the next check. The tests do not measure the existing cutter, 3MF decoder, slicer, or U1.

## 3. Reference surface and relief

Use a head frame independent of print tilt. Origin is the eye midpoint. Orthogonalise the eye axis against the outward normal. Use the nose to identify down. Crop the target person's faces and preserve original face IDs. Check winding first. Opposite normals invalidate the visible-sheet test.

**Base.** A free smoothing pass through sockets would reproduce the sockets and erase part of a brow. The code instead excludes eye ellipses, brow boxes, nose bridge, high scalp, back sheet and blocked faces. It takes one median depth sample per 0.24 mm XY cell and fits the quadratic z = a + bu + cv + du² + euv + fv² in normalised head coordinates. Ten iteratively reweighted least-squares iterations with a Cauchy weight suppress outliers, using a 0.04 mm residual scale floor. Extrapolate across excluded holes only for macro relief. Inside the eye use the sphere as a separate local base.

**Noise.** Build the dual graph only across edges with exactly two incident faces. Near-degenerate faces remain connected. Diffuse centre coordinates with positive area-limited weights and project the displacement on locally averaged normals. The three target radii are 0.075, 0.16 and 0.32 mm. These are curvature proxies, not exact principal curvatures. The step count is capped at 100. On highly variable density, determine the realised radius with an impulse response on the patch, or use a local metric fit. Never divide by a sliver's tiny area to obtain an unbounded cotangent weight. Use original coordinates for the final labels.

**Brows.** Grow the connected low-threshold wall from a high-confidence central seed. Starting values are 0.115 mm high for seeds and 0.058 mm for support, with a weaker 0.032 mm path where multiscale curvature supports it. Do not shorten to a 2D endpoint. For an accepted tail, pin the last supported cross-section before any contour adjustment. Compare the full wall and both tip neighbourhoods independently. A continuous bridge into hair, a unibrow or a forehead fold can defeat these priors. A missing seed is a review condition.

**Limit of the frontal fit.** The candidate segmentation uses relative anatomy and fixed search windows. It cannot uniquely infer the full scalp, hair and glasses from four landmarks. A smooth bald head and painted hair with identical geometry are indistinguishable from geometry alone. The rear cap is explicitly marked inferred. Retain accepted rear labels outside scope. Do not commit the rear prior as a new hairstyle.

## 4. Stop eye white at the first lid foot

1. Fit a robust sphere to an exposed central ellipse, ignoring frame faces and reverse-facing sheets. Use the soft-L1 loss at scale 0.035 mm with a weak centre/radius prior. The initial radius is 1.65 times the opening half-width. Allow ±36% variation. The tests remove 40%, 50% and 60% of a sampled cap by vertical cropping and inject outliers. They test radius recovery on a known spherical cap. A very flat visible patch, a tilted eye, an ellipsoid or a frame covering the central strip can underconstrain the solve. Flag residual p75 above 0.065 mm or implausible radius before publishing.
2. Form signed radial residual r = distance to sphere centre minus radius. A lid can lie on the same sphere within noise. A threshold on r alone is exactly the lower-rim failure to avoid.
3. On a 0.04 mm chart median-resample five nearby faces, then smooth more along the lid than across it. At a candidate point compare r to points 0.12 mm inward and 0.16 mm outward. Reward a valley followed by a rise. The 0.055 mm and 0.12 mm normalisers preserve shallow evidence. Penalise departure from the ball on the inner side. Optimise separate top and bottom paths by dynamic programming with a slope cost. This aggregates 0.05–0.10 mm crease evidence across neighbouring columns instead of requiring every triangle to show it.
4. Find the central contiguous opening and follow the narrowing gap to both ends. Extrapolate at most 0.24 mm to the local intersection. Join there, enforce strict ordering elsewhere and return one closed polyline with two explicit corner indices. Samples are lifted by barycentric interpolation on the visible local sheet. Unsupported samples use estimated depth and produce a flag. Segments between samples are chords. Embed them into the original faces before passing them to an exact surface cutter.
5. White eligibility requires the correct side of both paths, membership in the central connected ball, absolute radial residual below 0.105 mm and a provisional 0.035 mm inward margin. An iris must also be clipped to this domain. Do not fill beyond the outer corners. The margin is a conservative face-centre classifier. Where the geometry is certain, use the subtriangle crease itself as the interface when cutting. Do not deliberately leave a parallel skin stripe. Check underfill separately.
6. Follow the residual peak outward until it falls below the larger of 0.045 mm or 26% of the peak. An obscured foot uses a tentative mirrored width and generates a warning when frequent. The upper and lower candidates are disjoint from the opening. Only the upper raised clay becomes lash black. The lower rim normally stays skin. Where no crease separates two equally plausible paths, freeze the previous accepted area. Never enlarge the opening merely because projected white coverage improved.

For glasses use the existing face-ID renderer to identify the frame component at oblique views or use previously accepted semantic frame IDs. Supply that mask as blocked. The example does not automatically recognise an arbitrary fused frame. Inspect the front and ±45°, ±70° and ±90° views. A blocked strip tests exclusion, not reconstruction of invisible eyeball geometry. Preserve a man's accepted lash when the replacement fails his own print-survival baseline. Do not transfer the other head's 0.91 score as a universal threshold.

## 5. Fringe tips, fusion and width

The strand detector uses connected high hair roots, a weaker growth barrier down the forehead, reverse-facing walls and projected skin behind the strand. It uses the actual mesh graph for propagation. It never paints a nearby forehead triangle merely because a strand is close in XYZ. The test tube is an independent open sheet passing through the root zone. Its underside is reachable by going around its walls. It is not a watertight anatomical replica.

**Seam policy.** At a hair-to-hair join, union strand and mass before generating any colour boundary. A semantic seam between two black regions has no filament boundary. At a hair-to-skin fusion, the supported ridge and its sidewalls win to the last foot. The forehead wins beyond it. At a glasses junction an accepted frame is immutable. If both are black merge their physical regions but keep provenance. If frame and hair differ and there is no resolvable foot, reject the change at that contact. Do not guess which part owns a welded sheet.

The implementation performs a limited intrinsic closing at 0.115 mm within unprotected support followed by a proximity-to-existing-strand test for assigning the semantic strand label. It cannot bridge a large discontinuity, guarantee the correct fusion seam or infer a missing strand from skin. If a notch persists, an additional production cue is a two-sided thickness check. Cast inward from each candidate wall in a narrow cone, ignore the source faces and accept opposite normals on the same part. Use median exit distance and dispersion to distinguish a thin strand from a solid forehead. Require consistency along the branch and stop near a junction where the rays hit several parts. This thickness refinement is a recommendation, not included code.

**Width.** For a designed black lash the intersection of the two owner rules is 0.42–0.45 mm. Start at 0.435 mm where it is a new designed band. Keep a proven 0.425 mm design when it still prints. For actual raised upper lids retain the entire relief even above 0.45 mm. Do not mask it down to a constant strip.

For a strand, construct a central path through credible crest samples. Check geodesic clearance to each side and a connected core after 0.21 mm erosion. review.width_samples gives a discrete two-times-clearance estimate from the interior to the closest boundary face. Endpoints need independent inspection. Graph anisotropy and centroid sampling prevent certification. A proposed 0.42 mm expansion must stay within authorised clay. A 0.31 mm isolated sculpt with no permitted expansion cannot satisfy both width and clay rules by painting alone. Flag the job, leaving the approved labels unchanged. Do not use a global radius to erase thin details.

For final acceptance run the existing G-code reconstruction at the actual 45° orientation. Sample perpendicular to the strand axis in tangent coordinates and check connected exposed black width against 0.42 mm. Report the smallest width, missing interval, survival and tool identity. Layer quantisation and finite nozzle width are separate effects. A narrow mesh pass is never proof of deposited width. When the simulated bound overlaps 0.42 mm, use coupon uncertainty and leave it unverified. The package does not include your printer-specific reconstruction.

## 6. Surface snake instead of Gaussian end smoothing

Use snake.snake(S, anchors, attraction, allowed). Inputs are ordered face indices, one normalised crease score per face and an allowed corridor. Place provisional samples every 0.10–0.15 mm. Split a loop at its named corners. Call once for each upper and lower arc, reversing one before joining. Pin brow tails separately. Restrict allowed to the local sheet and exclude hinges and accepted edges. The solver cannot cross a disconnected gap.

For controls pᵢ, score the sum of four terms

- Negative feature-specific crease score. Use a valley score at the brow foot and a crest score only for the central spine.
- 0.24 times the squared intrinsic displacement divided by the 0.17 mm search radius squared.
- 0.5 times the squared relative change in spacing.
- 1.2 times the squared tangential second difference divided by (0.10 mm)². Remove acceleration in the local normal direction, so bending around the head is less penalised than tangential jitter.

Dynamic programming keeps consecutive candidate pairs, up to nine choices per sample. First and last controls have exactly one state. Connect selected controls with shortest paths on the allowed face graph. Reject repeated faces. snake.ribbon makes a square cap or a taper terminating at a finite minimum, clipped by tangent end planes. Only use this cap generator for designed shapes. Never square off a real sculpted tip to improve smoothness.

The discrete output is a connected scaffold. A path following face centres is still discretised. Feed the controls to the existing zero-field subtriangle cutter after projecting the final interface. Do not rerun blurred multi-label scores over accepted regions. Suggested tuning on a staircase is to increase bending on the interior only while forcing displacement below one validated foot tolerance. Compare both tail coverage and cross-section error after every solve. Uncertain geometry is not automatically improved by making its contour straighter.

## 7. Replace the global sliver veto

Use review.cut_gate(v,f,new_v,new_f,parent). It expects the original parent face index for every child. Quality Q is 4√3 times area divided by the sum of the three squared edge lengths.

- Count old Q below 0.01 and retain unchanged usable slivers. A 5,470-face legacy count is a baseline, not a reason to reject every edit.
- For a previously good parent, reject a split producing Q below 0.01. If the parent was already below the floor, reject a below-floor child losing more than 5% relative quality. The 5% allowance is an engineering starting point. Log both absolute and relative values. Extremely bad inherited faces crossing a guide deserve separate conditioning even when this heuristic passes.
- Reject collapse, nonfinite quality, flipped orientation, missing parents, area mismatch and altered single-child geometry. Continue to run your independent manifold, edge pairing, quantised export and intersection checks. Equal summed areas alone cannot exclude overlapping children.
- First try alternative triangulation of the same cut. If no safe triangulation exists, permit a small in-corridor refinement only where the original surface can be preserved. If using local remeshing, work on a copy, pin corridor boundaries and retain provenance. A changed triangulation without an exact parent map requires a common overlay to prove the zero-change lock. Never apply a global mesh repair to a finished customer model.

For Windows, PyPI lists a CPython 3.12 Windows x86-64 wheel for [PyMeshLab 2025.7.post1](https://pypi.org/project/pymeshlab/2025.7.post1/#files). Use binary-only installation in a separate experimental environment. A wheel solves installation, not preservation of semantic labels or the original surface. I did not install or test PyMeshLab or gpytoolbox. The default decision is parent-relative validation with no remeshing dependency.

## 8. Check N and the final lock

review.measure takes two boolean masks on one surface. Compute unpainted area from clay AND NOT paint, and off-relief area from paint AND NOT clay. Use actual triangle areas. Augment the face dual graph with nodes at common-edge midpoints. Run multi-source shortest paths from each boundary to the other. Weight percentiles by interface length. A negative signed displacement means paint fell inside the clay extent. Positive means overshoot. Report both signed p05 and p95, absolute p95 and maximum. Missing boundaries return unavailable, never a perfect score.

The optional crest and painted_crest arguments accept narrow centre strips for an independent ridge check. Compare their boundaries using the same convention. These are graph distances and a strip-based crest proxy, not exact continuous geodesics or an automatic anatomical crest annotation. For disconnected or multiple features pass each named region separately. Never match left and right brows as interchangeable. For tiny tips evaluate the local endpoint corridor because a complete missing tail may occupy less than 5% of the total interface.

Two sources of evidence must stay independent. For synthetic tests use the analytic ground truth. In production cache the unpainted clay analysis before modifying labels and use independent cross-sections and face-ID renders to challenge it. Measuring a mask against itself always yields zero. If the same detector defines the paint and the check, a missed ridge can go undetected.

### Minimal execution order

1. Save immutable original labels, printer transform, prior accepted survival, feature IDs and exact edit mask. Work on the requested person and requested feature only. A failed confidence check retains the old state.
2. Estimate clay and support from geometry. Keep masks separate for each person and preferably each eye. Resolve contacts and pin corners. Review visibility gaps before any paint change.
3. Establish immutable eye opening, lower rim exclusion, raised lid and brow extent, full hair support and protected frame. Generate only the requested smooth designs, clipping iris inside the opening. A black iris and a black lid can share a filament while retaining separate rules.
4. Adjust authorised interior arcs. Apply the existing conforming cutter once. Transfer old labels, the edit zone and locked masks by parent to children. For a partial parent edit, subdivide the authorisation boundary first. A face-centre test alone does not prove zero outside area.
5. Run island and leak proposals only on unlocked, editable faces. Reapply hard masks last with locks.apply. It rejects conflicting locks, preserves the outside label, and rejects connected physical islands below 0.5 mm². For a one-eye request pass one-eye masks, not the combined left/right arrays. If the other eye is outside scope and would change, the lock rightly stops the job.
6. Verify parent quality, connectivity, scope and paint-following-clay scores. review.outside_change requires exact equality outside the authorised region and rejects even one changed child. Recheck on independently decoded 3MF using the preserved provenance. No cleanup after this point.
7. Run the real oriented slice and G-code review. Any new loss on an unchanged feature or survival regression on a requested feature triggers rollback or review. Compare to that exact figurine's previous accepted version. Keep all unverified jobs out of automatic approval.

**Implementation boundary.** The modules supply detectors, curve and graph utilities, measurement primitives and commit guards. They do not automatically infer all glasses seams, turn the sampled polyline into cutter inputs, validate every possible topology, or guarantee a 0.42 mm physical width. Tests did not cover a real customer mesh, true fused hair-to-frame geometry, full rear hairstyles, non-spherical eyeballs, final 3MF, the Windows environment, or a U1 print. No production threshold should be inferred solely from the clean synthetic run.
