# Close-up reference eye version

This separate revision uses `input/eye_closeup_reference.jpg` as the primary eyelid/eyebrow guide. It retains the 150 mm size and six-color palette of the previous final-refined version. It is a closer interpretation, **not an exact facial reconstruction**.

Changes: curved closed lash bands and six tapered lashes on each visible groom eye; seven on the bride's visible eye; longer, fuller, tapered arched brows. The bride's far eye is largely occluded and preserved. No open eyes, eye whites or irises were introduced.

A local eyelid surface-fill candidate initially moved vertices by up to 0.227 mm, but orientation checks found folded fine triangles. That deformation was smoothed and reduced to 6.25% strength. **The final maximum displacement is 0.0141 mm**, so the principal visible improvement comes from the new lid/lash/brow color contours. The final serialized geometry has zero newly inverted triangles relative to the source subdivision; minimum normal dot is approximately 0.882. `eye_sculpt_audit.json` distinguishes candidate movement figures from this guarded final result.

`match_reference_eyes.py` creates the standard master; `precise_3mf.py` retains 12-significant-digit coordinates so the legacy writer's six-digit rounding does not disturb very fine local triangles. The painted project uses the same precise coordinates and per-face colors. The `.blend` is an editable inspection scene, with closeups and full views rendered from the exported mesh.

Dimensions: 69.96 × 48.21 × 150 mm. Six file entries: red #C82020, blue #123C9C, gold #D8A13B, white #FFFFFF, skin #E9AC70, dark #211913. These are preview approximations; actual spool colors determine the print's appearance.

Inherit the printing cautions in `../final_refined/README.md`: one open edge and seven non-manifold edges remain; four U1 tools need a verified swap strategy for six colors. This revision has not been reopened in Snapmaker Orca. Select the actual U1 printer/process presets and arrange on the plate before slicing any minimal painted project. No G-code, printer command, paid API call, or model regeneration was performed.

The user's proposed Meshy model has not been received as a 3D file yet. Its screenshot looks promising, but cannot establish whether the face detail is geometry or texture. Preserve this Tripo revision for comparison once the Meshy GLB arrives.

Validation: standard master independently loads via trimesh with `process=False`; both files pass the repository verifier. Trimesh's independent painted-project check is inconclusive because it does not follow `p:path` component references. The painted geometry and slot labels are compared directly against the standard master. The actual painted output is rendered in `verified_views.png`. All 25 offline pipeline checks pass. The inherited topology warnings remain one open edge, seven non-manifold edges, and one body.
