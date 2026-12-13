# Next-round prompt for the Codex team (`Documents/codex 3d model color`), 2026-12-14

Owner, 2026-12-14: "yes take whats uselful and next prompt for it and give it exaplme for semi reasltic eyes in its
folder".

This prompt is written from:
- the team's round of 2026-12-14 00:40 (CHANGES.md, acceptance.json and REPORT.md per job, with all three jobs on HOLD);
- my review of their renders;
- the owner's circles on our couple the same night (collar gold, hairline, brows, eyes).

What we took from them:
- the idea of their relief audit (edges re-derived from the raw clay depth, a magenta overlay, HOLD while findings
  remain), ported landmark-free as `scripts/clay_check.py`.

What we gave them:
- `examples/semi_realistic_eyes/` in their folder: owner-approved semi-real eyes (a printed bust, the couple groom r1e),
  with a README of the rules.

This is a blind test: the prompt gives requirements, findings and approved looks, never our code. Paste the block below.

```text
You are continuing the "codex 3d model color" workspace (Documents\codex 3d model color). Read README.md, CHANGES.md and the newest REPORT.md + acceptance.json of each job first (anime_elf\clay-grips, family_of_6\clay-clean, semi_realistic_couple\clay-four). Keep what works and improve the code; do not restart. Same rules as before: only this workspace's code and open-source libraries, no other team's folders, no paid services, no uploads. Check free RAM/GPU before each heavy step, one heavy job at a time. Work until every item is done and verified or truly blocked; do not stop to ask me. Never say "done" without evidence.

What was good last round, keep it: the depth-curvature clay audit with magenta overlays, the acceptance script that HOLDS a build (exit 2) while findings remain, the hash check of 3MF vs G-code, the neck reinforcement with a verified solid-infill band, the separate ribbon cut on the staff, height-specific colour locks, even iris pairs.

NEW REFERENCE: examples\semi_realistic_eyes\ (README.md + 5 images). These are semi-realistic eyes the owner approved and printed. Read the README before touching the couple's faces.

1. SEMI-REALISTIC EYES (the couple), per the examples:
- NO catchlight. Remove the white dots you added; make the "one dot per eye" acceptance rule apply only to pixar/anime faces.
- Big black iris clipped by the lids, radius about 0.8 x the visible opening height.
- White = exactly the sculpted opening, white on both sides of the iris, thin upper lash into both corners.
- One radius and the same gaze for both eyes; the eyes look where the head looks.
- Your couple close-ups show grey, flat eyes with dots: redo them to match example 05 (middle row) and the bust.

2. THE COUPLE KEEPS THE ART'S COLOURS. A yellow blouse and a yellow upper sari border are NOT acceptable: the owner's art is red there, and white near his collar must stay white.
- The owner allows this couple to be printed as TWO pieces: him and her, each on its own plate.
- The glue joint must be hidden: where his hand rests on her arm/shoulder, or at the back. Identical flat joint faces, nothing visible from the front.
- Plan each person at about 45 deg face-up tilt if it needs 0-2 stops, otherwise upright. Show the stops per plate.

3. WHOLE-BODY CLAY CHECK, not only brows and eyes. On our side tonight the owner circled faults your current audit does not look at. Extend the audit to the whole body, all sides (yaw 0/+-45/+-90/+-135/180, 35 deg above and below), and treat each kind as a finding:
- (a) colour on flat clay that belongs to a raised part: gold patches on the white collar/kurta next to the mala, black on skin round a brow;
- (b) raised clay left in the wrong colour: a skin strip on a brow or lid, white slivers inside beads;
- (c) colour edges that run beside a sculpted crease instead of on it: hairlines at the forehead and temples, around the glasses arms, collar and cuff seams, stole and sari borders;
- (d) the items your own acceptance left "uncertain": his mala beads, the stole border and green panel, her earrings, the jacket buttons, her necklace. Resolve each one by SHAPE (height above the fitted surface, bead/sphere fits) until it is certain.
Hide the glasses frame when you measure eyes and brows, then check the frame separately. That removes your false positives near glasses.

4. Per model, still open from your own report:
- Couple:
  - brow tips >= 0.45 mm (yours 0.179);
  - walls under 0.8 mm 13.74 mm2 -> 0 or joined;
  - the gap in his glasses frame seen at the +35 view (fix it and prove the frame is one strong piece, smallest section in mm2);
  - eye/brow clay discrepancy 10.35 mm2 -> ~0.
- Family:
  - shirt stripes change colour across a band (fix the band);
  - brows, clothing edges and hair regions from your findings;
  - brow tips >= 0.45 mm;
  - walls 614.5 mm2 under 0.8 mm: thicken hidden or show which are designed tips (a figure that breaks when supports come off is a failed print).
- Elf:
  - the black round the eyes looks smudged in finished-model.png. Black = only the sculpted lash clay, with clean edges. Eyeball = white except the iris and ONE catchlight on the art's side, the same side in both eyes;
  - walls 50.85 mm2 at the grip;
  - eye/brow discrepancy 10.25 mm2 -> ~0.

5. Make the audit catch the owner's kind of complaint: for every finding you fix, keep a before-mesh fixture and prove the audit flags it before and passes it after. List which check caught what.

Printing rules (all jobs):
- Snapmaker U1 with 4 heads, 0.16 mm layers for the WHOLE print.
- Tilt about 45 deg face-up only with 0-2 stops, otherwise print upright.
- Tilted plates get a support ENFORCER on the base/soles.
- Support blockers on the faces, and supports easy to remove.
- Silk gold renders shiny.
- Watertight, no colour island under 0.5 mm2 unless designed.

Show me:
- filament colours, studio light;
- front hero, 4 sides, face close-ups at yaw 0/+-35/+-60/+-90 next to the grey clay;
- the whole-body magenta sheets before/after;
- the art next to the model at the art angle;
- one ranked "top findings" sheet per model.

End each job with REPORT.md: requirement | done / not done | evidence | reason, and what you did NOT check. Update CHANGES.md with what changed and what failed, with numbers.
```
