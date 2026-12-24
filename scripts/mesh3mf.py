"""3MF reading and writing, with no third-party mesh library.

Why hand-rolled: the two encodings this pipeline cares about -- <m:colorgroup>
per-triangle indices, and Bambu's paint_color per-triangle attribute -- are
both dropped by every general mesh loader.  We need byte-level control of the
container anyway, because zip entry order and the <build> section are load-
bearing (see verify_3mf.py).

Two container shapes are handled:

  bare       3D/3dmodel.model holds the mesh AND the <build> items.
             This is what colorize_3mf.py / segment_paint_3mf.py emit.

  project    Bambu/Orca layout.  3D/3dmodel.model holds only <build> plus
             component references; the mesh lives in 3D/Objects/object_N.model.
             Metadata/project_settings.config carries the filament palette.
             This is what colorgroup_to_painted.py emits and what
             split_painted_3mf.py requires as input.
"""

from __future__ import annotations

import json
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

CORE_NS = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MAT_NS = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
PROD_NS = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
REL_TYPE = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"

CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    '<Default Extension="png" ContentType="image/png"/>'
    '<Default Extension="gcode" ContentType="text/x.gcode"/>'
    "</Types>"
)

ROOT_RELS = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    f'<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="{REL_TYPE}"/>'
    "</Relationships>"
)

# Bambu paint_color codes, filament slot 1..N.  Slot 1 is also representable as
# "no attribute at all"; we write it explicitly so every triangle is accounted
# for.  Verify against a real project on first use -- split_painted_3mf.py never
# assumes this table, it reads the codes out of the file.
PAINT_CODES = ["4", "8", "0C", "1C", "2C", "3C", "4C", "5C", "6C", "7C", "8C", "9C",
               "AC", "BC", "CC", "DC"]

_IDENTITY = "1 0 0 0 1 0 0 0 1 0 0 0"


# --------------------------------------------------------------------------
# data
# --------------------------------------------------------------------------
@dataclass
class Mesh3MF:
    """One <object> worth of geometry."""
    object_id: int
    vertices: np.ndarray          # (N,3) float64
    triangles: np.ndarray         # (M,3) int64
    face_color_index: np.ndarray | None = None   # (M,) int, into colorgroup
    paint_codes: list[str] | None = None         # (M,) Bambu codes, "" = slot 1
    name: str = ""
    component_transform: str | None = None       # project files: where the part sits inside its object
    parent_id: int | None = None                 # project files: the object (build item) it belongs to


@dataclass
class ThreeMF:
    path: Path
    entries: list[str]                       # zip names, in stored order
    meshes: list[Mesh3MF] = field(default_factory=list)
    modifiers: list[Mesh3MF] = field(default_factory=list)   # strength boxes and blockers: never part of the figure
    colorgroup: list[str] = field(default_factory=list)   # ["#RRGGBBAA", ...]
    basematerials: list[str] = field(default_factory=list)
    build_items: list[dict] = field(default_factory=list)  # {objectid, transform}
    obj_entry: str = "3D/3dmodel.model"       # zip entry the mesh lives in
    build_entry: str = "3D/3dmodel.model"     # zip entry the <build> lives in
    filament_colour: list[str] = field(default_factory=list)
    is_project: bool = False

    # convenience -----------------------------------------------------------
    @property
    def mesh(self) -> Mesh3MF:
        if not self.meshes:
            raise ValueError(f"{self.path}: no mesh found")
        return self.meshes[0]

    def raw(self, name: str) -> bytes:
        with zipfile.ZipFile(self.path) as z:
            return z.read(name)


# --------------------------------------------------------------------------
# parsing
# --------------------------------------------------------------------------
_RE_VERT_FAST = re.compile(
    rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"')
_RE_VERT_SLOW = re.compile(rb'<vertex\b([^>]*)>')
_RE_TRI_FAST = re.compile(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"')
_RE_TRI_TAG = re.compile(rb'<triangle\b([^>]*)>')
_RE_ATTR = re.compile(rb'([A-Za-z_:][-A-Za-z0-9_:.]*)="([^"]*)"')
_RE_OBJECT = re.compile(
    rb'<object\b([^>]*)>(.*?)</object>', re.DOTALL)
_RE_COLORGROUP = re.compile(
    rb'<(?:\w+:)?colorgroup\b([^>]*)>(.*?)</(?:\w+:)?colorgroup>', re.DOTALL)
_RE_COLOR = re.compile(rb'<(?:\w+:)?color\b[^>]*?color="([^"]+)"')
_RE_BASEMATS = re.compile(
    rb'<(?:\w+:)?basematerials\b([^>]*)>(.*?)</(?:\w+:)?basematerials>', re.DOTALL)
_RE_BASE = re.compile(rb'<(?:\w+:)?base\b[^>]*?displaycolor="([^"]+)"')
_RE_BUILD = re.compile(rb'<build\b[^>]*>(.*?)</build>', re.DOTALL)
_RE_ITEM = re.compile(rb'<item\b([^>]*)/?>')
_RE_COMPONENT = re.compile(rb'<component\b([^>]*)/?>')


def _attrs(blob: bytes) -> dict:
    return {k.decode(): v.decode() for k, v in _RE_ATTR.findall(blob)}


def _objects(xml: bytes):
    """(attributes, body) of every <object>; plain find instead of a lazy regex over 100+ MB"""
    i = 0
    while (i := xml.find(b"<object", i)) >= 0:
        if xml[i + 7:i + 8] not in (b" ", b">", b"\n", b"\t", b"\r"):
            i += 7
            continue
        a = xml.find(b">", i)
        e = xml.find(b"</object>", a)
        if a < 0 or e < 0:
            return
        yield xml[i + 7:a], xml[a + 1:e]
        i = e


def _parse_mesh_block(obj_attrs: dict, body: bytes) -> Mesh3MF | None:
    if b"<vertex" not in body:
        return None

    if len(body) > 200_000:         # big mesh: our machine-code reader (fast3mf.py, same answers, ~20x faster)
        try:
            from fast3mf import parse_mesh
            fast = parse_mesh(body)
        except ImportError:
            fast = None
        if fast is not None:
            return Mesh3MF(object_id=int(obj_attrs.get("id", "1")), vertices=fast[0], triangles=fast[1],
                           face_color_index=fast[2], paint_codes=fast[3], name=obj_attrs.get("name", ""))

    n_vert = body.count(b"<vertex")
    vm = _RE_VERT_FAST.findall(body)
    if len(vm) != n_vert:  # non-canonical attribute order -> slow generic path
        vm = []
        for blob in _RE_VERT_SLOW.findall(body):
            a = _attrs(blob)
            vm.append((a.get("x", "0").encode(), a.get("y", "0").encode(),
                       a.get("z", "0").encode()))
    verts = np.array(vm, dtype=np.float64) if vm else np.zeros((0, 3))

    n_tri = body.count(b"<triangle")
    needs_slow = (b"paint_color" in body) or (b"p1=" in body)
    tm = _RE_TRI_FAST.findall(body)
    face_idx = None
    paint = None

    if needs_slow or len(tm) != n_tri:
        tris, idxs, paints = [], [], []
        any_p1 = False
        any_paint = False
        for blob in _RE_TRI_TAG.findall(body):
            a = _attrs(blob)
            tris.append((int(a["v1"]), int(a["v2"]), int(a["v3"])))
            if "p1" in a:
                any_p1 = True
                idxs.append(int(a["p1"]))
            else:
                idxs.append(0)
            pc = a.get("paint_color", "")
            if pc:
                any_paint = True
            paints.append(pc)
        tris_arr = np.array(tris, dtype=np.int64) if tris else np.zeros((0, 3), np.int64)
        face_idx = np.array(idxs, dtype=np.int64) if any_p1 else None
        paint = paints if any_paint else None
    else:
        tris_arr = np.array(tm, dtype=np.int64) if tm else np.zeros((0, 3), np.int64)

    return Mesh3MF(
        object_id=int(obj_attrs.get("id", "1")),
        vertices=verts,
        triangles=tris_arr,
        face_color_index=face_idx,
        paint_codes=paint,
        name=obj_attrs.get("name", ""),
    )


def _modifier_parts(z, entries) -> set[int]:
    """Part ids that Orca / Bambu does not print as the model (modifier boxes, support blockers), from model_settings.config."""
    n = next((e for e in entries if e.lower().endswith("model_settings.config")), None)
    if n is None:
        return set()
    tags = re.findall(rb'<part\b([^>]*)>', z.read(n))
    kinds = [(int(a["id"]), a.get("subtype", "normal_part")) for a in map(_attrs, tags) if "id" in a]
    normal = {i for i, k in kinds if k == "normal_part"}
    return {i for i, k in kinds if k != "normal_part"} - normal


def read_3mf(path: str | Path) -> ThreeMF:
    path = Path(path)
    with zipfile.ZipFile(path) as z:
        entries = z.namelist()
        model_entries = [e for e in entries if e.lower().endswith(".model")]
        if not model_entries:
            raise ValueError(f"{path}: no .model entry in the archive")

        root_entry = next(
            (e for e in model_entries if e.replace("\\", "/").lower() == "3d/3dmodel.model"),
            model_entries[0],
        )
        root_xml = z.read(root_entry)

        tm = ThreeMF(path=path, entries=entries, build_entry=root_entry,
                     obj_entry=root_entry)

        # colour resources ------------------------------------------------
        cg = _RE_COLORGROUP.search(root_xml)
        if cg:
            tm.colorgroup = [c.decode() for c in _RE_COLOR.findall(cg.group(2))]
        bm = _RE_BASEMATS.search(root_xml)
        if bm:
            tm.basematerials = [c.decode() for c in _RE_BASE.findall(bm.group(2))]

        # build -----------------------------------------------------------
        bd = _RE_BUILD.search(root_xml)
        if bd:
            for blob in _RE_ITEM.findall(bd.group(1)):
                a = _attrs(blob)
                if "objectid" in a:
                    tm.build_items.append(
                        {"objectid": int(a["objectid"]),
                         "transform": a.get("transform", _IDENTITY)}
                    )

        # geometry: root first, then referenced object files ---------------
        for at, body in _objects(root_xml):
            mesh = _parse_mesh_block(_attrs(at), body)
            if mesh is not None:
                tm.meshes.append(mesh)

        if not tm.meshes:
            # production extension: mesh lives in 3D/Objects/object_N.model
            tm.is_project = True
            refs, place, extra = [], {}, _modifier_parts(z, entries)
            for m in _RE_OBJECT.finditer(root_xml):
                parent = _attrs(m.group(1)).get("id")
                for blob in _RE_COMPONENT.findall(m.group(2)):
                    a = _attrs(blob)
                    p = a.get("p:path") or a.get("path")
                    if p:           # a print file with a strength box has TWO components in ONE file: read it once
                        refs.append(p.lstrip("/"))
                        if a.get("objectid"):
                            place[(p.lstrip("/").lower(), int(a["objectid"]))] = (a.get("transform", _IDENTITY), int(parent) if parent else None)
            refs = list(dict.fromkeys(refs))
            if not refs:
                refs = [e for e in model_entries if e != root_entry]
            for ref in refs:
                hit = next((e for e in entries
                            if e.replace("\\", "/").lower() == ref.lower()), None)
                if hit is None:
                    continue
                sub = z.read(hit)
                tm.obj_entry = hit
                if not tm.colorgroup and b"colorgroup" in sub:
                    cg = _RE_COLORGROUP.search(sub)
                    if cg:
                        tm.colorgroup = [c.decode() for c in _RE_COLOR.findall(cg.group(2))]
                for at, body in _objects(sub):
                    mesh = _parse_mesh_block(_attrs(at), body)
                    if mesh is None:
                        continue
                    mesh.component_transform, mesh.parent_id = place.get((ref.lower(), mesh.object_id), (None, None))
                    if mesh.object_id in extra:   # strength boxes, blockers: not part of the figure
                        tm.modifiers.append(mesh)
                    else:
                        tm.meshes.append(mesh)

        # Bambu filament palette ------------------------------------------
        cfg_name = next((e for e in entries
                         if e.lower().endswith("project_settings.config")), None)
        if cfg_name:
            tm.is_project = True
            try:
                cfg = json.loads(z.read(cfg_name).decode("utf-8"))
                fc = cfg.get("filament_colour") or cfg.get("filament_color") or []
                tm.filament_colour = list(fc)
            except Exception:  # noqa: BLE001
                pass

    return tm


# --------------------------------------------------------------------------
# writing
# --------------------------------------------------------------------------
def _write_zip(path: str | Path, entries: list[tuple[str, bytes]]):
    """Write entries in the given order.  [Content_Types].xml MUST be first --
    some consumers (and our own verifier) reject archives that bury it."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        import fastzip               # big entries squeezed on all cores (same content)
        fastzip.install()
    except ImportError:
        pass
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name, data in entries:
            z.writestr(name, data)


def _mesh_xml(vertices: np.ndarray, triangles: np.ndarray,
              face_attr: list[str] | None = None) -> str:
    """Serialise <mesh>.  face_attr[i] is extra attribute text for triangle i."""
    if len(triangles) > 100_000:      # machine-code writer, byte-identical (fast3mf.mesh_xml, 4x faster)
        try:
            import fast3mf
            return fast3mf.mesh_xml(vertices, triangles, face_attr)
        except ImportError:
            pass
    out = ["<mesh><vertices>"]
    # Fixed 6 decimals (1 nm), NOT "%.6g": six SIGNIFICANT digits keep only
    # 0.001 mm above 100 mm, which collapsed contour-split micro edges into
    # 14,090 degenerate triangles and 277 non-manifold edges when the family
    # v10 mesh was re-written in plate coordinates (2026-11-30, print_gate.py).
    vfmt = '<vertex x="%.6f" y="%.6f" z="%.6f"/>'
    out.append("".join(vfmt % (x, y, z) for x, y, z in vertices))
    out.append("</vertices><triangles>")
    if face_attr is None:
        out.append("".join('<triangle v1="%d" v2="%d" v3="%d"/>' % (a, b, c)
                           for a, b, c in triangles))
    else:
        out.append("".join(
            '<triangle v1="%d" v2="%d" v3="%d"%s/>' % (a, b, c, face_attr[i])
            for i, (a, b, c) in enumerate(triangles)))
    out.append("</triangles></mesh>")
    return "".join(out)


def write_colorgroup_3mf(path, vertices, triangles, face_index, palette_hex,
                         encoding: str = "colorgroup", name: str = "figurine"):
    """Bare 3MF: mesh + <build> in 3D/3dmodel.model.

    encoding="colorgroup"    -> <m:colorgroup> + per-triangle p1.  This is what
                                Bambu Studio actually renders.
    encoding="basematerials" -> <basematerials>.  Kept because it is what makes
                                separate-object-per-colour exports work, but it
                                shows NO colour in Bambu Studio; never ship it
                                as a colour deliverable.
    """
    vertices = np.asarray(vertices, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)

    if not palette_hex:  # plain, single-colour geometry: no colour resource
        model = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<model unit="millimeter" xml:lang="en-US" xmlns="{CORE_NS}">'
            "<resources>"
            f'<object id="2" type="model" name="{name}">'
            + _mesh_xml(vertices, triangles, None)
            + "</object></resources>"
            f'<build><item objectid="2" transform="{_IDENTITY}"/></build>'
            "</model>"
        )
        _write_zip(path, [
            ("[Content_Types].xml", CONTENT_TYPES.encode("utf-8")),
            ("_rels/.rels", ROOT_RELS.encode("utf-8")),
            ("3D/3dmodel.model", model.encode("utf-8")),
        ])
        return Path(path)

    face_index = np.asarray(face_index, dtype=np.int64)
    cols = [c if c.startswith("#") else "#" + c for c in palette_hex]
    cols = [c if len(c) == 9 else c + "FF" for c in cols]

    face_attr = [' p1="%d"' % i for i in face_index]

    if encoding == "colorgroup":
        res = ('<m:colorgroup id="1">'
               + "".join('<m:color color="%s"/>' % c for c in cols)
               + "</m:colorgroup>")
    elif encoding == "basematerials":
        res = ('<basematerials id="1">'
               + "".join('<base name="PLA-%d" displaycolor="%s"/>' % (i + 1, c)
                         for i, c in enumerate(cols))
               + "</basematerials>")
    else:
        raise ValueError(f"unknown encoding {encoding!r}")

    model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{CORE_NS}" xmlns:m="{MAT_NS}">'
        "<resources>"
        + res
        + f'<object id="2" type="model" pid="1" pindex="0" name="{name}">'
        + _mesh_xml(vertices, triangles, face_attr)
        + "</object>"
        "</resources>"
        f'<build><item objectid="2" transform="{_IDENTITY}"/></build>'
        "</model>"
    )
    _write_zip(path, [
        ("[Content_Types].xml", CONTENT_TYPES.encode("utf-8")),
        ("_rels/.rels", ROOT_RELS.encode("utf-8")),
        ("3D/3dmodel.model", model.encode("utf-8")),
    ])
    return Path(path)


def _project_settings(filament_hex: list[str], layer=None) -> str:
    n = len(filament_hex)
    cfg = {
        "filament_colour": [c.upper() if c.startswith("#") else "#" + c.upper()
                            for c in filament_hex],
        "filament_type": ["PLA"] * n,
        "filament_settings_id": [f"Generic PLA @slot{i+1}" for i in range(n)],
        "printer_settings_id": "",
        "print_settings_id": "",
        "version": "1.10.0.0",
        "from": "project",
    }
    if layer is not None:
        cfg["layer_height"] = f"{layer:g}"
        cfg["initial_layer_print_height"] = f"{layer:g}"
        cfg["different_settings_to_system"] = ["initial_layer_print_height;layer_height"]
    return json.dumps(cfg, indent=4)


def _model_settings(objects: list[tuple[int, str]]) -> str:
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', "<config>"]
    for oid, nm in objects:
        parts.append(f'  <object id="{oid}">')
        parts.append(f'    <metadata key="name" value="{nm}"/>')
        parts.append('    <metadata key="extruder" value="1"/>')
        parts.append(f'    <part id="{oid}" subtype="normal_part">')
        parts.append(f'      <metadata key="name" value="{nm}"/>')
        parts.append('      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        parts.append('      <mesh_stat edges_fixed="0" degenerate_facets="0" '
                     'facets_removed="0" facets_reversed="0" backwards_edges="0"/>')
        parts.append("    </part>")
        parts.append("  </object>")
    parts.append("</config>")
    return "\n".join(parts)


def write_bambu_project(path, objects, filament_hex: list[str],
                        offsets=None, name: str = "figurine", *, layer=None, pauses=()):
    """Write a real Bambu/Orca project.

    objects: list of (vertices, triangles, paint_codes) -- paint_codes is a list
             of per-triangle Bambu codes ("" means filament slot 1).
    offsets: optional list of (dx, dy) applied per object so multiple objects
             sit side by side on the plate instead of intersecting.

    The mesh goes into 3D/Objects/object_N.model and the <build> items stay in
    3D/3dmodel.model.  That separation is the whole point: split_painted_3mf.py
    swaps the mesh file and must not clobber the build section.
    """
    n_obj = len(objects)
    offsets = offsets or [(0.0, 0.0)] * n_obj

    obj_xml_parts = []
    comp_parts = []
    build_parts = []
    model_cfg = []

    for i, (verts, tris, paint) in enumerate(objects):
        oid = i + 1
        verts = np.asarray(verts, dtype=np.float64)
        tris = np.asarray(tris, dtype=np.int64)
        if paint is None:
            face_attr = None
        else:
            face_attr = [(' paint_color="%s"' % p) if p else "" for p in paint]
        nm = name if n_obj == 1 else f"{name}_{oid}"
        obj_xml_parts.append(
            f'<object id="{oid}" type="model" name="{nm}">'
            + _mesh_xml(verts, tris, face_attr)
            + "</object>"
        )
        comp_parts.append(
            f'<object id="{oid}" type="model"><components>'
            f'<component p:path="/3D/Objects/object_{oid}.model" objectid="{oid}"/>'
            f"</components></object>"
        )
        dx, dy = offsets[i]
        xf = f"1 0 0 0 1 0 0 0 1 {dx:.6g} {dy:.6g} 0"
        build_parts.append(f'<item objectid="{oid}" transform="{xf}" printable="1"/>')
        model_cfg.append((oid, nm))

    root_model = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{CORE_NS}" '
        f'xmlns:p="{PROD_NS}" xmlns:m="{MAT_NS}">'
        "<resources>" + "".join(comp_parts) + "</resources>"
        "<build>" + "".join(build_parts) + "</build>"
        "</model>"
    )

    entries = [
        ("[Content_Types].xml", CONTENT_TYPES.encode("utf-8")),
        ("_rels/.rels", ROOT_RELS.encode("utf-8")),
        ("3D/3dmodel.model", root_model.encode("utf-8")),
    ]
    obj_rels = ['<?xml version="1.0" encoding="UTF-8"?>',
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i in range(n_obj):
        obj_rels.append(
            f'<Relationship Target="/3D/Objects/object_{i+1}.model" '
            f'Id="rel-obj-{i+1}" Type="{REL_TYPE}"/>')
    obj_rels.append("</Relationships>")
    entries.append(("3D/_rels/3dmodel.model.rels", "".join(obj_rels).encode("utf-8")))

    for i, part in enumerate(obj_xml_parts):
        sub = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<model unit="millimeter" xml:lang="en-US" xmlns="{CORE_NS}" '
            f'xmlns:p="{PROD_NS}">'
            "<resources>" + part + "</resources><build/></model>"
        )
        entries.append((f"3D/Objects/object_{i+1}.model", sub.encode("utf-8")))

    entries.append(("Metadata/model_settings.config",
                    _model_settings(model_cfg).encode("utf-8")))
    entries.append(("Metadata/project_settings.config",
                    _project_settings(filament_hex, layer).encode("utf-8")))
    if pauses:
        layers = "".join(f'<layer top_z="{z:.6f}" type="1" extruder="{head}" color="" extra="" gcode="M600"/>'
                         for z, head in pauses)
        custom = ('<?xml version="1.0" encoding="UTF-8"?>'
                  '<custom_gcodes_per_layer><plate><plate_info id="1"/>'
                  + layers + '<mode value="MultiAsSingle"/></plate></custom_gcodes_per_layer>')
        entries.append(("Metadata/custom_gcode_per_layer.xml", custom.encode("utf-8")))

    _write_zip(path, entries)
    return Path(path)


def replace_object_mesh(src_project: Path, dest: Path, objects,
                        filament_hex: list[str] | None = None,
                        offsets=None, name: str = "part"):
    """Clone a Bambu project and swap in new geometry.

    Everything except the object model file, the build items, model_settings and
    (optionally) the filament palette is copied byte-for-byte from the source,
    so print profiles and plate settings survive.
    """
    src = read_3mf(src_project)
    if not src.is_project or src.obj_entry == src.build_entry:
        raise ValueError(
            f"{src_project} is a bare 3MF, not a Bambu project.\n"
            f"  Convert it first:\n"
            f"    python3 scripts/colorgroup_to_painted.py {src_project} "
            f"-o {Path(src_project).with_name(Path(src_project).stem + '_painted.3mf')}"
        )
    fil = filament_hex if filament_hex is not None else src.filament_colour
    out = write_bambu_project(dest, objects, fil, offsets=offsets, name=name)

    # carry over any auxiliary entries the source had (print profiles, etc.)
    keep = set()
    with zipfile.ZipFile(src_project) as z:
        written = {e for e in zipfile.ZipFile(out).namelist()}
        for e in z.namelist():
            if e in written or e.lower().endswith(".model"):
                continue
            if e.lower().endswith("model_settings.config"):
                continue
            keep.add(e)
        extra = [(e, z.read(e)) for e in sorted(keep)]
    if extra:
        with zipfile.ZipFile(out, "a", zipfile.ZIP_DEFLATED) as z:
            for nm_, data in extra:
                z.writestr(nm_, data)
    return out


# --------------------------------------------------------------------------
# OBJ / MTL
# --------------------------------------------------------------------------
def write_obj_mtl(obj_path, vertices, triangles, face_index, palette_hex,
                  name: str = "figurine"):
    """Write OBJ+MTL with one material per palette slot.

    Always produce this alongside the 3MF: OBJ+MTL gives the crispest
    face-colour import in Bambu Studio.
    """
    from _common import parse_hex

    obj_path = Path(obj_path)
    mtl_path = obj_path.with_suffix(".mtl")
    obj_path.parent.mkdir(parents=True, exist_ok=True)

    vertices = np.asarray(vertices, dtype=np.float64)
    triangles = np.asarray(triangles, dtype=np.int64)
    face_index = np.asarray(face_index, dtype=np.int64)

    with open(mtl_path, "w", encoding="utf-8") as f:
        for i, hx in enumerate(palette_hex):
            r, g, b = parse_hex(hx)
            f.write(f"newmtl slot{i+1}\n")
            f.write("Ka 0.000 0.000 0.000\n")
            f.write(f"Kd {r/255:.6f} {g/255:.6f} {b/255:.6f}\n")
            f.write("Ks 0.000 0.000 0.000\nd 1.0\nillum 1\n\n")

    with open(obj_path, "w", encoding="utf-8") as f:
        f.write(f"# {name}\nmtllib {mtl_path.name}\no {name}\n")
        for x, y, z in vertices:
            f.write("v %.6g %.6g %.6g\n" % (x, y, z))
        order = np.argsort(face_index, kind="stable")
        cur = -1
        for fi in order:
            slot = int(face_index[fi])
            if slot != cur:
                f.write(f"usemtl slot{slot+1}\n")
                cur = slot
            a, b, c = triangles[fi] + 1
            f.write("f %d %d %d\n" % (a, b, c))
    return obj_path, mtl_path
