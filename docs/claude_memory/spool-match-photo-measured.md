---
name: spool-match-photo-measured
description: Pick each spool by measured ΔE to the customer PHOTO and show the table before approval, never by colour name (Grass Green cost a 2 h groom print)
metadata:
  type: feedback
---
Choose every garment spool by MEASURING the customer photo: the median Lab of the garment pixels, and ΔE2000 to every shelf spool of that hue. Show the table and the art repainted in shelf colours to the owner before approval (RULES 4.2b).

**Why:** couple_green_saree, 2026-12-14. JOB.yaml took "green" → Grass Green #00B51B by name. The photo's saree and dhoti are bottle green #03311C: Grass Green is ΔE 46 away, while the owner's dark green spool is ΔE ~12. The owner noticed after the groom had printed 2 h: "why did you suggested grass green at first waste of 2 hour print".

**How to apply:** at JOB.yaml / palette time, on every job, measure and show before anything is printed. If no shelf spool is within ΔE ~15, say so and offer to buy one. Related: [[filament-stock]], [[previews-in-slicer-colours]].

Repeat mistake 2026-12-15: I gave the bride load list as "T3 Grass Green" by reading the 3MF hex. Owner: "again grass green". The 3MF hex is only the slicer display colour; a load/swap list must name the spool actually chosen for the job (here the owner's dark green, the same as the groom). Check the job's spool decision before every load list.
