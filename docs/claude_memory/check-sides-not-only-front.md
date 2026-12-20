---
name: check-sides-not-only-front
description: "Before sending any colour round, close-ups of every head and hand at yaw 0/±35/±60/±90 — front-only checks missed side faults"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-04T15:32:09.100Z
---

Before sending a colour round, render close-ups of every head and every hand at yaw 0, ±35, ±60, ±90 (not only the front hero) and compare with the art.

**Why:** couple r5m (2026-12-04) passed the gate and a front-only side-by-side, but the owner circled the groom's right-cheek skin gap under the sideburn, a sawtooth beard edge by his left ear, hair skin gaps and a gold forearm on the bride, a purple thumb. Owner: "Why you did good on family and bust model why struggling for this?" Turned heads + front-camera designs smear on the sides.

**How to apply:** fix sides in a head-cylinder map (couple color/r5/cylmap.py, fix_ops cyl_mirror/cyl_smooth) and cut sawtooth edges with side_decal.py from the view that shows them; turn every side circle into a side-view fixture (make_fixtures yaw specs). RULES 4.8c. Related: [[measure-colour-rounds]], [[auto-check-before-sending]], [[verify-before-declaring-done]].

Owner 2026-12-20 (scarf lady): "Check in every angles positions all zoomed in before sending me" -> before ANY face picture goes out: tight zooms (~6 mm boxes) of each eye and the mouth at yaw 0/±20/±35/±60/±90 plus elevation ±25, paint + clay; list and fix every fringe, slit, speck, bare edge or step first.
