# Silica gel tube (owner 2026-12-27 ~20:31: "give me 3d print like this to storge and keep silica gel or any better you can make" + a reel)
Use (owner 20:42): LOOSE orange beads that turn green, reheated outside the tube; not packets.
Reel: round screw jar about 6 cm wide, ring slots in the lid, loose orange beads, lying in the corner of an Aristo Lock & Fresh box.
**Ours:** 46 x 56.8 mm tube that sits in the HOLE of the spool, so it takes no room in the box; one per spool; screw lid (2-start, 45 deg, 0.4 mm play), slits 1.2 mm (packets or loose beads), Y3D cut through as vents.
Room 69 cm3 = about 50 g loose beads or (guess) 5-6 paper packets of 5 g. Hole of his Numakers spools: 54-55 mm (measured in his two photos of 28 Dec, `projects/holder_numbers`): the 46 mm tube goes in with 4 mm room all round.
- `tube.py N` -> meshes + plate of N; `pic.py` -> picture scenes. File: `Silica-Tube-1-A1.3mf`, one colour, 0.24 mm, 1 h 28, 24 g, no supports, 5 mm brim, no stops. 3 tubes = 3 h 43, 70 g (sliced, not made as a file).
- Checks: lid on jar overlap 0, lid pulled 1 mm = blocked, Bambu warning empty, verify PASS, first layer ok, 0 patches in the air. Sent 27 Dec 21:01 as a test of 1; the rest after the gel arrives (his words). Test piece started in PURPLE on 2026-12-28 (his "Started in purple"): all later tubes in purple too.
- Learnt: Bambu draws rings as G2/G3 arcs; `qa/new_islands.py` reads an arc as a straight chord and reports false "starts in the air" on round parts -> slice round parts with `enable_arc_fitting=0`. Number of slits and lean hardly change the time (85-93 min).
- PLA goes soft near 60 C: never put the tube in the oven with the beads.
