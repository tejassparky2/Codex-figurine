"""One loader for a coloured model: a working .npz (v, f, l) or an EXPORTED paint_color .3mf read back from disk.

Reading the 3MF back is the point: every check in this package can run on the file the owner receives, not on the
arrays that were meant to be written (Codex's material_gate idea; docs/WORKFLOW_V2.md S6).
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))


@dataclass
class Model:
    V: np.ndarray                       # (n,3) float32, mm
    F: np.ndarray                       # (m,3) int32
    L: np.ndarray                       # (m,) int16 colour index into `hexes`
    hexes: list                         # "#RRGGBB" per colour index
    share: np.ndarray | None = None     # 3MF only: share of the face its main colour holds (1.0 = whole triangle)
    parent: np.ndarray | None = None
    source: str = ""

    @property
    def nf(self):
        return len(self.F)


def _hex(h):
    h = h.strip().upper()
    return h[:7] if h.startswith("#") else "#" + h[:6]


def read_palette(palette):
    """list of hex | "a,b,c" | path to a JSON file holding a list or {"palette": [...]} -> list of hex (or [])."""
    if palette is None:
        return []
    if isinstance(palette, (str, Path)) and Path(str(palette)).is_file():
        palette = json.loads(Path(palette).read_text())
        palette = palette["palette"] if isinstance(palette, dict) else palette
    elif isinstance(palette, str):
        palette = [p for p in palette.split(",") if p.strip()]
    return [_hex(h) for h in palette]


def read_names(names=None, palette=None):
    """Colour names for a job -> {"skin": ["#DEA485"], ...}.  One reader for circles / objects / contacts tools.

    names:   "skin,black,white"  or a JSON list file            names in LABEL ORDER of `palette` (the job's bare hex
                                                                 list, e.g. palette.json = {"palette": ["#..", ...]})
             "skin=#DEA485,black=#141414"                        explicit
             a JSON file with a "palette" mapping (circles.json, objects.json, contacts.json) or a "names" list
             JOB.yaml                                            names -> slicer + preview hex of each spool
    palette: the same value given to --palette; a palette.json may carry its own "names" list.
    A name that is "-" or empty is skipped (an unused slot)."""
    def from_list(lst):
        hx = read_palette(palette)
        if not hx:
            raise ValueError("a names list needs --palette (hex list in label order) to pair with")
        if len(lst) > len(hx):
            raise ValueError(f"{len(lst)} names for a palette of {len(hx)} colours")
        return {str(n).strip(): [hx[i]] for i, n in enumerate(lst) if str(n).strip() not in ("", "-")}

    if names is None or names == "":
        if isinstance(palette, (str, Path)) and Path(str(palette)).is_file():
            d = json.loads(Path(palette).read_text(encoding="utf-8"))
            if isinstance(d, dict) and isinstance(d.get("names"), list):
                return from_list(d["names"])
        return {}
    if isinstance(names, dict):
        return {k: ([v] if isinstance(v, str) else list(v)) for k, v in names.items()}
    if isinstance(names, (list, tuple)):
        return from_list(list(names))
    s = str(names)
    if Path(s).is_file():
        if Path(s).suffix.lower() in (".yaml", ".yml"):
            from . import job as JB
            return JB.palette_hexes(JB.load(s))
        d = json.loads(Path(s).read_text(encoding="utf-8"))
        if isinstance(d, list):
            return from_list(d)
        if isinstance(d.get("palette"), dict):
            return read_names(d["palette"])
        if isinstance(d.get("names"), list):
            return from_list(d["names"])
        raise ValueError(f"{s}: no 'palette' mapping and no 'names' list")
    if "=" in s:
        out = {}
        for part in s.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                out.setdefault(k.strip(), []).append(_hex(v))
        return out
    return from_list([x for x in s.split(",")])


def merge_names(file_names, cli_names):
    """Names from a manifest win; names given on the command line fill what the manifest lacks."""
    out = dict(cli_names or {})
    out.update(file_names or {})
    return out


def load(path, palette=None):
    """.npz (v, f, l[, parent]) + palette, or a paint_color .3mf (palette = its filament_colour)."""
    path = Path(path)
    if path.suffix.lower() == ".npz":
        z = np.load(path)
        V = np.asarray(z["v"], np.float32)
        F = np.asarray(z["f"], np.int32)
        L = np.asarray(z["l"]).astype(np.int16)
        par = np.asarray(z["parent"]) if "parent" in z.files else None
        return Model(V, F, L, read_palette(palette), None, par, str(path))
    if path.suffix.lower() != ".3mf":
        raise ValueError(f"{path}: expected .npz or .3mf")
    import mesh3mf
    import paintcodes
    tm = mesh3mf.read_3mf(path)
    if not tm.meshes:
        raise ValueError(f"{path}: no mesh")
    if not any(m.paint_codes for m in tm.meshes):
        raise ValueError(f"{path}: no paint_color on any triangle (colorgroup/basematerials files import blank in "
                         f"Snapmaker Orca; docs/RULES.md 5.9)")
    if not tm.filament_colour:
        raise ValueError(f"{path}: no filament_colour in project_settings.config")
    Vs, Fs, Ls, Ss, off = [], [], [], [], 0
    for m in tm.meshes:
        codes = m.paint_codes if m.paint_codes is not None else [""] * len(m.triangles)
        slot, share = paintcodes.face_slots(codes)
        Vs.append(np.asarray(m.vertices, np.float32))
        Fs.append(np.asarray(m.triangles, np.int32) + off)
        Ls.append((slot - 1).astype(np.int16))
        Ss.append(share)
        off += len(m.vertices)
    return Model(np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ls), [_hex(h) for h in tm.filament_colour],
                 np.concatenate(Ss), None, str(path))


def hex_rgb(h):
    h = _hex(h)
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def colour_index(model, names, name, tol=40.0):
    """Index into model.hexes of the named colour, or None when the model has no such filament.

    names: {"skin": ["#DEA485", "#E6BAA8"], "black": "#141414", ...}; several hexes = the preview hex and the
    slicer hex of the same spool.  Nearest palette entry within `tol` (RGB distance) wins.
    """
    if name not in names:
        raise KeyError(f"colour '{name}' is not in the palette names: {sorted(names)}")
    want = names[name]
    want = [want] if isinstance(want, str) else list(want)
    if not model.hexes:
        raise ValueError("model has no palette: pass --palette (hex list in label order)")
    P = np.stack([hex_rgb(h) for h in model.hexes])
    best, bd = None, tol
    for w in want:
        d = np.linalg.norm(P - hex_rgb(w)[None], axis=1)
        if d.min() <= bd:
            best, bd = int(d.argmin()), float(d.min())
    return best


def readback(model_3mf, npz_path, to_slot=None):
    """Triangle-for-triangle check that an exported 3MF holds the labels of the working .npz.

    Returns a dict; "ok" is False when the vertex indices of any triangle differ, the counts differ, a triangle
    is only partly painted, or a label does not match (after the optional finish-label -> slot map)."""
    z = np.load(npz_path)
    F = np.asarray(z["f"], np.int32)
    L = np.asarray(z["l"]).astype(np.int16)
    out = {"faces_npz": int(len(F)), "faces_3mf": int(model_3mf.nf)}
    if len(F) != model_3mf.nf:
        out.update(ok=False, why="face count differs")
        return out
    same_tri = bool(np.array_equal(F, model_3mf.F))
    want = L if to_slot is None else np.asarray(to_slot, np.int16)[L]
    partial = int((model_3mf.share < 0.999).sum()) if model_3mf.share is not None else 0
    wrong = int((want != model_3mf.L).sum())
    out.update(ok=same_tri and wrong == 0 and partial == 0, triangle_order_identical=same_tri,
               label_mismatches=wrong, partly_painted_triangles=partial)
    return out
