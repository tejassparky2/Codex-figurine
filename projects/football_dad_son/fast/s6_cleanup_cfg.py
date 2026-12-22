"""color_r1: cleanup.json for scripts/colour_cleanup.py (labels 0 skin 1 black 2 white 3 blue 4 orange; person 0 dad,
1 boy).  Protect boxes (front-projected [x0, x1, z0, z1]): the dad's eyes + brows, the boy's mouth, the boy's
sunglasses.  Smooth zones: hair/skin edges of both heads (sunglasses excluded), the dad's goatee, the ball's blue patches.  Specks < 0.5 mm2
anywhere, < 1.0 mm2 in the face boxes.  usage: s6_cleanup_cfg.py out.json"""
import sys, json
cfg = {"_doc": "football_dad_son color_r1 (s6_cleanup_cfg.py)", "n_labels": 5,
       "protect_boxes": [[-28.0, -5.5, 151.0, 160.5],          # dad eyes + brows
                         [22.0, 33.0, 123.0, 129.0],            # boy mouth crescent
                         [8.0, 47.0, 127.0, 143.0]],            # boy sunglasses (front)
       "smooth": [
           {"name": "dad_hairline", "person": 0, "box": [-36, 3, -50, 10, 158, 181], "labels": [1, 0],
            "radii": [0.6, 0.3], "voters": 0.25},
           {"name": "dad_goatee", "person": 0, "box": [-28, -8, -46, -28, 127, 140], "labels": [1, 0],
            "radii": [0.5, 0.3], "voters": 0.25},
           {"name": "boy_hairline", "person": 1, "box": [3, 50, -40, 12, 118, 165], "labels": [1, 0],
            "radii": [0.6, 0.3], "voters": 0.25, "exclude_boxes": [[8, 47, -45, -20, 126, 144]]},
           {"name": "ball_patches", "person": 1, "box": [37, 67, -30, 2, 63, 93], "labels": [3, 2],
            "radii": [0.7, 0.4], "voters": 0.25}],
       "specks": {"mm2": 0.5, "face_mm2": 1.0, "face_boxes": [[-36, 3, 128, 175], [6, 48, 110, 152]]}}
json.dump(cfg, open(sys.argv[1], "w"), indent=1)
