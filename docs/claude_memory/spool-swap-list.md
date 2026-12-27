---
name: spool-swap-list
description: "Every print file sent = a table of what each U1 head has NOW vs what the file needs, and which heads to change"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-20T19:27:13.549Z
---

Owner 2026-12-21: "For colors always same me with what u1 currently has and what need to be changed".

**Why:** a plain "load these colours" list makes him work out the swaps himself at night.

**How to apply:** owner 2026-12-21 "Not like this just say what colors to swap and change": NO table; only the colour swaps, e.g. "Rust Copper out, Apricot in". HEAD NUMBERS DO NOT MATTER (owner, said many times, again 2026-12-21: he picks any head per colour when sending from the slicer): compare the SET of colours loaded vs needed, never per head, never offer a remap. The "loaded now" comes from the last print's notes (head list + any pause swap, e.g. kick girl T4 Yellow -> Black at layer 520); the U1 also lists the colours he set on its screen: Moonraker object `print_task_config` (`filament_color_rgba`, `filament_exist`; found 2026-12-22, matched mom's spools), `filament_detect` stays empty for non-RFID spools. Related: [[pause-alarm-at-pause-time]], [[check-facts-before-stating]].

**2026-12-27, twice in one evening ("Why saying to remove balck when it's already there", then "Why giving another file really ... why you keep forgetting rules"):** he maps every colour to any place himself in the print window (his rule since 2026-12-17: "i will map colors to right toolhead when sending print in slicer").
**Why:** a table by places told him to take out Black that was already loaded; then I sent two more files (v7, v8) for places that do not matter.
**How to apply:** the message lists ONLY colours: take OUT ..., put IN ..., stays ...; swaps as "Royal Blue out, Red in". Never a place or head number. Never a new file because of places, never a second file once he has one. The words come from the `colours-not-places` row of `scripts/owner_rules.py check`.
