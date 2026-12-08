# couple_green_saree round r1e: worker report + coordinator review (2026-12-08)

Worker: Opus high (one network drop, resumed). Saved by the coordinator.

## Result
- `models/parts_r1e/couple_green_saree-r1e-{groom,bride}-U1.3mf`: 0 undeclared autocheck leaks both (groom 10 declared,
  bride 6); print_gate --slice PASS both; verify_3mf PASS (watertight, 1 body); fragile groom PASS (12/12 100 % joined,
  free span 0). Gate line FAIL only for missing circles/objects fixtures (as r1b-r1d).
- Groom 58.83 x 70.75 x 199.00 mm, 1,433,024 faces; 1 pause 128.22 mm at -45 (T2 green -> black).
- Bride 56.67 x 44.43 x 189.63 mm, 1,221,154 faces; 3 M600 147.72 + 155.05 (one window 148.06-149.15) + 165.28 = 2 stops at -25.
- New declaration: `groom.eye_white_outer_left_behind_rim_r1e` (1.364 mm² designed eye white, 0.563 mm² island where the rim hides it at a+90).

## Per fault
1. Groom eyes: DONE. One almond for both (3.415 x 1.085 mm), iris r 0.629 (0.58 x opening height) centred, white 0.88-1.08 mm both sides, lash 0.42 mm band, square ends. Left: thin slivers at +-60/+-90 (serrated lid sculpt).
2. Frame teeth: DONE. 0.333 mm² teeth -> skin; 2D field smoothing at yaw 0/+-45 (`e3b_frame2d.py`). Frame wiggle 0.279 -> 0.196. csmooth on the frame REJECTED (black spikes on the nose).
3. Side fill: improved (149 specks, old blobs gone). The fill geometry outline itself still reads ragged edge-on.
4. Stole: improved (37 smoothing spots); a small notch left on the green fragment, back shoulder.
5. Blouse: hem smoothed (23 spots), sleeves (6 spots, only where the line runs round the arm).
6. Bangles: left-wrist fringes gone or reduced; end plane cut REJECTED (ate a gold bangle on the right wrist).
7. Nath: DONE, gold = the added nath body exactly (5.257 mm²).
8. Bride eyes: measured PASS; lash hump trimmed (0.066 mm²).
- Object wiggle groom 0.209 -> 0.195, bride 0.212 -> 0.216.

## Coordinator review
- Groom front and +-35: eyes centred and clean, rims smooth. Accepted.
- Still visible: groom side fill at +-60 (real fuse geometry painted black: the price of the strength fix), bride blouse
  hem from the back still slightly scalloped (follows the drape). Shown to the owner as is.
