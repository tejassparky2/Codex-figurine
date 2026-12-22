# Which part stands wrong? Measured from one phone photo (2026-12-23, "Don't fits")
1. `solve_base.py` + `solve2.py`: camera from the photo (heart outline, plaque slot, pocket edge) -> where every foot should be, drawn on the photo.
2. `feet.py girl|mom`: slide the design part on the base until its colour patch covers the photo: mom 0.1 mm from her place, girl 4.1 mm out (2.7 mm outward, 3.1 mm forward), turned about 1 degree.
3. `hit.py` / `catch.py`: exact overlap (manifold) on the way in: straight 0 mm3; leaning 2 degrees her head catches mom's hair 82-85 mm above the floor. `tight.py` (nearest-point sign test) gave FALSE hits on thin hair strands: trust `hit.py`.
4. `picture.py`: the owner's picture. Other photo: change the picks in `solve_base.py`.
Result: base and mom are right; the girl is not pushed all the way onto mom (or dried glue / a piece of the old mom sits between them).
