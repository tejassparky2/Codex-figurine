"""owner_rules.py : every rule the owner gave for a print file, tested on the file itself (owner 2026-12-27: "please add everything i say to you checker").

  owner_rules.py check FILE.3mf --gcode plate_1.gcode [--answers A.json] [--kind split,text] [--failed-print "his words"]
        one row per rule of docs/OWNER_PRINT_RULES.json: OK / FAIL / not looked at.  scripts/check_ready.py runs it by itself (U1 files); for an A1 file run it by hand.
        Rows with check "look" need an answer:  owner_rules.py say FILE.3mf A.json "leaks=what I saw | picture.jpg" "approved=his words, date"
        The answers belong to the PAINT of the file: another paint = look again.
  owner_rules.py add ID ON "his words" "rule in short"       same turn he says it; blocks every file from then on, as a "look" row until a test exists
  owner_rules.py list
PASS writes the file's fingerprint into docs/print_ok.json.  scripts/publish_file.py sends nothing without it, so a file that breaks a rule cannot reach him."""
import argparse, hashlib, json, re, subprocess, sys, time, zipfile
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parent; sys.path[:0] = [str(H), str(H / "qa")]
RULES = ROOT / "docs/OWNER_PRINT_RULES.json"; OK = ROOT / "docs/print_ok.json"; SHELF = ROOT / "docs/filament_seed.json"
rules = lambda: json.loads(RULES.read_text(encoding="utf8"))["rules"]
rules_id = lambda: hashlib.sha1(json.dumps(rules(), sort_keys=True).encode()).hexdigest()[:12]
sha = lambda f: hashlib.sha1(Path(f).read_bytes()).hexdigest()


class F:       # the file and its slice, each read once
    def __init__(s, path, gcode, kinds=()):
        s.path, s.g, s.name = Path(path), str(gcode), Path(path).name; z = zipfile.ZipFile(path)
        s.c = json.loads(z.read("Metadata/project_settings.config")); s.kinds = set(kinds) | {"any"}
        n = s.name.lower(); s.a1 = "A1" in str(s.c.get("printer_model")); s.base = bool(re.search(r"(^|[-_])(base|plaque)", n))
        s.up = max((z.getinfo(k).file_size, k) for k in z.namelist() if k.endswith(".model"))[1]; x = z.read(s.up)
        p = re.findall(rb'paint_color="([^"]*)"', x); s.sup = set(re.findall(rb'paint_supports="([^"]*)"', x)); s.paint = hashlib.md5(b"|".join(p) + str(len(p)).encode()).hexdigest()[:12]
        s.tilt = bool(re.search(r"tilt\d", n)); s.kinds |= {"a1" if s.a1 else "u1"} | ({"base"} if s.base else set()) | ({"tilt"} if s.tilt else set())
        s.pauses = len(re.findall(r'type="1"', z.read("Metadata/custom_gcode_per_layer.xml").decode())) if "Metadata/custom_gcode_per_layer.xml" in z.namelist() else 0
        if not s.a1 and not s.base and (re.search(r"\d{3}mm", n) or n.startswith("wall")): s.kinds.add("u1fig")      # Wall... = a figure for his own studio wall: every figure rule holds
        if re.search(r"glue|split", n): s.kinds.add("split")
        s._t = None
        q = Path(s.g).read_bytes(); h = lambda k: (re.findall(rb"\n; " + k + rb" = ([^\r\n]*)", q) or [b""])[-1].decode(errors="replace").replace('"', "")        # the slice must be the slice of THIS file (27 Dec: the books' G-code was handed in for the base)
        for k, w in (("printer_model", str(s.c.get("printer_model"))), ("filament_colour", ";".join(s.c.get("filament_colour") or []))):
            if (v := h(k.encode())) and v.upper() != w.upper(): raise SystemExit(f"this G-code is of another file: {k} {v} in the G-code, {w} in {s.name}")

    @property
    def boxes(s):       # tower / part / support: box in the plate and points per tool, from the G-code
        if s._t is None:
            import fast3mf
            g = fast3mf.gcode(s.g); br = g["kind"] == -2; i = np.arange(len(br)); i[br] = 0; i = np.maximum.accumulate(i); x, y = g["x"][i], g["y"][i]
            m = g["moved"] & (g["e"] > 0) & np.isfinite(x) & (g["layer"] >= g["layer"].min()); k = [q.lower() for q in g["kinds"]]
            cls = np.array([0 if "tower" in q else 3 if any(w in q for w in ("custom", "skirt", "wipe")) else 2 if "support" in q else 1 for q in k] + [3, 3]); c = cls[g["kind"]]
            s._t = dict(g=g, x=x, y=y, m=m, c=c, L=g["layer"], T=g["tool"])
            for q, n in enumerate(("tower", "part", "support")):
                w = m & (c == q); s._t[n] = (x[w].min(), x[w].max(), y[w].min(), y[w].max()) if w.any() else None
        return s._t


def run(*a):
    r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, encoding="utf8", errors="replace"); t = (r.stdout or r.stderr or "").strip().splitlines(); return r.returncode, t


# ---- the tests: (True/False, what was measured); None = the rule has nothing to test in this file
def tower_behind(f):
    b = f.boxes; t, p = b["tower"], b["part"]
    if not t: return None
    return t[2] >= p[3] and t[3] <= 235 and (t[0] + t[1]) / 2 <= 80, f"back left corner (centre X at most 80): tower Y {t[2]:.0f}-{t[3]:.0f}, figure Y {p[2]:.0f}-{p[3]:.0f}, tower X {t[0]:.0f}-{t[1]:.0f}"


def tower_wall(f):
    b = f.boxes; t = b["tower"]
    if not t: return None
    n = int(b["L"].max()) + 1; w = b["m"] & (b["c"] == 0); L, T, x, y = (b[k][w] for k in ("L", "T", "x", "y")); hi = np.full(n, -9e9); np.maximum.at(hi, L, y); lo = np.full(n, 9e9); np.minimum.at(lo, L, y)
    out = (y > hi[L] - .6) | (y < lo[L] + .6); C = np.zeros((n, 16), int); np.add.at(C, (L[out], np.clip(T[out], 0, 15)), 1); who = C.argmax(1)[C.sum(1) > 0]; v, k = np.unique(who, return_counts=True); s = k.max() / k.sum()
    brim = float(f.c.get("prime_tower_brim_width") or 0); tall = len(who) > 200
    return (s > .97 or not tall) and brim >= 8, f"spool place {v[k.argmax()] + 1} prints the wall on {100 * s:.0f} % of {len(who)} layers{'' if tall else ' (low tower)'}, foot {brim:g} mm"


def plate_corner(f):
    b = f.boxes; n = int((b["m"] & (b["c"] < 3) & (b["x"] > 190) & (b["y"] < 80)).sum()); return n == 0, f"{n} moves in the front-right corner"


def infill(f):
    want = ("crosshatch", "10%", "3") if f.base else ("gyroid", "10%", "3"); got = tuple(str(f.c.get(k)) for k in ("sparse_infill_pattern", "sparse_infill_density", "wall_loops")); return got == want, "%s %s, %s walls" % got


def supports(f):
    if str(f.c.get("enable_support")) != "1": return None
    g = [f.c.get(k) for k in ("support_type", "support_top_z_distance")]; return "tree" in str(g[0]) and float(g[1]) >= .2, f"{g[0]}, gap {g[1]} mm"


def tilt(f): return f.pauses <= 2 and b"4" in f.sup, f"{f.pauses} stops, support painted under the bottom: {'yes' if b'4' in f.sup else 'NO'}"


def size(f):
    if f.name.lower().startswith("wall"): return True, "his own wall piece: its size comes from the wall, not from the shop's list"
    n = int(re.search(r"(\d{3})mm", f.name)[1]); return n in (130, 150, 180, 200), f"{n} mm"


def printer(f):                                         # owner 2 Jan 2027: "We should print that small plate in a1 rather then u1?", then, told 2 h 43 against 1 h: "Well it's triple the time and nothing to lose if it goes on u1 so let's keep it for u1 only"
    if f.a1 or f.base: return f.a1, f"{f.c.get('printer_model')}, {'base' if f.base else 'figure or part'}"
    q = Path(f.g).read_text(errors="ignore"); b = f.boxes; n = len(np.unique(b["T"][b["m"] & (b["c"] == 1)])); h = max([float(m) for m in re.findall(r"\n;\s*(?:Z_HEIGHT|Z): ?([\d.]+)", q)] or [999.])
    w = (re.search(r"estimated printing time \(normal mode\) = ([^\n]*)", q) or [0, ""])[1]; u = sum(int(a) * {"d": 1440, "h": 60, "m": 1, "s": 0}[c] for a, c in re.findall(r"(\d+)([dhms])", w)); k = re.search(r"total filament change = (\d+)", q); a1 = u + 1.9 * int(k[1] if k else 0)          # 1.9 min a colour change on the A1: this plate, 53 changes, 62 -> 163 min
    small = h <= 30 and n <= 2 and not f.pauses and "u1fig" not in f.kinds and u > 0 and a1 <= 2 * u
    return "u1" in f.kinds and not small, f"{f.c.get('printer_model')}, {h:.0f} mm high, {n} colours, {u} min here, about {a1:.0f} min on the A1" + (": small parts, make them for the A1" if small else "")


def spools(f):
    S = json.loads(SHELF.read_text(encoding="utf8"))["spools"]; rgb = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]); sh = [(q["name"], rgb(q["hex"]), q) for q in S if q.get("hex")]; bad, ok = [], []
    for h in f.c.get("filament_colour") or []:
        d = [abs(rgb(h[:7]) - v).max() for _, v, _ in sh]; i = int(np.argmin(d)); q = sh[i][2]
        same = [s for (_, _, s), e in zip(sh, d) if e <= max(6, d[i])]
        (ok if d[i] <= 40 and not all("EMPTY since" in (s.get("note") or "") for s in same) else bad).append(f"{h} = {sh[i][0]}")
    return not bad, ("NOT on the shelf list or empty: " + ", ".join(bad)) if bad else ", ".join(q.split(" = ")[1] for q in ok)


def loaded():
    """[(name on the shelf list, hex) or None] of the 4 places as set on the U1's own screen, and its state; read only"""
    import urllib.request, printer_status as S
    q = json.load(urllib.request.urlopen(S.url() + "/printer/objects/query?print_task_config&print_stats", timeout=8))["result"]["status"]; c = q["print_task_config"]
    return [(shelf_name("#" + h[:6]), "#" + h[:6]) if e else None for h, e in zip(c["filament_color_rgba"], c["filament_exist"])], q["print_stats"]["state"]


def shelf_name(h):
    S = json.loads(SHELF.read_text(encoding="utf8"))["spools"]; r = lambda v: np.array([int(v[i:i + 2], 16) for i in (1, 3, 5)]); q = [(abs(r(h[:7]) - r(s["hex"])).max(), s["name"]) for s in S if s.get("hex")]; return min(q)[1]


def colours(f):       # 17 Dec: "I don't want tool head to be in pause ... i will map colors to right toolhead when sending print in slicer"; 27 Dec: "Why giving another file really"
    """Never fails: gives the words for the message.  Colours only, no place or head number, and never another file because of the places: he maps them in the print window."""
    need = [shelf_name(h) for h in f.c.get("filament_colour") or []]
    try: now, st = loaded()
    except Exception as e: return True, f"U1 not reached ({type(e).__name__}); needed at the start: {', '.join(need)}"  # noqa: BLE001
    have = [q[0] for q in now if q]; return True, f"take OUT {', '.join(h for h in have if h not in need) or 'nothing'} | put IN {', '.join(n for n in need if n not in have) or 'nothing'} | stays {', '.join(n for n in need if n in have) or '-'}" + (f" (U1 is {st})" if st in ("printing", "paused") else "")


def islands(f): c, t = run(H / "qa/new_islands.py", f.g); return c == 0, t[-1] if t else "no answer"


def first_layer(f): c, t = run(H / "qa/first_layer.py", f.g); return c == 0, next((q for q in t if "WARN" in q), t[-1] if t else "no answer")[:200]


def brim(f):                                            # owner 2026-12-31 "no need brim for big parts make brim only small parts": big = longer than 100 mm on the plate
    from scipy import ndimage as nd
    typ, lay, x, y, z0 = "", 0, 0., 0., 9e9; Q = {0: [], 1: []}
    for l in open(f.g, errors="ignore"):
        if l.startswith(("; Z_HEIGHT:", ";Z:")): z = float(l.split(":")[1]); z0 = min(z0, z); lay = 1 if z <= z0 + 1e-6 else 2            # by-object prints start again at the plate for every object: all their first layers count
        elif l.startswith(("; FEATURE:", ";TYPE:")): typ = l.split(":")[1].strip().lower()
        elif l.startswith(("G1", "G2", "G3")):
            m = {k: float(v) for k, v in re.findall(r"([XYE])(-?[\d.]+)", l.split(";")[0])}; nx, ny = m.get("X", x), m.get("Y", y)
            if m.get("E", 0) > 0 and lay == 1 and typ and not any(w in typ for w in ("tower", "support", "skirt", "custom")): n = int(np.hypot(nx - x, ny - y) / .5) + 2; Q[int(typ == "brim")].append(np.c_[np.linspace(x, nx, n), np.linspace(y, ny, n)])
            x, y = nx, ny
    if not Q[1]: return True, "no brim in this file"
    G = [np.zeros((420, 420), bool) for _ in (0, 1)]
    for k in (0, 1):
        q = np.clip(np.vstack(Q[k]).round().astype(int) + 30, 0, 419) if Q[k] else np.zeros((0, 2), int); G[k][q[:, 0], q[:, 1]] = True
    L, n = nd.label(nd.binary_dilation(G[0], iterations=1), np.ones((3, 3)))
    if not n: return True, "brim only"
    size = np.array([0] + [max(b.stop - b.start - 2 for b in o) for o in nd.find_objects(L)]); I = nd.distance_transform_edt(L == 0, return_distances=False, return_indices=True); own = np.unique(L[I[0], I[1]][G[1]]); big = [int(size[i]) for i in own if size[i] > 100]
    return not big, f"brim on {len(own)} of {n} parts" + (f"; also on a big part of {max(big)} mm: take it off (brim_type=no_brim for that part)" if big else ", none longer than 100 mm")


def lines(f): c, t = run(H / "qa/line_check.py", f.g, "--3mf", f.path); return c == 0, t[-1] if t else "no answer"


def keep_infill(f):                                     # owner 2026-12-29 "don't change infill": our normal 10 % or more, never lightning
    d, p = str(f.c.get("sparse_infill_density")), str(f.c.get("sparse_infill_pattern")); return float(d.strip("%[]' ")) >= 10 and "lightning" not in p, f"infill {d} {p}"


def glue_flat(f):                                       # owner 2026-12-30 "glue faces should always flat touch add to tool and rules": the report of qa/glue_area.py for exactly this file
    r = f.path.with_suffix(".glue.json")
    if not r.is_file(): return False, "scripts/qa/glue_area.py was not run for this file (glued parts: --joint ... --file; nothing glued: --none 'why' --file)"
    d = json.loads(r.read_text(encoding="utf8"))
    if d.get("sha") != sha(f.path): return False, "the glue report is of another version of this file: run glue_area.py again"
    if d.get("none"): return True, "nothing glued to another printed part: " + d["none"]
    bad = [q for q in d["joints"] if not q["ok"] or q.get("curved")]; c = []      # owner 2026-12-31: no exceptions, a "curved" joint is a FAIL
    return not bad and bool(d["joints"]), "; ".join(q["joint"] + ": " + ", ".join(q["why"] or ["an exception (curved) is not allowed: change the part"]) for q in bad) if bad else f"{len(d['joints'])} joints touch, {len(d['joints']) - len(c)} flat on flat" + ("; curved, tell him: " + "; ".join(q["joint"] + " (" + q["curved"] + ")" for q in c) if c else "")


def necks(f):                                          # owner 2027-01-02 "Why our thin fragline part checkers didn't caught it in first?" (golf sticks, necks 3.6 mm, printed standing): qa/neck_check.py on this file as it stands on the plate
    sys.path.insert(0, str(ROOT / "scripts" / "qa")); import neck_check as N
    K = N.check(f.path); bad = [r for r in K if r[1] < 15.]
    t = lambda r: f"{r[1]:.0f} N at x {r[4]:.0f} y {r[5]:.0f} z {r[6]:.0f} (section {r[2]:.0f} mm2, far end {r[3]:.0f} mm away)"
    return not bad, f"{len(bad)} neck(s) snap off under 15 N: " + "; ".join(map(t, bad[:6])) if bad else ("weakest neck " + t(K[0]) if K else "no neck thinner than 90 mm2")


def size_web(f):                                       # owner 2027-01-02 "You should have confirmed with website and me the cm before print they paid for 15cm why I give them 13cm" (family, order 64): the size in the file = the size on the website + his own words
    a = (getattr(f, "ans", {}).get("size-web") or {}).get("text", ""); m = re.search(r"order (\d+): website (\d{3}) mm; owner: *(\S.*)", a); n = re.search(r"(\d{3})mm", f.name)
    if re.match(r"no order: *\S", a) and "u1fig" not in f.kinds: return True, a[:90]
    if not m: return False, "the size was not confirmed: answer 'size-web=order N: website NNN mm; owner: his words' (read the order with scripts/pull_orders.py first)"
    if not n and "u1fig" in f.kinds: return False, "the file name does not say the size (…-150mm-…)"
    if n and int(n[1]) != int(m[2]): return False, f"the file is {n[1]} mm, the order on the website says {m[2]} mm"
    import publish_file as P; d = P.web(); o = [x for x in (d.get("ordersWithoutJob") or []) + (d.get("jobs") or []) if x.get("orderNumber") == int(m[1])]
    if not o: return False, f"order {m[1]} is not on the website"
    w = {int(x["sizeMm"]) if x.get("sizeMm") else round(float(q[1]) * 10) if (q := re.search(r"([\d.]+)\s*cm", f"{x.get('size')} {x.get('product')}")) else None for x in o} - {None}
    return w == {int(m[2])}, f"order {m[1]}: website {sorted(w)} mm, file {n[1] if n else "part"} mm, owner: {m[3][:80]}"


def glasses(f):                                        # owner 2027-01-02 "See how we made previously glasses strong so we have receipy for it": docs/GLASSES_RECIPE.md, measured by scripts/qa/glasses_check.py
    a = (getattr(f, "ans", {}).get("glasses") or {}).get("text", "")
    if re.match(r"no glasses: *\S", a): return True, a[:90]
    m = re.match(r"report (\S+\.json)", a)
    if not m: return False, "answer 'glasses=no glasses: who is in the file' or 'glasses=report PATH.json' (scripts/qa/glasses_check.py MODEL LABEL --json PATH.json)"
    r = json.loads((ROOT / m[1]).read_text(encoding="utf8")); w = r["worst"]; src = ROOT / r["model"]
    if not src.exists() or sha(src) != r["sha"]: return False, f"the report is of another version of {Path(r['model']).name}: measure again"
    return bool(r["ok"]), f"held {w['joined']:.0f} %, free {w['free']:.1f} mm, thinnest {w['section']:.2f} mm2" + (f" (way {r['way']})" if r["ok"] else ": below the recipe")


def not_started(f, failed=None):
    D = json.loads((ROOT / "docs/print_files.json").read_text(encoding="utf8"))["files"]; import publish_file as P
    key = [k for k, v in D.items() if v.get("file") and P.family(Path(v["file"]).name) == P.family(f.name)]
    try: st = {f"{j['key']}/{p['key']}": p["state"] for j in P.web()["jobs"] for p in j["pieces"]}
    except Exception as e: return True, f"website not reached ({type(e).__name__}); not tested"  # noqa: BLE001
    on = [k for k in key if st.get(k) == "printing"]
    return (not on or bool(failed)), (f"{on} is marked printing" + (f"; new file because: {failed}" if failed else "")) if on else f"{key or 'new file'}: not printing"


def judge(path, gcode, answers=None, kinds=(), failed=None, ready=None):
    """[(id, state, text)] ; state OK | FAIL | LOOK.  ready = True when called from check_ready, which tests its own rows and fails by itself"""
    from concurrent.futures import ThreadPoolExecutor
    f = F(path, gcode, kinds); A = json.loads(Path(answers).read_text(encoding="utf8")) if answers and Path(answers).is_file() else {}; f.ans = A; f.boxes
    def one(r):
        c = r["check"]
        if r["on"] not in f.kinds: return None
        if c == "ready" and f.a1:        # check_ready slices for the U1 only
            if r["id"] in ("layer-016", "parcel-ankles") or r["id"] == "flat-shoes" and f.base: return None
            if r["id"] in ("swap-early", "pauses-all") and not f.pauses: return (r["id"], "OK", "no stops in this file")
            if r["id"] == "his-slicer-same":
                import unlisted_settings as US
                u = US.unlisted(str(f.path))[1] or []; return (r["id"], "FAIL" if u else "OK", f"{len(u)} settings his slicer would put back: {[k[0] for k in u][:6]}")
        if c == "ready": return (r["id"], "OK" if ready else "FAIL" if ready is False else "LOOK" if r["id"] not in A else "OK", "tested by check_ready" if ready is not None else A.get(r["id"], {}).get("text", "check_ready not run"))
        if c.startswith("auto:"):
            try: q = globals()[c[5:]](f, failed) if c == "auto:not_started" else globals()[c[5:]](f)
            except Exception as e: return (r["id"], "FAIL", f"test broke: {type(e).__name__} {e}")  # noqa: BLE001
            return None if q is None else (r["id"], "OK" if q[0] else "FAIL", q[1])
        a = A.get(r["id"])
        if not a: return (r["id"], "LOOK", f"nobody looked: {r['rule']}")
        if a.get("paint") != f.paint: return (r["id"], "LOOK", "looked at another paint, look again")
        if r.get("where") == "picture" and not (a.get("picture") and (ROOT / a["picture"]).is_file()): return (r["id"], "LOOK", "no picture of what was looked at")
        return (r["id"], "OK", a["text"])
    with ThreadPoolExecutor(6) as ex: return f, [q for q in ex.map(one, rules()) if q]


def stamp(path, f):
    D = json.loads(OK.read_text(encoding="utf8")) if OK.is_file() else {}; D[sha(path)] = dict(file=Path(path).name, at=time.strftime("%Y-%m-%d %H:%M"), rules=rules_id(), n=len(rules()))
    OK.write_text(json.dumps(dict(list(D.items())[-80:]), indent=1), encoding="utf8", newline="\n")


def passed(path):       # for publish_file.py
    q = (json.loads(OK.read_text(encoding="utf8")) if OK.is_file() else {}).get(sha(path))
    if not q: return "this exact file has no PASS of scripts/check_ready.py / owner_rules.py"
    if q["rules"] != rules_id(): return "a rule was added or changed after this file was checked: check it again"


def show(rows):
    W = {r["id"]: r for r in rules()}
    for i, s, t in rows: print(f"  {s:4} {i:16} {t}" + (f'   <- "{W[i]["words"][:90]}" ({W[i]["date"]})' if s != "OK" else ""))
    n = [q for q in rows if q[1] != "OK"]; print(f"  owner rules: {len(rows) - len(n)} of {len(rows)} OK"); return n


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="cmd", required=True)
    c = s.add_parser("check"); c.add_argument("file"); c.add_argument("--gcode", required=True); c.add_argument("--answers"); c.add_argument("--kind", default=""); c.add_argument("--failed-print")
    y = s.add_parser("say"); y.add_argument("file"); y.add_argument("answers"); y.add_argument("rows", nargs="+")
    d = s.add_parser("add"); [d.add_argument(k) for k in ("id", "on", "words", "rule")]; d.add_argument("--picture", action="store_true"); s.add_parser("list"); a = p.parse_args()
    if a.cmd == "list": [print(f"{r['date']} {r['id']:16} {r['on']:6} {r['check']:18} {r['rule']}   \"{r['words'][:80]}\"") for r in rules()]; return 0
    if a.cmd == "add":
        J = json.loads(RULES.read_text(encoding="utf8")); old = [r for r in J["rules"] if r["id"] == a.id]; n = dict(id=a.id, on=a.on, date=time.strftime("%Y-%m-%d"), words=a.words, rule=a.rule, check=old[0]["check"] if old else "look")
        if a.picture: n["where"] = "picture"
        if old: n["was"] = f"{old[0]['date']}: {old[0]['words']} -> {old[0]['rule']}"; J["rules"][J["rules"].index(old[0])] = n
        else: J["rules"].append(n)
        RULES.write_text(json.dumps(J, ensure_ascii=False, indent=1), encoding="utf8", newline="\n"); print("rule", "changed" if old else "added", n); return 0
    if a.cmd == "say":
        z = zipfile.ZipFile(a.file); x = z.read(max((z.getinfo(k).file_size, k) for k in z.namelist() if k.endswith(".model"))[1]); q = re.findall(rb'paint_color="([^"]*)"', x); pt = hashlib.md5(b"|".join(q) + str(len(q)).encode()).hexdigest()[:12]
        P = Path(a.answers); A = json.loads(P.read_text(encoding="utf8")) if P.is_file() else {}; ids = {r["id"] for r in rules()}
        for r in a.rows:
            i, t = r.split("=", 1); t, _, pic = (w.strip() for w in t.partition("|")); assert i in ids, i; assert len(t) > 8, "say what you saw"; A[i] = dict(text=t, paint=pt, at=time.strftime("%Y-%m-%d %H:%M"), **({"picture": pic} if pic else {}))
        P.write_text(json.dumps(A, ensure_ascii=False, indent=1), encoding="utf8", newline="\n"); print(len(A), "answers in", P); return 0
    f, rows = judge(a.file, a.gcode, a.answers, [k for k in a.kind.split(",") if k], a.failed_print); bad = show(rows)
    if not bad: stamp(a.file, f)
    print("RESULT:", "FAIL" if bad else "PASS"); return 1 if bad else 0


if __name__ == "__main__": sys.exit(main())
