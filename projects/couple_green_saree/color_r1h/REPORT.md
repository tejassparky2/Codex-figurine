# couple_green_saree r1h: brows traced on the sculpt (Opus xhigh, ~13 min run, time-boxed)

Verdict: the plateau trace works, but it moves both faces AWAY from the art. Not for the customer without the owner.
- Sculpted brow pads are 2-2.5x wider than the art brows (bride) and 1.6-1.9x wider than the visible art brow (groom).
- Bride: whole pad = heavy flat brows, loses the thin arch. r1g (thin designed band 0.42-0.45 mm, 86 % on the pad) is closer.
- Groom: whole pad = heavier band on the frame top (opposite of the complaint). The sculpt has NO skin gap: brow sits on
  the frame (median gap 0.44/0.47 mm, 0.00 mm at its narrowest; pad overlaps the frame outline 0.45/0.33 mm²).
- Options for the groom: (a) keep r1e; (b) whole pad; (c) designed thin band ~0.7 mm on the upper pad, with or without a
  skin gap above the frame.

## Measurements (brow_measure.json; mm; eye width groom 3.415, bride 3.65)
| brow | pad length / max w / mean w / area | height peak / mean | peak pos | old paint area / len / mean w / max w | art |
|---|---|---|---|---|---|
| groom R | 6.08 / 1.53 / 1.18 / 7.18 | 1.32 / 0.84* | 0.55 | 5.00 / 4.92 / 1.02 / 1.27 | visible 4.7-6.0 long, 0.65-0.86 wide, rest behind the frame |
| groom L | 6.16 / 1.76 / 1.23 / 7.60 | 1.41 / 0.79* | 0.47 | 4.08 / 4.45 / 0.92 / 1.10 | same |
| bride R | 5.07 / 1.23 / 0.87 / 4.41 | 0.40 / 0.25 | 0.23 | 2.14 / 4.57 / 0.47 / 0.71 (r1g) | 5.0-5.5 long, 0.36-0.48 wide, arched |
| bride L | 4.08 / 1.62 / 1.05 / 4.28 | 0.33 / 0.18 | 0.60 | 2.01 / 4.20 / 0.48 / 0.68 (r1g) | same |
(* groom heights approximate: reference surface fitted across the hidden-glasses hole.)

## Run
h_common.py (inputs color_r1e/work/final/groom.npz, color_r1g/work/final/bride.npz; frame/eye masks carried), h1_brows.py
(s_brows2 as-is; seed = each brow's own old paint, because the 4-4.5 mm seed ball caught hair: 31.5 mm² groom lock /
39.4 mm² bride temple hair in the discarded first run), h2_renders.py, h3_undeclared.py, studio hero (Apricot only).
Changes: black +6.44 mm² groom, +6.30 bride; outside the brow boxes 0.0003 / 0.000 mm²; 0 open / 0 non-manifold.
Checks: autocheck 0 undeclared both; hair_edge OK both. Trace flaws: bride L tail hook, groom L lumpy top, groom R inner
end runs toward the nose bridge (crease ring did not close on any pad: fallback plateau trace).
Not run (renders-only): export, gate, verify, fragile, csmooth, polish, view_sawtooth, READY.
Renders: renders/r1h_groom_brows.png, r1h_bride_brows.png, r1h_hero_studio_apricot.png, r1h_hero_heads_before_after.png.
PROVEN rows: C1 done; C3 whole pad fails the art-shape rule; C5 partly; C9 done; C10 cuts done; B1 not done (T5); B2
done (no 180/above/below); B4 not done; T2 done; T5 done.
