# Kurta boy bases for the A1 (2026-12-17 ~23:20)
Owner: "Give bases to print 200mm couple one and krutha boy".
- `base_text/KurtaBoy-Base-StillMyLittleMenace-A1.3mf`: 116 x 77 x 15 mm, 96 min, 45.8 g black + 0.7 white + 0.4 red. `base_plain/KurtaBoy-Base-PLAIN-A1.3mf`: 66 x 77 x 15 mm, 50 min, 25.1 g black.
- Text = website order 43 (15 cm solo); the website does not link that order to this job, so BOTH were sent and the owner picks. The order also has "36" and a shush emoji in front: left out.
- Made with `fig.py base JOB_base_text.yaml|JOB.yaml ... --figure ready_r2/kurta_soled.npz`, then `scripts/a1_base_project.py`. Bambu slice Success, warning empty; verify_3mf PASS.
- `check_feet.py`: soles of the printed file = pocket source (IoU 1.000), centre of mass 7 mm inside the soles. No real dry fit yet.

## 2026-12-17 ~23:50: final = `base_36/KurtaBoy-Base-36-StillMyLittleMenace-A1.3mf`
Owner sent the order card ("This is kurta boy base"), then "Lol the emoji looks weird and so middle finger lol" and "Well remove that emoji". Text: 36 Still My Little Menace + red heart, no emoji.
127 x 77 x 15 mm, 103 min, 49.7 g black + 0.8 white + 0.4 red. Bambu Success, warning empty; verify_3mf PASS; soles IoU 1.0. Picture: `base_text/pic.py`. The two earlier bases are not to be printed.
Failed: two emoji versions (own drawing, then an icon): at 7 mm the finger over the lips reads as a middle finger. Do not put hand emojis on plaques.
