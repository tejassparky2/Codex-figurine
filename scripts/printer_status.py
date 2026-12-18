"""printer_status.py [--gcode plate_1.gcode] : what the U1 is doing NOW, read-only (owner 2026-12-18: "about connecting printer how we do it?").
The U1 runs Klipper + Moonraker on the Wi-Fi (port 7125).  Its address stays in ~/.config/yours3d/printer.env (U1_URL=http://IP:7125),
never in the repo.  Only GET requests: this script never sends the printer a command.
With the sliced G-code of the running file it gives the clock time of the next pause and of the end, from the LIVE layer
(the boy 2026-12-18 ran at slicer speed: layer 223 at 151 min printing, slicer 150; the 6 min more were start-up + the wait at pause 1)."""
import argparse, json, sys, time, urllib.request
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import pause_time as PT


def url():
    for s in (Path.home() / ".config/yours3d/printer.env").read_text().splitlines():
        if s.startswith("U1_URL="): return s.split("=", 1)[1].strip()
    raise SystemExit("no U1_URL in ~/.config/yours3d/printer.env")


def status():
    q = url() + "/printer/objects/query?print_stats&virtual_sdcard&pause_resume"
    return json.load(urllib.request.urlopen(q, timeout=8))["result"]["status"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--gcode"); ap.add_argument("--json", action="store_true"); a = ap.parse_args()
    s = status(); p = s["print_stats"]; info = p.get("info") or {}; L = info.get("current_layer"); now = datetime.now()
    out = {"file": p.get("filename"), "state": p.get("state"), "paused": s["pause_resume"]["is_paused"], "layer": L, "layers": info.get("total_layer"),
           "progress": round(s["virtual_sdcard"]["progress"], 3), "printing_min": round(p.get("print_duration", 0) / 60, 1), "since_start_min": round(p.get("total_duration", 0) / 60, 1)}
    if a.gcode and L:
        lay, stops, tot = PT.read(a.gcode); m0 = lay[L][0]
        out["next_pauses"] = [{"layer": z, "in_min": round(lay[z][0] - m0), "clock": (now + timedelta(minutes=lay[z][0] - m0)).strftime("%H:%M")} for z in stops if z > L]
        out["end"] = {"in_min": round(tot - m0), "clock": (now + timedelta(minutes=tot - m0)).strftime("%H:%M"), "note": "plus the time you wait at a pause"}
    print(json.dumps(out, indent=1) if a.json else "\n".join(f"{k}: {v}" for k, v in out.items()))


if __name__ == "__main__": main()
