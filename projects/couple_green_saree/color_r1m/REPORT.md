# couple_green_saree r1m: whole-model clean-up (worker, 2026-12-14)

Checkpoint (~00:28, 24 min in): work/checkpoint_groom.npz = li + mala/collar gold by relief (first try g1: collar
patches gone, strands separated, beads still ragged: being tuned); work/checkpoint_bride.npz = li unchanged (bride
eyes/brows next). Finding: li paints the groom's 4-5 bead strands as ONE gold blob (shirt between the strands gold),
renders/m1_relief_150.jpg; g1 turned 701.6 mm2 of that gold to white (renders/m2_mala_g1.jpg).
- 00:28 checkpoint 2: work/checkpoint_groom.npz = groom_m (li -> mala by bead relief -> stole csmooth -> forehead/temple hairline by crease watershed), work/checkpoint_bride.npz = bride_m (li -> brows whole pad + unseen tail faces -> border csmooth on bangles/hem/neckline, necklaces untouched). open 0 / non-manifold 0 both. Open: bride white on lid, lash serration, bride hairline (m8 on bride made skin holes: rejected).

## Final (worker report, pasted by the coordinator, 2026-12-14 01:10)
Meshes: work/groom_m.npz (= g12), work/bride_m.npz (= b8); 0 open / 0 non-manifold, li vertices bit-identical.
Groom: mala by bead relief (m2), stole csmooth 0.45 (m4, 20 chains), forehead hairline by crease (m8; black band on
skin gone, 3.6 mm2), lock-tip chips reverted (m15), mala outlines csmooth (m20), strand gaps closed R 0.35 (m21,
35.6 mm2), back collar back to li band (m17). Bride: whole brow pad incl. unseen tail faces (m3), borders csmooth
(m4), temple slivers + waist/bangle strands reverted to li (m17).
Owner circles: O1 forehead fixed (lock-tip undercuts left); O2 glasses arm small change, no check caught it;
O3 bride brows FIXED (uncoloured 0.485 -> 0.048), eyes NOT (white on lid 0.55/0.56 per eye, lash teeth);
O4 groom FRONT collar gold fleck NOT fixed (only clay_check caught it); O5 back collar gold partly (5.30 -> 1.71).
r1j rows: 9/10 stole partly (thin green line side view, gap in back gold border at the waist), 11 mala partly
(flecks, broken bits), 12 collar partly, 13 bride back border done, 14 neckline done, 15 bangles reverted, 16 back
necklace not changed, 17 hem done, 20 bride hairline NOT (method made skin holes, rejected).
Checks li -> m: autocheck groom 10/11.05 -> 15/13.78 (white strips between strands), bride 7/4.86 -> 7/5.14;
hair_edge OK both; view_sawtooth groom collar 0.105 -> 0.19 (worse), bride face 0.120 -> 0.116 FAIL;
clay_check HOLD both (groom whole body uncoloured 8.34 -> 5.83, spill 16.1 -> 11.5; bride uncoloured 2.39 -> 0.53,
spill 6.44 -> 3.42). clay_check floods with --relief-labels 3 on designed flat gold (stole border, shoes).
Worker verdict: do NOT send as all fixed; bride eyes and the front collar fleck need one more focused round.
