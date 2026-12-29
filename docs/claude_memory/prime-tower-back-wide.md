---
name: prime-tower-back-wide
description: U1 prime tower in the BACK LEFT corner (x 28 y 188, brim 10), circled by the owner 2026-12-30; never front, never middle of the back edge; its outside wall by the skin spool
metadata:
  type: feedback
---
**Owner 2026-12-30 (photo of the wobble heads print, back left corner circled): "Please don't put tower there too lose put in there i marked why you keep forgetting".** Newest words win.

Owner 2026-12-20: "And keep tower always there behind figurine not on front side". Owner 2026-12-27, after the saint failed twice with the tower on the left: "I said to keep tower behind".

**Why:** at the front it sits in the way and fell (kick girl). On the left (x 15 y 150, all files 21-26 Dec) the saint's tower came off the plate and slid ~25 mm into the figure's side (photo, 2026-12-27, layer 293), after the Dark Brown part of its thin wall had broken.

**How to apply:** `scripts/set_tower_back.py` / `print_chain.sh` defaults now: x 28 y 188 brim 10 (tower X 18-74, Y 178-232); the rules checker FAILS any other place, `--wall N` / `TW=N` = the spool used on nearly every layer (skin) prints the whole outside wall. Check `scripts/qa/plate_map.py` (overlap 0) and `scripts/qa/tower_wall.py`. Deep figure: move the FIGURE forward, never the tower.

**Known risk:** the beach couple's tower at Y up to 248.8 (docks at Y 250) came with 2 failed head parks (2026-12-21; a head swap was changed at the same time, so not proven). Keep the tower's back edge at Y <= ~232. If he goes left again it is his call. Related: [[plate-keepout-corner]], [[ready-files-fast]].
