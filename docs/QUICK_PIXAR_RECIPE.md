# Quick Pixar colour recipe (4 models on 2026-12-17)

> **Since 2026-12-22 the default is `docs/FAST_COLOUR_METHOD.md`** (no per-job scripts, both styles). This file stays for its face lessons and the list of hiding places; its kits: `quick_start.py JOB --from couple|solo|group`.

Owner, 2026-12-17: "today's colors were quick and good please save this for future models". This is HOW the Pixar jobs run from now on; `SIMPLE_DEFAULT.md` caps the effort.

| Job | Model file -> first colour pictures | After that |
|---|---|---|
| Three men (family of 3), 150 mm | 35 min | r1 approved; bare edges + thin glasses found at the print file, fixed in v2 |
| Family of 4, 150 mm | 37 min of colour work | r2 (hair edges, leaks) 71 min more, approved; later check found more: 4 files still to fix |
| Kick girl (solo), 180 mm | 37 min, incl. removing a 6th finger + adding a nose stud | one leak round on ears / temples / teeth |
| Beach couple, 130 mm | 22 min | shorts colour changed by the owner, lash tips cleaned: 8 min |

Times are from file dates (part map and pictures included; art and Tripo time not). It got faster because each job COPIED the last one's tools.

## Start
```sh
python scripts/quick_start.py NEW_JOB --from couple      # or solo / group: copies the proven tools, lists the numbers to change
```
`couple` (beach_couple_wave) is the newest and cleanest: one face script for every head. Use it for solo too unless the head is strongly tilted (then `solo`).

## Steps
0. **Order.** `python scripts/pull_orders.py`: size, base text, dates and the approved render come from the website, never from the owner (his rule 2026-12-22).
1. **Before colour.** Clean art (solid hair and beard, plain cloth). Tripo H3.5 at 2 M. Weld + open edges. Look at every hand from 8 sides (`hv.py`): the 6th finger was at the back.
2. **Palette.** Spools by measured colour against the art (dE), few colours: 4 colours = 0 pauses. Show the owner the spool names.
3. **Body, one pass (6-8 min, GPU, free).** From `color_r1`:
   `python ../../../scripts/auto/partmap.py ../models/X.glb work/pm.npz --job ../JOB.yaml --prompts prompts.json --work work/pm --height 130`
   Same names in `prompts.json`, JOB.yaml and `common.py`. Several people: colour zones per person in `b1_body.py`. Islands under 1.2 mm2 are merged there.
4. **Edges.** `clay_snap.py` (colour edge onto the sculpted line), later `edge_all.py` (smooth, crease pins off, faces protected).
5. **Face, in each head's own frame** (`heads.py`: origin between the eyes; tilted heads come out straight):
   - eye opening, lash tips and teeth: read as points off the CLAY on a 1 mm grid (`fgrid.py`), typed into `f_face.py`;
   - big black iris, one white dot on the art's side in both eyes, thick upper lash (RULES 4.9);
   - brows, beard and hairline: from the crisp texture, smoothed 0.1 mm;
   - all cut into the mesh (conforming cut), so edges are not jagged.
6. **Clean up** (`c_fix.py`, `d_lash.py`): small gaps at brow tails, white under the lip, temples, hem, specks under 0.6 mm2. 0 bad edges at the end.
7. **`scripts/qa/bare_edge.py` on every head after EVERY round** (not only the first), then the **leak sheet BEFORE the first pictures go out** (`leak.sh` -> `scripts/qa/leak_sheet.py`, clay beside paint): every head at 0 / +-35 / +-60 from above and below, hands, hems. Look at every picture. Every job today had spots the front picture hid.
8. **Pictures** (`hero.sh r1`, about 5 min): front, 4 sides, faces, on white. `HERO_BOUNCE=0`, or white cloth looks coloured.
9. Owner's OK -> soles, fragile check, print file -> leak sheet AGAIN on the mesh inside the print file -> only then send it and add it to `docs/print_files.json`.

## Where the spots hide (check these first)
Brow tails from the side and above, hair fold beside the ear, temples, hair tips on the forehead, tooth tops under the lip, lip underside, eye corners, lash tips, inner side of a glasses arm, shirt hem underside, specks in a ponytail.

## Do not repeat
- `face_features.py` alone on these faces (dot on the wrong side, ragged iris; `--parts wall` painted the forehead).
- Automatic brow outline (texture + top-hat): spills under the brow.
- Closing lash gaps with 0.45 mm: round black blob. Use `d_lash.py` (clay standing proud of the cheek).
- "White facing down = lip" at nz < -0.3 eats the teeth; -0.75 is right.
- Far eye of a turned head by sphere fit: wrong radius. Trace the opening.
- Calling it clean from the front picture.

## Limits
Pixar style only. The semi-realistic bust took many rounds; this recipe is not proven there. None of these four is printed yet.
