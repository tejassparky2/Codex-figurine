# Inputs for r1c (coordinator, 2026-12-08 ~03:30)
The r1b worker was STOPPED by the owner before it reported. Its last state, all under `color_r1/`:
- Latest parts (turned = the owner's turn baked in, the gate frame): `fixed/groom.npz`, `fixed/bride.npz` (03:13, after
  r1b's autocheck --fix, `s8_autofix.py`). The earlier stages are in `turned/`, `welded/`, `creased/` and `parts/`.
  `work/soled.npz` holds the protect masks. Palette order: skin black white gold green red.
- r1b's last autocheck logs (`check_r1b/*.log`):
  - groom: about 12 leaks; mostly gold|green dhoti border strands at z 33-36 and at the back hem (z 15-19);
  - bride: about 5 leaks; a white->black strand and a white->skin island at her eye [11.8, -10.1, 176.9], plus
    gold|green bangle strands (z 113-117).
- r1b exported `models/parts_r1/*.3mf` at 03:00 (before the last fix passes).
- Already done in r1b, do not redo (render it first to see): her back pallu, nath v2 (slim crescent), his eyes, his
  brows, his glasses deepened + fused (`glasses/`; it passed the fragile gate), designed stole back
  (declared in ../declared.json).
- No r1b report exists. Look at `face/`, `back/`, `glasses/`, `check_r1b/` and the scripts `s*.py` to see what was done.
- Plans: groom turn -75, tilt -45, 1 stop (window ~126.3-131.4); bride turn -30, tilt -25, 2 stops (~148.6, ~165.4).
