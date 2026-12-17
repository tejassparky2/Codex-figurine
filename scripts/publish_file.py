"""publish_file.py : keep the website and docs/print_files.json on the NEWEST sent file (owner 2026-12-18: "Always replace with latest new files in website").

  publish_file.py set KEY FILE --printer U1|A1 [--hours H] [--grams '{"Black": 12.3}'] [--pauses '[{"h":9.21,"out":"Orange","in":"Pure White","layer":470}]'] [--name Bride]
        one step: print_files.json -> FILE, website piece -> ready + fileKey + hours/grams/pauses.  Run it every time a file is SENT.
  publish_file.py check
        every link: the file exists, no newer print file sits next to it (a v2 that never got linked), every website 'ready' piece
        has a file, every linked key is on the website.  Exit 1 on any problem.
The key and address of the website list stay in the user folder (.config/yours3d/print-queue.env), never in the repo."""
import argparse, json, os, re, sys, urllib.request as U
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; LIST = ROOT / "docs" / "print_files.json"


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


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = a.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("set"); p.add_argument("key"); p.add_argument("file"); p.add_argument("--printer", required=True); p.add_argument("--hours", type=float); p.add_argument("--grams"); p.add_argument("--pauses"); p.add_argument("--name")
    s.add_parser("check"); a = a.parse_args()
    if a.cmd == "check": return check()
    f = Path(a.file).resolve(); rel = f.relative_to(ROOT).as_posix(); assert f.is_file() and f.suffix == ".3mf", f
    D = json.load(open(LIST, encoding="utf8")); old = (D["files"].get(a.key) or {}).get("file"); D["files"][a.key] = {"printer": a.printer, "file": rel}
    json.dump(D, open(LIST, "w", encoding="utf8", newline="\n"), indent=1, ensure_ascii=False); print(f"{a.key}: {old} -> {rel}")
    job, piece = a.key.split("/", 1); pc = {"key": piece, "printer": a.printer, "state": "ready", "why": "", "fileKey": a.key}
    if a.name: pc["name"] = a.name
    if a.hours is not None: pc["hours"] = a.hours
    if a.grams: pc["grams"] = json.loads(a.grams)
    pc["pauses"] = json.loads(a.pauses) if a.pauses else []
    print("website:", web({"jobs": [{"key": job, "pieces": [pc]}]})); return check()


if __name__ == "__main__": sys.exit(main())
