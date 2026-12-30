"""Owner rules as numbers, one place.  Every value cites its section of docs/RULES.md; change the document first.

Values marked OWNER TO CONFIRM follow the conservative default listed in RULES.md section 10.
"""
from __future__ import annotations

PRODUCTS = ("figure", "couple", "figure_group", "bust", "idol", "cake_topper", "base", "keychain", "clock")
STYLES = ("pixar", "semi_real", "statue")                      # RULES 2: ask the owner when a job does not say

# RULES 4.2 / MEM filament-stock: spools on the shelf, with the hex written into the 3MF
SHELF = {
    "Apricot": "#E6BAA8", "Black": "#0E0E10", "Pure White": "#FFFFFF", "Tan": "#B79A77", "Dark Brown": "#4C2C21",
    "Simply Silver": "#8C979D", "Royal Blue": "#01387B", "Orange": "#F9A800", "Yellow": "#FFCC33", "Red": "#BB1D11",
    "Pink": "#F1B3C0", "Purple": "#854C83", "Light Blue": "#7FB2E5", "Bright Blue": "#3A5F9E", "Grass Green": "#00B51B",
    "Silk Gold": "#EFC13A",   # owner 2026-12-10 "turn yellow to gold": silk gold PLA (slicer swatch)
    "Silk Molten Gold": "#EFC304",   # Numakers PLA Silk; the gold for new files (owner 2026-12-24 "Silk Molten gold came out good"); same hex as docs/filament_seed.json
    "Matte Beige": "#B79A77",  # owner 2026-12-04: the "Tan" spool on the shelf IS PLA Matte Beige (light milk-brown);
                               # hex given by the owner 2026-12-08 (was the estimate #C9AE8F). Skin for dark-skinned clients.
    "Rust Copper": "#8D4931",  # owner 2026-12-11 (Kylo poodle coat): Numakers PLA+ Rust Copper, maker hex
    "Light Beige": "#D7CAAB", "Imperial Red": "#6E0B05",   # owner photos 2026-12-17 (full spool list: docs/filament_seed.json); maker hexes
    "Dark Green": "#0F7A4A",   # WOL3D bottle green, open on the table (docs/filament_seed.json); shown colour, swatch not measured (2026-12-23)
    "Army Green": "#4B5320",   # owner 2026-12-03 (bust shirt): on the shelf; hex = standard army green, OWNER CONFIRM swatch. 2026-12-14: the owner's dark green spool is WOL3D; photo looks bottle/teal green (~#233331 in dim light), NOT olive: measure the real swatch
}
SKIN_SLICER_HEX = "#E6BAA8"     # RULES 9.10 (OWNER TO CONFIRM)
SKIN_PREVIEW_HEX = "#DEA485"    # RULES 9.10 (OWNER TO CONFIRM)
# skin spools as they look PRINTED (median lit skin from the owner's print photos) -> used for previews only
PREVIEW_HEX = {"Apricot": SKIN_PREVIEW_HEX,
               "Matte Beige": "#C1A084",   # owner's printed bust photo 2026-12-08 (Lab 68 / 7.5 / 18.6); slicer #B79A77
               "Silk Gold": "#D4AF37"}    # renders: silk gold reads metallic gold, never flat yellow (owner 2026-12-10)

HEADS = 4                       # RULES 9.14
NOZZLE_MM = 0.4
TILT_DEG = -45.0                # RULES 5.1 (owner ~45 since 2026-12-03; was -34.5)
LAYER_MM = 0.16                 # RULES 5.13 (owner 2026-12-05: 0.16 mm for the whole print)
MAX_TILT_PAUSES = 2             # RULES 5.2a (owner 2026-12-03): tilt only with 0-2 printer stops, else straight
COUNT_MARGIN_MM = 0.3           # RULES 9.3: colour counting at the tilt
PAUSE_GAP_MIN_MM = 0.5          # RULES 9.3: refuse to export under this
PAUSE_GAP_TARGET_MM = 1.0       # RULES 9.3: design target (plane cut before contour split)
SOLE_CONTACT_MIN = 0.80         # RULES 5.7
DEFAULT_HEIGHT_MM = {"figure": 120, "bust": 120, "couple": 150, "figure_group": 150}   # RULES 9.12 (OWNER TO CONFIRM)

# RULES 4.9 / 4.10: eyes.  Ratios are of the opening height measured on the grey sculpt (visible height for semi_real)
EYES = {
    "pixar": {"iris_ratio": 0.52, "catchlight_ratio": 0.30, "catchlight_side": "upper_right",
              "lash_mm": (0.45, 0.50), "lower_line": False, "iris_colour": "black", "enlarge": False,
              "min_opening_mm": 1.5},
    "semi_real": {"iris_ratio": 0.80, "catchlight_ratio": 0.0, "lash_mm": (0.22, 0.22), "lower_line": False,
                  "iris_colour": "black", "enlarge": False, "min_opening_mm": 0.7,
                  "equal_openings": True, "face_frame": True},
}
MIN_LINE_MM = 0.40              # RULES 9.2: below one nozzle line a feature may not print
MOUTH = {"black_inside": False, "smile_lines": False, "lipstick": False, "teeth": "one smooth white crescent pinned "
         "at the mouth corners"}                                # RULES 4.3
CONTOUR_SPLIT = {"iter": 0, "t_iter": 4, "t_iter_garments": 10, "max_iter": 1}          # RULES 9.4
MODE_FILTER = {"r": 0.5, "share": 0.6, "iter": 3}               # RULES 9.14


def eye_design(style, opening_mm, nozzle=NOZZLE_MM):
    """Designed eye sizes for one eye from its measured opening height.  -> (sizes, warnings)."""
    if style not in EYES:
        return {}, [f"style '{style}' has no eye rule (statue: eyes come from the flat art)"]
    e = EYES[style]
    r = e["iris_ratio"] * opening_mm
    out = {"opening_mm": round(opening_mm, 3), "iris_radius_mm": round(r, 3), "lash_mm": e["lash_mm"][0],
           "catchlight_radius_mm": round(e["catchlight_ratio"] * r, 3) if e["catchlight_ratio"] else None}
    warn = []
    if opening_mm < e["min_opening_mm"]:
        warn.append(f"eye opening {opening_mm:.2f} mm is under {e['min_opening_mm']} mm: the face is too small to "
                    f"carry an eye in filament (RULES 3.11); say so before colouring, or print larger")
    if 2 * r < 2 * nozzle:
        warn.append(f"iris diameter {2 * r:.2f} mm is under two nozzle lines")
    if out["catchlight_radius_mm"] and 2 * out["catchlight_radius_mm"] < nozzle:
        warn.append(f"catchlight {2 * out['catchlight_radius_mm']:.2f} mm across is under one nozzle line: it may "
                    f"not print")
    if out["lash_mm"] < MIN_LINE_MM:
        warn.append(f"lash {out['lash_mm']} mm is under one nozzle line: approved look, unproven print (RULES 9.2)")
    return out, warn
