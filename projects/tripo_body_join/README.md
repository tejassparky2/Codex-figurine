# Tripo bust joined to the original 150 mm bodies

Replaces the heads on `projects/traditional_couple_150mm/.../traditional_couple_150mm_refined.3mf`
with the Tripo bust `projects/face_model_comparison/input/tripo_faces.glb`
(md5 `186f99ca4def9b9f898b6b0c09ee0d3d`, identical to the GLB supplied on
15 Nov 2026). Supersedes `projects/meshy_body_join/`, which used Meshy geometry
with colour transferred from this same Tripo bust.

## Deliverable

`output/couple_tripo_heads_joined_150mm.3mf` — also `.obj`/`.mtl`.

| | |
|---|---|
| Size | 71.51 x 49.28 x 150.00 mm |
| Mesh | 643,292 vertices, 1,286,652 faces |
| Topology | 0 open edges, 7 non-manifold, 1 body |
| `verify_3mf.py` | passed |
| `render_3mf.py` | `output/couple_tripo_heads_joined_150mm_views.png` |

Palette, unchanged from the body model so the lower half keeps its paint verbatim:

| slot | hex | area |
|---|---|---|
| red | `#C82020` | 22.41% |
| blue | `#123C9C` | 17.36% |
| gold | `#D8A13B` | 22.87% |
| white | `#FFFFFF` | 29.90% |
| skin | `#E9AC70` | 5.18% |
| dark | `#211913` | 2.28% |

## Why it is built this way

**Weld the GLB before any CSG.** Tripo stores 429,390 vertices for 818,262
faces because it splits them at UV seams. Loaded by index that is a shattered
surface — 39,958 boundary edges — and every bisect and fill downstream inherits
the damage. Welding by position gives 409,100 vertices, 0 open edges, 0
non-manifold, 1 body. The free pre-check in `check_heads.py` welds first, which
is why it read watertight while the first join did not.

**No single plane can cut both necks.** The groom necks at z ~124, the bride at
z ~109.5. A plane tilted enough to catch both runs diagonally through her face
(`band2.png`). `cutfield.py` makes the cut height a smooth function of x
instead; `band3.png` confirms it touches only chest and shoulders.

**No cut height buries the rim either.** Bust and body are independent sculpts
of the same torso and weave in and out of each other by +-2 mm. Measured over
p = 98..108 the bust's rim is exposed 28-83% at every height — that is the shelf
on the bride's shoulder. `conform2.py` bends the bust's chest onto the body with
an offset ramping from 0.9 mm *inside* at the bust's cut, through zero, to
0.9 mm *outside* at the body's cut, so the surfaces cross exactly once: below it
the body is the outer skin, above it the bust is, and each cap is buried.
Verified in `check2.py` — the bust's base is 100% buried, and below the crossing
only 1.05% of it stands more than 0.3 mm proud (p99 +0.31 mm).

Two approaches that failed and should not be retried as-is: unioning without
cutting at all gave 766 bodies and 68,575 open edges (near-coincident surfaces
wreck an exact boolean), and carving the old head by containment gave 1,311
bodies. The field carve in `join4.py` gives 551 open edges / 10 bodies, which
pymeshfix repairs to 0 / 3 / 1.

**The separator that matters is a\*, and gathering tones are measured.**
The model's skin sits at a* ~25 and its creams at a* 3-7. Any gathering tone
placed between them takes both: the bride's lit cheek and the groom's shadowed
kurta share one entry and her face prints cream. `head_tones.py` clusters the
head region -- the only region that uses these tones, since body faces are
pinned to their original slots -- and `color_tripo.py` uses those centres.

**Known, and not a colour fault:** a rough striated patch on the bride's cheek.
It is high-frequency noise in the Tripo surface; `--shade 0` shows her face as
one clean skin region, so the stripe is shading over rough geometry. Laplacian
smoothing confined to rough skin was tried and reverted -- it turned the noise
into a hard-edged plateau, which reads worse than the noise. Fixing it needs
sculpting or a cleaner bust.

**Also known:** at 150 mm for two figures each head is ~20 mm, and six filaments
cannot resolve a closed eye at that size -- it reduces to a dot. The Meshy job
solved this by hand-painting eyelid, lash and lip vector shapes
(`projects/meshy_body_join/final_color_specs.json`); that is portable here but
has not been applied.

The Meshy job's thirteen tones
were tuned for a colour *transfer*; used directly on this texture they sent the
model's real shaded cream `#CDA164` (7.5% of the surface — the groom's kurta in
shadow and the bride's gajra) into skin, and its real navy `#2A2937` into dark
at dE 15. `color_tripo.py` adds the area-weighted k-means centres of this bust
and drops two inherited tones, `#E8B275` and `#E5C17C`, that the model does not
contain and that sat within dE 8 of the shaded cream.

## Commands

```powershell
& .\.venv\Scripts\python.exe projects\tripo_body_join\fit_tripo.py
& .\.venv\Scripts\python.exe projects\tripo_body_join\weld_aligned.py
& .\.venv\Scripts\python.exe projects\tripo_body_join\conform2.py
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --background --factory-startup --python projects\tripo_body_join\join4.py
& .\.venv\Scripts\python.exe projects\tripo_body_join\repair_tripo.py      # guard fires; see below
& .\.venv\Scripts\python.exe projects\tripo_body_join\promote_repair.py
& .\.venv\Scripts\python.exe projects\tripo_body_join\color_tripo.py
python scripts\render_3mf.py projects\tripo_body_join\output\couple_tripo_heads_joined_150mm.3mf -o projects\tripo_body_join\output\couple_tripo_heads_joined_150mm_views.png
& .\.venv\Scripts\python.exe scripts\verify_3mf.py projects\tripo_body_join\output\couple_tripo_heads_joined_150mm.3mf
```

`repair_tripo.py` is the Meshy script with paths swapped, and its
head-preservation guard samples `z + 0.35x > 119`. That plane was drawn for a
seam at p = 108-110; this seam follows each neck and for the bride reaches
z = 115, so the guard scoops up the seam and fires on repairs it was never meant
to police. `promote_repair.py` re-checks the real head region (r > 3 on the cut
field) at the *same* thresholds — deviation there is 1.3e-6 mm over 171,588
sampled vertices — and promotes the candidate.

## Deviations and what has not been checked

- The bust reaches z = 146.75 before rescaling; the original model reached 150.
  The join is scaled to 150 mm at the colour step, so the figures are ~2% taller
  than the Meshy version at the same nominal height.
- Seven non-manifold edges are inherited from the body model (it carries one
  open edge and seven non-manifold of its own) and are not introduced here.
- **Not opened in a slicer.** No Snapmaker Orca import, no slicing, no print.
- No per-toolhead colour-count analysis for the U1's four heads; six filaments
  still need the layer-use check of EXP-072.
