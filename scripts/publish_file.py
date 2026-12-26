"""publish_file.py : keep the website and docs/print_files.json on the NEWEST sent file (owner 2026-12-18: "Always replace with latest new files in website").

  publish_file.py set KEY FILE --printer U1|A1 [--hours H] [--grams '{"Black": 12.3}'] [--pauses '[{"h":9.21,"out":"Orange","in":"Pure White","layer":470}]'] [--name Bride]
        one step: print_files.json -> FILE, website piece -> ready + fileKey + hours/grams/pauses.  Run it every time a file is SENT.
  publish_file.py link JOB "Name" --order N --size MM
        a NEW website order gets its job (once, before the first `set`): the order number brings text, dates and pictures with it.
  publish_file.py mark KEY printing|printed
        only when the OWNER said so in chat (owner 2026-12-19); same path as his admin tap (grams + printer hours booked).
  publish_file.py check
        every link: the file exists, no newer print file sits next to it (a v2 that never got linked), every website 'ready' piece
        has a file, every linked key is on the website.  Exit 1 on any problem.
The key and address of the website list stay in the user folder (.config/yours3d/print-queue.env), never in the repo."""
import argparse, json, os, re, shutil, sys, time, zipfile, urllib.request as U
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); ROOT = Path(__file__).resolve().parents[1]; LIST = ROOT / "docs" / "print_files.json"; PRINT_NOW = Path.home() / "Desktop/PRINT NOW"


def env():
    p = Path.home() / ".config" / "yours3d" / "print-queue.env"; e = dict(os.environ)
    if p.is_file():
        for ln in p.read_text().splitlines():
            if "=" in ln and not ln.strip().startswith("#"): k, v = ln.split("=", 1); e.setdefault(k.strip().removeprefix("export "), v.strip().strip('"'))
    return e["PRINT_QUEUE_URL"], {"Authorization": "Bearer " + e["PRINT_QUEUE_KEY"], "User-Agent": "print-queue-client", "Content-Type": "application/json"}


def web(data=None):
    url, h = env(); r = U.Request(url, data=None if data is None else json.dumps(data).encode(), headers=h, method="GET" if data is None else "POST")
    return json.load(U.urlopen(r, timeout=40))


def family(name):        # "CoupleBust-Bride-v2-130mm-U1-upright-READY.3mf" -> "couplebust-bride-130mm-u1-upright-ready"
    s = re.sub(r"\.3mf$", "", name.lower()); s = re.sub(r"[-_](v\d+|r\d+[a-z]?|new|final|fixed|old|hold)(?=[-_]|$)", "", s); return s


def check():
    d = json.load(open(LIST, encoding="utf8"))["files"]; bad = []
    for k, v in d.items():
        f = v.get("file")
        if not f: continue
        p = ROOT / f
        if not p.is_file(): bad.append(f"{k}: file missing {f}"); continue
        for q in p.parent.glob("*.3mf"):
            if q != p and family(q.name) == family(p.name) and q.stat().st_mtime > p.stat().st_mtime + 60: bad.append(f"{k}: NEWER file next to it, not linked: {q.name} (linked {p.name})")
    try:
        jobs = web()["jobs"]; on = set()
        for j in jobs:
            for pc in j["pieces"]:
                key = f"{j['key']}/{pc['key']}"; on.add(key)
                if pc["state"] == "ready" and not (d.get(key) or {}).get("file"): bad.append(f"{key}: website says ready but no file is linked")
                if pc.get("fileKey") and pc["fileKey"] != key and pc["fileKey"] not in d: bad.append(f"{key}: website fileKey {pc['fileKey']} is not in the list")
        for k, v in d.items():
            if v.get("file") and k not in on: print(f"info {k}: linked, but the website has no such piece (order not on the list)")
    except Exception as e:  # noqa: BLE001
        bad.append(f"website not reached: {e}")
    for b in bad: print("PROBLEM", b)
    print("OK: every link is the newest file" if not bad else f"{len(bad)} problem(s)"); return 1 if bad else 0


# printName = the 3MF object name the U1 starts its file name with ("f4-boy_PLA_7h16m.gcode" -> "f4-boy"); the website
# matches the printer's own start/pause/finish events to the piece by it (website session, 2026-12-18).
PRINTNAME_LIVE = True       # website field live 2026-12-18 22:20 (website commit 74ec40d)


def print_name(path):
    try:
        t = zipfile.ZipFile(path).read("Metadata/model_settings.config").decode(errors="ignore")
        m = re.search(r'<object[^>]*>\s*<metadata key="name" value="([^"]+)"', t)
        n = m and m.group(1)
        return n if n and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", n) else None
    except Exception:  # noqa: BLE001
        return None


def save_list(D):
    """write beside, then swap: a crash or a second session never leaves half a list; a short lock (virus scanner, editor) is waited out (2026-12-22)"""
    t = LIST.with_suffix(".tmp"); t.write_text(json.dumps(D, indent=1, ensure_ascii=False), encoding="utf8", newline="\n")
    for k in range(8):
        try: os.replace(t, LIST); return
        except PermissionError: time.sleep(.4)
    raise SystemExit(f"{LIST} is locked by another program: nothing was published, run it again")


def pause_guard(path, pauses, none_ok):
    """the website's pauses ring the owner's alarm: they must be the ones in the file (2026-12-22: leaving --pauses out used to wipe them silently)"""
    from check_ready import file_pauses
    n = len(file_pauses(path)); m = len(pauses or [])
    if n != m and not (none_ok and not m): raise SystemExit(f"NOT PUBLISHED: the file stops {n} time(s), --pauses lists {m}. Give every pause (h, out, in, layer from check_ready), or his alarm stays silent.")
    for q in pauses or []:
        if not all(q.get(k) for k in ("h", "out", "in", "layer")): raise SystemExit(f"NOT PUBLISHED: pause {q} needs h, out, in and layer")
    if [q["h"] for q in pauses or []] != sorted(q["h"] for q in pauses or []): raise SystemExit("NOT PUBLISHED: the pauses are not in time order")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("set"); p.add_argument("key"); p.add_argument("file"); p.add_argument("--printer", required=True); p.add_argument("--hours", type=float); p.add_argument("--grams"); p.add_argument("--pauses"); p.add_argument("--name"); p.add_argument("--no-pauses-known", action="store_true", help="the file has pauses but their times are not known yet: publish without an alarm")
    m = s.add_parser("mark", help="set a piece printing/printed ON THE OWNER'S OWN WORD (ownerSaid; website commit 76ea4b6)"); m.add_argument("key"); m.add_argument("state", choices=["printing", "printed"])
    n = s.add_parser("link", help="give a new website order its job"); n.add_argument("key"); n.add_argument("name"); n.add_argument("--order", type=int, required=True); n.add_argument("--size", type=int, required=True)
    s.add_parser("check"); a = a.parse_args()
    if a.cmd == "check": return check()
    if a.cmd == "link":
        w = web(); old = [j for j in w["jobs"] if j["key"] == a.key or j.get("orderNumber") == a.order]
        if old: print(f"already there: {[(j['key'], j.get('orderNumber')) for j in old]}"); return 0 if any(j["key"] == a.key and j.get("orderNumber") == a.order for j in old) else 1
        if a.order not in [o["orderNumber"] for o in w.get("ordersWithoutJob") or []]: raise SystemExit(f"order {a.order} is not waiting for a job on the website")
        web({"jobs": [{"key": a.key, "name": a.name, "orderNumber": a.order, "sizeMm": a.size}]}); j = [j for j in web()["jobs"] if j["key"] == a.key]
        print("linked:", {k: j[0].get(k) for k in ("key", "name", "orderNumber", "sizeMm", "shipBy", "needBy")} if j else "NOT FOUND on the website"); return 0 if j else 1
    if a.cmd == "mark":
        job, piece = a.key.split("/", 1); r = web({"jobs": [{"key": job, "pieces": [{"key": piece, "state": a.state, "ownerSaid": True}]}]}); print("website:", r)
        return 1 if r.get("kept") else 0
    f = Path(a.file).resolve(); rel = f.relative_to(ROOT).as_posix(); assert f.is_file() and f.suffix == ".3mf", f
    import owner_rules as OR
    if why := OR.passed(f): raise SystemExit(f"NOT PUBLISHED: {why}. Every rule of docs/OWNER_PRINT_RULES.json must be OK first (owner 2026-12-27).")
    pauses = json.loads(a.pauses) if a.pauses else []; pause_guard(f, pauses, a.no_pauses_known)
    D = json.loads(LIST.read_text(encoding="utf8")); old = (D["files"].get(a.key) or {}).get("file"); D["files"][a.key] = {"printer": a.printer, "file": rel}
    save_list(D); print(f"{a.key}: {old} -> {rel}")
    N = PRINT_NOW
    if N.is_dir():        # his folder: this file in, older versions of the same file to old/
        (N / "old").mkdir(exist_ok=True); [os.replace(q, N / "old" / q.name) for q in N.glob("*.3mf") if family(q.name) == family(f.name) and q.name != f.name]; shutil.copy2(f, N / f.name); print("PRINT NOW:", f.name)
    job, piece = a.key.split("/", 1); pc = {"key": piece, "printer": a.printer, "state": "ready", "why": "", "fileKey": a.key}
    if a.name: pc["name"] = a.name
    if a.hours is not None: pc["hours"] = a.hours
    if a.grams: pc["grams"] = json.loads(a.grams)
    pc["pauses"] = pauses
    if PRINTNAME_LIVE: pc["printName"] = print_name(ROOT / rel) if a.printer == "U1" else None   # off the U1 -> null (website 2026-12-18)
    w = web({"jobs": [{"key": job, "pieces": [pc]}]}); print("website:", w)
    now = [q for j in web()["jobs"] if j["key"] == job for q in j["pieces"] if q["key"] == piece]; q = now[0] if now else {}
    ok = q.get("fileKey") == a.key and len(q.get("pauses") or []) == len(pauses) and not w.get("kept"); check()                     # check() is about ALL files: its problems do not make this one fail
    print(f"PUBLISHED {a.key}: read back from the website, {len(pauses)} pause(s)" if ok else f"NOT OK {a.key}: the website shows {({k: q.get(k) for k in ('state', 'fileKey', 'pauses')})}, kept {w.get('kept')}"); return 0 if ok else 1


if __name__ == "__main__": sys.exit(main())
