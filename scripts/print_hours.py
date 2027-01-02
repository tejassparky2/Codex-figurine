"""U1 print-hour log + maintenance due (owner 2026-12-12: "You slice print right that gives you how many hour print
takes and I always said you what printed and what next" -> count print hours, not dates).

Log: docs/print_log.json (job slug, file, sliced hours, date, status). Intervals = Snapmaker's U1 Core Components
Maintenance Guide (monthly / quarterly / 4-6 months for normal use), halved for this printer's near-nonstop use and
expressed in print hours:
  regular  every 300 h : linear shafts/bearings (IPA + thin white lithium grease), X carbon rods (IPA only, NEVER
                          grease), belts (tension + dry wipe), plate, nozzles + wiper, purge area, spools
  quarter  every 1000 h: + Z lead screw/nut (brush + thin grease), steel pins/balls (IPA + grease)
  pogo     every 1500 h: + pogo pins (1-2 drops alcohol on a cloth, one direction, dry)
Any toolhead/hotend change, bump or blob clearing -> Multi-toolhead Offset Calibration (not hour based).

The hours come from the U1's own history (`sync`, run by itself before every status; 2027-01-02: the hand-kept log said
216 h, the printer 336 h). Without the printer the last synced hours count. The A1 is not in it.

usage:
  print_hours.py sync                       read the U1's history into docs/print_log.json (no file names kept)
  print_hours.py add JOB HOURS [--file F] [--date YYYY-MM-DD] [--status printing|printed|failed]
  print_hours.py mark JOB printing|printed|failed   (latest entry of that job; planned entries do not count)
  print_hours.py done KIND [--date D]       KIND = regular | quarter | pogo (quarter also resets regular; pogo resets all)
  print_hours.py status                     hours since each maintenance and what is due
  print_hours.py hours READY.3mf.log        read 'estimated printing time' from a check_ready log -> hours
"""
import json, re, sys, datetime
from pathlib import Path

LOG = Path(__file__).resolve().parents[1] / "docs" / "print_log.json"
EVERY = {"regular": 300.0, "quarter": 1000.0, "pogo": 1500.0}
WHAT = {"regular": "shafts/bearings (IPA + thin white lithium grease), X carbon rods (IPA only, never grease), belts "
                   "(tension, dry wipe), plate, nozzles + wiper, purge area, spools",
        "quarter": "Z lead screw/nut (brush + thin grease), steel pins/balls (IPA + grease)",
        "pogo": "pogo pins (1-2 drops alcohol on a cloth, wipe one direction, let dry)"}


def load():
    if LOG.exists():
        return json.loads(LOG.read_text(encoding="utf-8"))
    return {"prints": [], "maintenance": []}


def save(d):
    LOG.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def arg(a, k, default=None):
    return a[a.index(k) + 1] if k in a else default


def sync(d):
    """Add the U1's finished, stopped and running prints (id -> start, hours) to d['u1']; False when it is not reached."""
    import urllib.request
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import printer_status
        base, got, st = printer_status.url(), d.setdefault("u1", {}), 0
        while True:
            r = json.load(urllib.request.urlopen(f"{base}/server/history/list?limit=100&start={st}&order=desc", timeout=8))["result"]
            for j in r["jobs"]:
                got[str(j["job_id"])] = [datetime.datetime.fromtimestamp(j["start_time"]).isoformat(timespec="minutes"),
                                         round(j["print_duration"] / 3600, 2)]
            st += 100
            if st >= r["count"] or not r["jobs"]:
                return True
    except Exception as e:
        print("U1 not reached, last synced hours are used:", type(e).__name__)
        return False


def since(d, kind):
    """print hours (status printing/printed) logged after the last maintenance that covers `kind`."""
    covers = {"regular": ("regular", "quarter", "pogo"), "quarter": ("quarter", "pogo"), "pogo": ("pogo",)}[kind]
    last = max([i for i, m in enumerate(d["maintenance"]) if m["kind"] in covers], default=None)
    cut = d["maintenance"][last]["after_print"] if last is not None else 0
    if d.get("u1"):                          # the printer's own count, from the day of that maintenance
        day = d["maintenance"][last]["date"] if last is not None else ""
        return sum(h for s, h in d["u1"].values() if s[:10] >= day), day or None
    return sum(p["hours"] for p in d["prints"][cut:] if p["status"] in ("printing", "printed")), \
        (d["maintenance"][last]["date"] if last is not None else None)


def status(d):
    out = []
    for k in ("regular", "quarter", "pogo"):
        h, when = since(d, k)
        left = EVERY[k] - h
        tag = "DUE NOW" if left <= 0 else f"{left:.0f} h left"
        out.append(f"{k:8s} every {EVERY[k]:.0f} h: {h:6.1f} h since {'last (' + when + ')' if when else 'log start'} -> {tag}"
                   + (f"\n           do: {WHAT[k]}" if left <= 0 else ""))
    return "\n".join(out)


def main(a):
    d = load(); cmd = a[0] if a else "status"
    today = datetime.date.today().isoformat()
    if cmd == "add":
        d["prints"].append({"job": a[1], "hours": round(float(a[2]), 2), "file": arg(a, "--file", ""),
                            "date": arg(a, "--date", today), "status": arg(a, "--status", "printing")})
        save(d)
    elif cmd == "mark":                      # mark JOB STATUS : the latest entry of that job
        i = max(i for i, p in enumerate(d["prints"]) if p["job"] == a[1]); d["prints"][i]["status"] = a[2]
        if "--date" in a: d["prints"][i]["date"] = arg(a, "--date")
        save(d)
    elif cmd == "done":
        d["maintenance"].append({"kind": a[1], "date": arg(a, "--date", today), "after_print": len(d["prints"])})
        save(d)
    elif cmd == "hours":
        t = Path(a[1]).read_text(encoding="utf-8", errors="replace")
        m = re.search(r"estimated printing time.*?=\s*(?:(\d+)d\s*)?(?:(\d+)h\s*)?(?:(\d+)m)?", t)
        dd, hh, mm = (int(x) if x else 0 for x in m.groups())
        print(f"{dd * 24 + hh + mm / 60:.2f}"); return
    if sync(d):
        save(d)
    print(status(d))


if __name__ == "__main__":
    main(sys.argv[1:])
