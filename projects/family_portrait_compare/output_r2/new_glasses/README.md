# Family #00025: new glasses for dad and mom (2026-12-02, round 2)

The printed v11-neon pair broke while the supports were removed (26 h print). The owner cut both pairs off and asked
for new strong frames, printed separately and glued on:
1. cover the black marks the old frames left on the nose;
2. "fit perfectly to eyes", and sit on the nose the way the earlier print (r3) did;
3. arms that run back to the ear, so they lie in the hair and the glue is hidden on black.

## Files
| file | what |
|---|---|
| `Family-00025-new-glasses-both.3mf` | both pairs on one plate (print this) |
| `Family-00025-new-glasses-dad.3mf`, `-mom.3mf` | one pair each |
| `*.stl` | the same meshes |
| `new_glasses_preview.png/.jpg` | the pairs on the faces, and the plate |
| `export_report.json` | checks per pair |
| `_slice012/` | OrcaSlicer 2.4.2 CLI slice (0.12 Fine @Snapmaker U1) and its G-code |

Built by `projects/family_portrait_compare/new_frames/`, from `output_r2/versions/v11-neon-printed/Family-00025-U1-150mm-v11-neon.3mf`:
`measure.py`, `mask.py`, `masks2.py` (outlines), `marks.py` (joint marks), `sideprof.py` (hair and ears along each
arm), `build.py`, `export.py`, `show.py`, `preview.py`. The round-1 build is kept as `build_v1_padarms.py`.

## Design and deviation from the approved art
- **Eyes:** the lens openings are the printed pair's own outline, traced along that pair's forward axis. They are not
  shrunk except next to the nose.
- **Nose:** the bridge sits on the nose and the inner rims run down its sides, as on the earlier r3 print (compared
  side by side). Over the old joint marks the rim is carried 0.4 mm past each mark, and the outline is smoothed so
  there are no lumps. Marks visible from 9 angles: at most 0.36 mm², at a grazing angle under dad's nose.
- **Strength:**
  - rims: dad 1.40 mm wide x 2.52 mm deep, mom 1.51 x 2.59 (was 1.1 x 1.6, thin edges 0.5);
  - arms: at least 1.68 mm thick, cross-section 4.1 mm² (dad) and 5.1 mm² (mom).
  - Printed flat, the rims have continuous perimeters and no support marks.
- **Arms to the ears:** straight from the hinge, over the hair:
  - dad left: to the front of the ear, 28.0 mm behind the front;
  - dad right: to the front of the ear, 27.2 mm;
  - mom right: to the front of the ear, 23.1 mm;
  - mom left: above the ear top, 27.8 mm (that ear sits 4.8 mm lower).
  - From the hairline on, each arm's inner face is cut to the hair's own shape with a 0.12 mm glue gap. Glue seat:
    49 mm² on hair for dad's two arms and 56 mm² for mom's, 0 on skin.
  - Each arm's outer line follows the outer envelope of the hair, so it rests on the hair the whole way and does not
    dig in.
- **Flat front:** 0.6 to 0.7 mm in front of the old front (needed so the cover over the marks is at least 0.45 mm
  thick). From the side the frames look a bit deeper and bolder than the art.
- **Fit:** nothing overlaps the head. The pairs slide straight back onto the face except for 0.2 mm² (dad) and
  1.5 mm² (mom) at the arm ends, so ease the arms open a little.

## Checks run
- `verify_3mf.py`: all three files pass. Each is watertight, 1 body, 0 open and 0 non-manifold edges.
- Single colour #0E0E10 (black), 100 %.
- Size as printed (W x D x H): dad 41.1 x 15.1 x 28.7 mm, mom 44.6 x 14.3 x 28.9 mm.
- Slice: OrcaSlicer 2.4.2 CLI, 0.12 Fine @Snapmaker U1, supports off. G-code produced, 240 layers, 21 min, 1.3 g for
  both pairs. No support extrusion.
- Not run: `print_gate.py`, which is for painted multi-colour figurines. Not opened in the Snapmaker Orca GUI. Not
  printed.

## Print
- Black PLA, one head, `Family-00025-new-glasses-both.3mf`, laid out as in the file: front face down, arms up.
- Supports off. Brim on (auto). Layer 0.12 mm.
- Wall loops 4 and infill 100 %, so every part is solid.
- Keep the default minimum layer time (about 8 to 10 s) so the 29 mm arms cool and stay straight.
- Let the plate cool before taking the pairs off. Lift each from the frame, not by an arm.

## Glue on
1. Shave the old black stubs flush with a sharp hobby knife: nose sides, bridge, and the arm stubs in the hair.
2. Dry-fit. Slide each pair straight back: the nose pads sit on the marks, the arms lie on the hair and end at the ears.
3. Gel super glue (CA): a thin line on the inner face of each arm (on the hair) and a thin film on the nose pads,
   applied with a toothpick.
4. Activator: spray or brush it lightly on the hair and nose spots only, wait 10 to 20 s, then press the pair on and
   hold for 10 to 30 s.
5. Keep activator and glue off the visible black frame: CA fumes leave a white haze ("bloom") on black.
