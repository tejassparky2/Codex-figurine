"""alarm_check.py [--fix] : will the owner's phone ring for the print that runs on the U1?  (owner 2 Jan 2027, screenshot "No swaps coming": "Why no Alarams")
The website finds the piece by the NAME of the G-code on the printer (everything before "_PLA_", else the whole name).  Another name = 404, without a word = no alarm.
--fix : tells the website the start once more (the event the bridge sends at a start; needed when it was lost)
--name JOB/PIECE GCODE_NAME : makes the piece listen to that G-code name.  projects/*/ready/send_u1.py does it at every copy.  Run alarm_check.py after EVERY start on the U1."""
import json, sys, time, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(Path.home() / "website/yourideas3d/tools/u1-bridge")]
import printer_status as S, publish_file as W, u1_bridge as B      # noqa: E401


def set_name(key, gcode):
    job, piece = key.split("/", 1); n = B.print_name(gcode); r = W.web({"jobs": [{"key": job, "pieces": [{"key": piece, "printName": n}]}]})
    q = [p for j in W.web()["jobs"] if j["key"] == job for p in j["pieces"] if p["key"] == piece]; ok = bool(q) and q[0].get("printName") == n
    print(f"{key}: listens to {n}" if ok else f"NO ALARM for {key}: the website did not take the name {n} ({r})"); return ok


def main():
    a = sys.argv[1:]
    if a[:1] == ["--name"]: return 0 if set_name(a[1], a[2]) else 1
    g = lambda p: json.load(urllib.request.urlopen(S.url().rstrip("/") + p, timeout=15))["result"]
    s = g("/printer/objects/query?print_stats")["status"]["print_stats"]; f = s.get("filename")
    if s["state"] not in ("printing", "paused") or not f: print("the U1 prints nothing:", s["state"]); return 0
    n = B.print_name(f); find = lambda: [(j["key"], p) for j in W.web()["jobs"] for p in j["pieces"] if p.get("printName") == n and p["state"] != "printed"]; q = find()
    if not q: print(f"NO ALARM: no open piece on the website is called {n} (alarm_check.py --name JOB/PIECE {f})"); return 1
    k, p = q[0]
    if "--fix" in a and p["state"] != "printing":
        j = next(x for x in g("/server/history/list?limit=5&order=desc")["jobs"] if x["status"] == "in_progress"); i = s.get("info") or {}
        print("start sent:", B.Site().send({"event": "started", "printName": n, "job": j["job_id"], "at": int(j["start_time"] * 1000), "layer": int(i.get("current_layer") or 0), "layers": int(i.get("total_layer") or 1)})); k, p = find()[0]
    L = p.get("live") or {}; ok = p["state"] == "printing" and bool(L)
    print(("ALARM OK" if ok else "NO ALARM"), f"{k}/{p['key']}: website says {p['state']}, live {L.get('status')} layer {L.get('layer')}, pauses {[x['at'] for x in L.get('pauses') or []]}, finish {L.get('finishAt')}"); return 0 if ok else 1


if __name__ == "__main__": sys.exit(main())
