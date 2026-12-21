"""park_watch.py WEBSITE_KEY READY.3mf HOURS [--until-layer 200] [--every 20]
Owner 2026-12-21 ("keep checking until first few swaps, if it happened same again immediately send alarm to me
through alarm app, I will be sleeping"): watch the U1 during the first tool swaps of a print. On a park/pick
malfunction or any stop (paused / error / cancelled), put an alarm "pause" at the printer's CURRENT layer and time
on the website piece, so the alarm app rings (it rings at once for a pause the printer is paused at). Exits 0 once
the print passes --until-layer still printing; exits 2 after raising the alarm.
The U1 bridge IP can change after a power cut: printer at http://192.168.1.3:7125 (see scripts/printer_status.py)."""
import json, subprocess, sys, time, argparse, urllib.request as U
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("key"); ap.add_argument("ready"); ap.add_argument("hours", type=float)
ap.add_argument("--until-layer", type=int, default=200); ap.add_argument("--every", type=float, default=20)
ap.add_argument("--host", default="http://192.168.1.3:7125")
a = ap.parse_args()
ROOT = Path(__file__).resolve().parents[1]


def q(path):
    return json.load(U.urlopen(a.host + path, timeout=15))["result"]


def alarm(state, layer, hrs, why):
    p = [{"h": round(hrs, 2), "out": "PRINTER STOPPED", "in": "check head + dock", "layer": int(layer)}]
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "publish_file.py"), "set", a.key, a.ready,
                        "--printer", "U1", "--hours", str(a.hours), "--pauses", json.dumps(p)],
                       capture_output=True, text=True)
    print(time.strftime("%H:%M:%S"), "ALARM", state, "layer", layer, why, "| website:", (r.stdout + r.stderr).strip()[-300:], flush=True)


seen = {m["message"] for m in q("/server/gcode_store?count=300")["gcode_store"]}   # ignore old errors
fails = 0
print(time.strftime("%H:%M:%S"), "watching", a.key, "until layer", a.until_layer, flush=True)
while True:
    try:
        st = q("/printer/objects/query?print_stats")["status"]["print_stats"]
        state, layer = st["state"], (st.get("info") or {}).get("current_layer") or 0
        hrs = st.get("total_duration", 0) / 3600
        msgs = [m["message"] for m in q("/server/gcode_store?count=60")["gcode_store"]]
        bad = [m for m in msgs if "malfunction" in m.lower() or "failed to return" in m.lower()]
        new_bad = [m for m in bad if m not in seen]; seen.update(bad)
        fails = 0
        if state in ("paused", "error", "cancelled") or new_bad:
            alarm(state, layer, hrs, (new_bad or [""])[0][:160]); sys.exit(2)
        if state == "printing" and layer >= a.until_layer:
            print(time.strftime("%H:%M:%S"), f"OK: layer {layer}, first swaps passed, still printing", flush=True); sys.exit(0)
        if state == "complete":
            print("print complete"); sys.exit(0)
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        fails += 1
        if fails == 15: print(time.strftime("%H:%M:%S"), "printer not reachable for ~5 min:", e, flush=True)
    time.sleep(a.every)
