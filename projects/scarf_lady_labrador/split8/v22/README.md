# v22: leftover paint found by the fixed reviewer after the files were approved (2026-12-22)
Paint only, clay identical. `lady_x1.npz` (from `../lady_w.npz`: ear, under the lobe, hairline chip, finger at the biscuit, cream patch at the back low down; 13 mm2) and
`dog_x1.npz` (from `../dog_p.npz`: harness edges both sides, belly strap, lower lip, black tongue on the leg; about 19 mm2). Krishna the same way:
`projects/krishna_flute_seated/qa_56/krishna_x1.npz` (from `leak/final.npz` = exactly what is in READY-v6: back shoulder + yellow cloth edge, 9 mm2).
How: `auto_review.py --top 24..40` -> look from normal angles -> `../zoom.py` -> `scripts/fold_pick.py`. Picture: `leftovers_before_after.jpg`.
The print files on the website are STILL the old ones. After the owner's yes: `../p_ready.sh` with these meshes (lady, dog); Krishna = `scripts/patch3mf.py` into READY-v6, then check_ready + readback.
