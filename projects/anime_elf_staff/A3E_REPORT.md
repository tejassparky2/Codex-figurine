# anime_elf_staff A3e report (~17 min): eye spot cleanup -> work/figure_a3e.npz (1,431,038 faces, edges !=2: 0)
1. R outer-corner tab: cut on the R opening outline (617 faces) -> 1.815 mm² black -> white. Gone at y-14 / y-49.
2. L flecks: only 0.062 mm² removed. The visible flecks (y21, y-49) are parts of the DESIGNED spike triangles landing on
   skin beside the sculpted spikes (joined from the front, separate from the side). Fix needs spikes clipped to the
   sculpted ridges (a 0.99 mm² image pass ate a spike: discarded).
3. Slivers in the whites: R 1.18 mm² skin -> white; L 0.205 -> white + 0.672 mm² (hidden crease inside the iris circle,
   0.4-0.5 mm deep) -> iris black (white drew a streak). Iris/catchlight unchanged.
Tools a3e_fix.py, a3e_fleck.py, a3e_renders.py. Front views clean; side-view L spike flecks remain.
