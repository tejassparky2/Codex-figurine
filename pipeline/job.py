"""JOB.yaml: one spec per job, so per-model numbers live in data and not in scripts (docs/WORKFLOW_V2.md S0).

JOB.yaml is typed by a person (style, palette, people, objects, text).  Measured numbers (eye openings, landmarks,
plane heights) go under `measured:` and are written by tools or picked once; sizes that follow from the rules are
DERIVED here (derive()), never typed.
"""
from __future__ import annotations

from pathlib import Path

from . import rules as R

TEMPLATE = """# JOB.yaml - one spec per job (docs/WORKFLOW_V2.md S0).  No customer names here: job ids only.
job: {job}
product: {product}          # {products}
style: {style}              # {styles}  (ask the owner when the job does not say)
height_mm: {height}
approved: approved/         # the approved render file; the only input to 3D
printer: {{heads: 4, nozzle: 0.4, layer: 0.16, tilt_deg: -45, allow_upright: true}}
palette:                    # colour name -> spool on the shelf (pipeline/rules.py SHELF); hexes are filled in
  skin: Apricot
  black: Black
  white: Pure White
people:
  - id: person1
    objects:                # every object the customer would name, with its colour
      skin: skin
      hair: black
      brows: black
      eyes: {{style: {style}}}
      mouth: {{teeth: false}}
      garments:
        - {{name: top, colour: white}}
base: {{text: [], heart: false, flat_top: false}}   # kit.py base; more keys: pipeline/basekit.py DEFAULTS
soles: {{max_cut_mm: 1.5}}     # kit.py soles: plane cut when under 80 % of the footprint touches (RULES 5.7)
parts: {{island_share: 0.05}}  # kit.py split: one part per entry of `people`, in that order
measured: {{}}                # filled by tools: eyes: {{person1: {{left_opening_mm: 0.0, right_opening_mm: 0.0}}}}
files: {{circles: circles.json, objects: objects.json, contacts: contacts.json, corrections: corrections.json}}
decisions: []               # dated owner rulings for this job
"""


def template(job, product="figure", style="pixar", height=None):
    height = height or R.DEFAULT_HEIGHT_MM.get(product, 120)
    return TEMPLATE.format(job=job, product=product, style=style, height=height,
                           products=" | ".join(R.PRODUCTS), styles=" | ".join(R.STYLES))


def load(path):
    import yaml
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise ValueError(f"{path}: not a mapping")
    d["_path"] = str(path)
    lock = Path(path).with_name("JOB.lock.yaml")              # written by scripts/intake.py, never typed
    if lock.is_file():
        lk = yaml.safe_load(lock.read_text(encoding="utf-8")) or {}
        d["lock"] = lk
        meas = dict(lk.get("measured") or {})
        meas.update(d.get("measured") or {})                   # a hand-typed value in JOB.yaml is an override
        d["measured"] = meas
    return d


def _colours_of(obj):
    """Every colour name used by one person's objects block."""
    out = []
    for k, v in (obj or {}).items():
        if isinstance(v, str):
            out.append((k, v))
        elif isinstance(v, dict) and "colour" in v:
            out.append((k, v["colour"]))
        elif isinstance(v, list):
            for it in v:
                if isinstance(it, dict) and "colour" in it:
                    out.append((f"{k}.{it.get('name', '?')}", it["colour"]))
    return out


def validate(d):
    """-> (errors, warnings).  Errors stop the job; warnings go to the owner's plan sheet."""
    err, warn = [], []
    for k in ("job", "product", "style", "height_mm", "palette"):
        if k not in d:
            err.append(f"missing '{k}'")
    if d.get("product") not in R.PRODUCTS:
        err.append(f"product '{d.get('product')}' is not one of {R.PRODUCTS}")
    if d.get("style") not in R.STYLES:
        err.append(f"style '{d.get('style')}' is not one of {R.STYLES}: ask the owner which style (RULES 2)")
    pal = d.get("palette") or {}
    for name, spool in pal.items():
        sp = spool["spool"] if isinstance(spool, dict) else spool
        if sp not in R.SHELF:
            err.append(f"palette '{name}': spool '{sp}' is not on the shelf (RULES 4.2); shelf: {sorted(R.SHELF)}")
    pr = d.get("printer") or {}
    heads = int(pr.get("heads", R.HEADS))
    figure = d.get("product") in ("figure", "couple", "figure_group", "bust", "cake_topper")
    people = d.get("people") or []
    if figure and not people:
        err.append("a figure product needs at least one entry under 'people'")
    if d.get("product") in ("couple", "figure_group") and len(people) < 2:
        warn.append("couple / group with fewer than two people listed")
    for p in people:
        pid = p.get("id", "?")
        used = _colours_of(p.get("objects"))
        for what, c in used:
            if c not in pal:
                err.append(f"{pid}.{what}: colour '{c}' is not in the palette")
        n = len({c for _, c in used})
        if n > heads:
            warn.append(f"{pid}: {n} colours on {heads} heads: needs pause swaps or a split (RULES 4.1: split, then "
                        f"pauses at the tilt, then re-orient, then merge only with the owner's OK)")
        eyes = (p.get("objects") or {}).get("eyes")
        if figure and d.get("style") in R.EYES:
            if not isinstance(eyes, dict):
                err.append(f"{pid}: no 'eyes' object")
            elif eyes.get("iris", "black") != "black":
                err.append(f"{pid}: irises are black, never {eyes.get('iris')} (RULES 4.9 / 4.10)")
        mouth = (p.get("objects") or {}).get("mouth") or {}
        for banned in ("lipstick", "smile_lines", "black_inside"):
            if isinstance(mouth, dict) and mouth.get(banned):
                err.append(f"{pid}: mouth.{banned} is not allowed (RULES 4.3)")
        hair = (p.get("objects") or {}).get("hair")
        if isinstance(hair, list):
            err.append(f"{pid}: hair is one solid colour; two-tone hair is dry-brushed by hand (RULES 4.4)")
    base = d.get("base") or {}
    if base.get("heart") and not any("heart" in str(x).lower() for x in d.get("decisions", [])):
        warn.append("base.heart is true: only when the customer asked (RULES 5.8); record it under decisions")
    h = d.get("height_mm")
    if isinstance(h, (int, float)) and figure and len(people) >= 2 and h <= 150:
        warn.append(f"{len(people)} people at {h} mm: heads will be about 20-25 mm; faces are suggestion-level "
                    f"(RULES 3.11). Tell the owner before colouring")
    return err, warn


def palette_hexes(d):
    """colour name -> [slicer hex, preview hex] for circles.json / objects.json / contacts.json palettes."""
    out = {}
    for name, spool in (d.get("palette") or {}).items():
        sp = spool["spool"] if isinstance(spool, dict) else spool
        hx = [R.SHELF.get(sp, "#FF00FF")]
        if isinstance(spool, dict):
            hx += [v for k, v in spool.items() if k.endswith("hex")]
        if sp in R.PREVIEW_HEX:
            hx.append(R.PREVIEW_HEX[sp])
        out[name] = sorted(set(hx))
    return out


def derive(d):
    """Sizes that follow from the rules and the measured numbers.  -> (derived dict, warnings)."""
    out, warn = {"eyes": {}}, []
    style = d.get("style")
    nozzle = float((d.get("printer") or {}).get("nozzle", R.NOZZLE_MM))
    for pid, m in ((d.get("measured") or {}).get("eyes") or {}).items():
        lo, ro = m.get("left_opening_mm"), m.get("right_opening_mm")
        if not lo or not ro:
            warn.append(f"{pid}: eye openings not measured yet")
            continue
        rule = R.EYES.get(style, {})
        if rule.get("equal_openings"):                     # semi_real: both eyes use the smaller sculpted opening
            lo = ro = min(lo, ro)
        r = min(lo, ro)                                    # the same iris radius in both eyes, always
        dl, wl = R.eye_design(style, r, nozzle)
        out["eyes"][pid] = {**dl, "left_opening_mm": lo, "right_opening_mm": ro}
        warn += [f"{pid}: {w}" for w in wl]
        if abs(m["left_opening_mm"] - m["right_opening_mm"]) > 0.15 * max(m["left_opening_mm"], m["right_opening_mm"]):
            warn.append(f"{pid}: eye openings differ by more than 15 % ({m['left_opening_mm']} vs "
                        f"{m['right_opening_mm']} mm): a turned head? design the eyes in the FACE frame (RULES 4.10)")
    return out, warn
