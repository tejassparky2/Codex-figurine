"""clean_printed.py [--jobs a,b,..] [--delete LIST.json --yes] : free the disk from PRINTED jobs (owner 2026-12-23: "we don't do any ml training ... delete all already printed models but keep all tools lessons and things we need for future models").
Without --delete it only WRITES a list (projects/_cleanup/printed_<date>.json + .txt) and prints the sizes.  --delete removes exactly the files of that list (size must still match), then drops the packed arrays nobody uses any more.
Goes: working meshes, packed meshes, slices, old print files.   Stays: scripts, notes, pictures, art, customer input, Tripo originals (.glb, paid), the newest print file of every piece (reprint), and every file a tool or test names."""
import argparse, collections, json, os, re, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[1]; os.chdir(R)
PRINTED = "martial_girl_kick beach_couple_wave saint_serpent_throne birthday_dad_three_men couple_bust_glasses_saree couple_green_saree pet_kylo_poodle anime_elf_staff football_dad_son seated_sweatshirt_mala teal_shirt_bust white_tee_jeans family_70th_birthday camera_man_150 couple_army_doctor couple_gown_sherwani family_portrait_compare krishna scarf_lady_labrador family_four_heart couple_hug_brown_blue coder_six_arms_order55 saint_naga_order52 krishna_flute_seated clock_aeternum_quote".split()
HEAVY = {".npz", ".npy", ".gcode", ".3mf", ".stl", ".obj", ".ply", ".blend", ".blend1", ".model", ".bak", ".pack", ".pkl", ".bin", ".zip"}
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--jobs"); ap.add_argument("--delete"); ap.add_argument("--yes", action="store_true"); a = ap.parse_args()
norm = lambda s: re.sub(r"/+", "/", str(s).replace("\\", "/")); store = Path("projects/.npzstore")


def hashes(p):
    try: return {k["h"] for k in json.loads(Path(p).read_text(encoding="utf-8")).get("keys", []) if "h" in k}
    except Exception: return set()


def obj(h): return store / h[:2] / f"{h}.npz"


if a.delete:
    if not a.yes: sys.exit("only with --yes, and only after the owner said yes to this list")
    L = json.loads(Path(a.delete).read_text(encoding="utf-8")); n = b = 0; skip = []; gone = set()
    for x in L["files"]:
        p = Path(x["p"])
        if not p.is_file(): continue
        if p.stat().st_size != x["s"]: skip.append(x["p"]); continue
        if p.name.endswith(".packed.json"): gone |= hashes(p)
        p.unlink(); n += 1; b += x["s"]
    used = set(); [used.update(hashes(q)) for q in Path("projects").rglob("*.packed.json")]
    for h in gone - used:
        if obj(h).is_file(): b += obj(h).stat().st_size; obj(h).unlink(); n += 1
    print(f"deleted {n} files, {b / 2**30:.1f} GB; left alone because they changed since the list: {len(skip)}", skip[:5]); sys.exit()

jobs = a.jobs.split(",") if a.jobs else PRINTED; ref = set(); src = [p for r in ("scripts", "pipeline", ".claude", "docs", "skills") if Path(r).is_dir() for p in Path(r).rglob("*") if p.suffix in (".py", ".sh", ".json", ".yaml", ".yml", ".ps1") and p.is_file() and p.stat().st_size < 3e7]
src += [p for p in Path("projects").glob("*/JOB.yaml")] + [p for j in Path("projects").iterdir() if j.is_dir() and j.name not in jobs and j.name != ".npzstore" for e in ("*.py", "*.sh") for p in j.rglob(e)]
for p in src:
    t = p.read_text(encoding="utf-8", errors="ignore")
    for m in re.findall(r"projects[/\\]+[^\s\"'`<>|*?,;)\]]+", t): ref.add(norm(m).rstrip(".:"))
listed = {v["file"] for v in json.loads(Path("docs/print_files.json").read_text(encoding="utf-8"))["files"].values() if isinstance(v, dict) and v.get("file")} if "files" in json.loads(Path("docs/print_files.json").read_text(encoding="utf-8")) else set(re.findall(r'"file": "([^"]+)"', Path("docs/print_files.json").read_text(encoding="utf-8")))
files, keep, per = [], collections.Counter(), {}
for j in jobs:
    d = Path("projects") / j; S = collections.Counter()
    if not d.is_dir(): continue
    ver, newest = {}, set()                                        # the newest version of every piece stays, printed or not (2026-12-28: lady v10 and his own painted coder file were on the list)
    for p in d.rglob("*READY*.3mf"): m = re.match(r"(.*READY)-v(\d+)", p.name); k = m.group(1) if m else p.name; ver[k] = max(ver.get(k, (0, 0, "")), (int(m.group(2)) if m else 0, p.stat().st_mtime, norm(p)))
    newest = {x[2] for x in ver.values()}
    for p in d.rglob("*"):
        if not p.is_file(): continue
        n = norm(p); s = p.stat().st_size; packed = n.endswith(".packed.json"); ext = p.suffix.lower()
        if not packed and ext not in HEAVY: S["stay"] += s; continue
        base = n[:-len(".packed.json")] if packed else n
        if n in listed or base in ref or any(base.startswith(r + "/") for r in ref if r.count("/") >= 3 and not Path(r).suffix and Path(r).is_dir()): keep["named by a tool or the print list"] += s; S["stay"] += s; continue
        if ext == ".3mf" and (p.parent.name.startswith("print_ready") or (s < 6e6 and (p.name.endswith("-A1.3mf") or "READY" in p.name.upper())) or "owner_painted" in n.lower().replace("-", "_") or n in newest): keep["last print files"] += s; S["stay"] += s; continue     # small glued parts and bases too (2026-12-23: 69 of them were still on the first list)
        files.append({"p": n, "s": s}); S["go"] += s
        if packed: S["packed"] += 1
    per[j] = S
go = {x["p"] for x in files}; use_go, use_stay = set(), set()
for q in Path("projects").rglob("*.packed.json"): (use_go if norm(q) in go else use_stay).update(hashes(q))
free = sum(obj(h).stat().st_size for h in use_go - use_stay if obj(h).is_file()); tot = sum(x["s"] for x in files); out = Path("projects/_cleanup"); out.mkdir(exist_ok=True); st = time.strftime("%Y-%m-%d_%H%M")
(out / f"printed_{st}.json").write_text(json.dumps({"jobs": jobs, "files": files}), encoding="utf-8"); (out / f"printed_{st}.txt").write_text("\n".join(f"{x['s'] / 2**20:8.1f} MB  {x['p']}" for x in sorted(files, key=lambda x: -x["s"])), encoding="utf-8")
for j, S in sorted(per.items(), key=lambda q: -q[1]["go"]): print(f"{j:28s} goes {S['go'] / 2**30:6.2f} GB (+ {S['packed']} packed meshes)   stays {S['stay'] / 2**30:5.2f} GB")
print(f"\n{len(files)} files, {tot / 2**30:.1f} GB on disk + {free / 2**30:.1f} GB of packed meshes = {(tot + free) / 2**30:.1f} GB; kept: {({k: round(v / 2**30, 2) for k, v in keep.items()})}\nlist: {out / f'printed_{st}.txt'}")
