"""h5_rtemple_side.py SPEC_OUT.json : r7b, her RIGHT temple / cheek side (the curtain lock in front of her right ear, hR35 picture left):
skin chips inside the hair + black teeth past the sculpted strand edge (look/b32.jpg).  Retouch view -45.5,-36.0,123.6 yaw -19.2 elev -12.5:
the strand's outer edge read off the clay (x 0.86-1.1 mm); hair side (2.3 mm wide) skin -> black, face side 0.5 mm black -> skin."""
import sys, json, numpy as np
VIEW = [-45.5, -36.0, 123.6, -19.2, -12.5]
E = [(1.1, 2.4), (1.08, 2.0), (1.0, 1.0), (0.86, 0.0), (0.9, -1.0), (1.07, -2.0), (1.1, -2.4)]
hair = E + [(-1.4, -2.4), (-1.4, 2.4)]
face = E + [(x + 0.5, y) for x, y in E[::-1]]
json.dump([{"name": "her right temple side: skin chips inside the curtain lock -> black (left of the sculpted strand edge)", "view": VIEW, "poly": hair, "to": 1, "from": [0], "deep": 0.6},
           {"name": "her right temple side: black teeth past the strand edge -> skin (0.5 mm band)", "view": VIEW, "poly": face, "to": 0, "from": [1], "deep": 0.6}], open(sys.argv[1], "w"), indent=0)
