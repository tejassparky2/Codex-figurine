# How Gemini ("neon") colours figurines, and how it differs from ours

**Written:** 2026-11-27, after the owner said Gemini's army/doctor colouring was better.

**Source:** Gemini's own scripts. Gemini runs in Antigravity as agent **neon**. It wrote no method document, so this is read from its code:
- `Codex-figurine/neon works/g_couples/neon_build/`: `01a_blender_decimate.py`, `01b_sample_and_inspect.py`, `02_color_g_couples.py` (41 KB, one script from mesh to 3MF).
- Earlier jobs: `neon works/couple-army-doctor-v4/02_neon_v4_build.py`, `neon works/couple-army-doctor/*.py`.
- Its notes and renders: `C:\Users\tejas\.gemini\antigravity\brain\18096d80-…\` (`g_couples_preview.md`, `couple_army_doctor_preview.md` and PNGs).

**Where it lives:**
- The scripts and outputs are **local only**. They are untracked in Codex-figurine and not on GitHub.
- Its committed text (`neon works/AUDIT.md`, `ROADMAP.md`, `experiment-01/RESULTS.md`) is on the local branch `neon/experiment-01-gate` only, which is not pushed.

## What it does differently

| Step | Gemini (neon) | Ours (claude works) |
|---|---|---|
| Mesh | Blender headless: weld keeping loop UVs, then collapse-decimate to about 1.4 M triangles (ratio 0.28). | pymeshlab quadric to 1.0 M, pymeshfix repair. |
| Texture | Exact UV per decimated face, sampled straight from the 4K texture, with no re-projection. | Nearest source triangle per face, 4 samples, median. |
| Labels | **Hand-written rules per part**: colour thresholds (e.g. green = g > r+2 and g > b+2) plus mm boxes per garment. Then many explicit **"force" and "protect" rules**, listed below. | Graph cut (alpha expansion) on Lab distance to prototypes, with region limits. Then fixes after the fact. |
| Small parts | **Locked geometrically, not from colour.** | Mostly from texture colour, then cleaned. |
| Faces | Analytic shapes on a locally 1-to-4 subdivided patch (about 0.07 mm), drawn from mm landmarks: almond eye with a sine-shaped lid, spline lash line, spline-band brows (`smooth_curve_mask`). | Same idea: 2-D design at 80 px/mm + `decal_refine`. |
| Hems and pauses | **Straight horizontal cuts placed before contour_split** (e.g. her leggings start exactly at z = 7.20). This gives razor-straight hems and **pause gaps of at least 1.0 mm by construction**. | Pauses placed where the labels happen to end; gap at least 0.25 mm. |
| Specks | Component denoise below 30–45 faces, with a **protected mask** for buttons, stars, earrings and stethoscope. | Island merge by area (0.3–0.8 mm²), with exceptions per job. |
| Toolheads | Keeps **white loaded 0–150 mm and never swapped**, for supports, prime tower and infill. | Whatever schedule fits the labels. |
| Checks | 9× macro "leak audit" sheet (collar, nameplate, stethoscope, bracelet, ears, nape, hand, hem). A 3-panel face compare: reference, finished, as printed on the U1. | 4-side sheet, face close-up, verify_3mf. |

### Its force and protect rules (g_couples)
- His shoes and tie: hard boxes forced black.
- His hairline: a smooth curve z_cut(y) that arches over the ears, dips at the nape and tapers the sideburns. No black dots in the ears.
- Her hair: all dark and brown → black, but never onto his ear. Her arms and face are protected first.
- His ears re-forced to skin after the hair pass.
- His collar: white, picked by a measured colour gap (collar G > 142, B > 115; neck G ≤ 140).
- Known Tripo bleed fixed: yellow bounce under her chin, grey on his thumb, a crease speck on his wrist.

### How it locks small parts
- **Stethoscope tubes:** a quadratic surface y(x, z) is fitted to the white coat around the tubes. A face is silver only if it **sticks out at least 0.68 mm in front of the coat** AND lies inside a hand-placed spline band. So no grey can leak onto the coat.
- **Chest piece:** a sculpted disc, picked by centre, radius and normal.
- **Earrings (jhumkas):** boxes.
- **Buttons, stars, nameplate:** boxes plus a colour test. The nameplate is on its own subdivided patch, with a white border all round.

## Why its result looks cleaner
1. **Geometry beats texture for small parts.** "Protrudes from the coat" or "inside this disc" cannot leak. Texture-based labels follow Tripo's shading.
2. **Each garment is decided once, by an explicit rule.** Fewer later patches means fewer seams between fixes.
3. **Straight cuts before contour_split** give clean hems, and pause gaps it can guarantee.
4. **A higher face count with exact UVs** keeps thin parts (tubes, buttons) sharper.

## What to take into our pipeline
- Lock thin raised parts by **height above a fitted surface** (stethoscope, straps, nameplates, buckles), instead of by texture colour or flood fills. This would have saved most of the hiker's strap and scarf rounds.
- Put **straight hem cuts before contour_split**, and aim for pause gaps of at least 1.0 mm.
- A **protected mask in the speck clean-up**, so small parts never get merged away.
- The **macro leak-audit sheet**, plus a **reference | finished | as-printed** face panel on every delivery.
- Consider a Blender decimate that keeps UVs, plus exact UV sampling.

**Cost:** its method is hand-tuned per model. 02_color_g_couples.py is full of mm coordinates for this exact mesh, so every new model needs its boxes re-measured. Our graph cut is more automatic but leakier. Best mix: automatic labels first, then Gemini-style geometric locks for the small parts.
