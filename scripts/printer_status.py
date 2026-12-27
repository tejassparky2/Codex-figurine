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


ENV = Path.home() / ".config/yours3d/printer.env"; LOOKED = [0.0]


def find(old, port=7125, name="lava"):
    """After a power cut the router can hand the U1 another address (20 Dec .2 -> .3, 27 Dec .3 -> .2: the watch ended with "not
    reached" while the saint printed on).  Look on this home network (reading only), take the printer called `name`, save it."""
    import re
    from concurrent.futures import ThreadPoolExecutor
    net = re.search(r"(\d+\.\d+\.\d+)\.\d+", old)
    if not net: return None
    def probe(i):
        b = f"http://{net.group(1)}.{i}:{port}"
        try: return b if json.load(urllib.request.urlopen(b + "/printer/info", timeout=2))["result"].get("hostname") == name else None
        except Exception: return None
    with ThreadPoolExecutor(64) as ex: hit = next((b for b in ex.map(probe, range(1, 255)) if b), None)
    if hit and hit != old: ENV.write_text(re.sub(r"(?m)^U1_URL=.*$", "U1_URL=" + hit, ENV.read_text(encoding="utf8")), encoding="utf8"); print("the U1 has a new network address, saved", file=sys.stderr)
    return hit


def status():
    q = "/printer/objects/query?print_stats&virtual_sdcard&pause_resume"
    try: return json.load(urllib.request.urlopen(url() + q, timeout=8))["result"]["status"]
    except OSError:
        if time.time() - LOOKED[0] < 60: raise
        LOOKED[0] = time.time()
        if not find(url()): raise
        return json.load(urllib.request.urlopen(url() + q, timeout=8))["result"]["status"]


def toolchange_health(n=1000):
    """Tool-change retries in the printer's last n console lines (owner 2026-12-19: heads 3 and 4 picked, parked and picked again
    3 times). Klipper names: extruder = head 1, extruder1 = head 2, extruder2 = head 3, extruder3 = head 4."""
    import re
    r = json.load(urllib.request.urlopen(url() + f"/server/gcode_store?count={n}", timeout=10))["result"]["gcode_store"]
    msgs = [(e["time"], e["message"]) for e in r]; t0 = msgs[0][0] if msgs else time.time()
    head = lambda e: {"extruder": 1, "extruder1": 2, "extruder2": 3, "extruder3": 4}.get(e, e)
    picks, fails, waits, cur = {}, {}, {}, None
    for _, m in msgs:
        g = re.search(r"pick (extruder\d?) !!!", m)
        if g: cur = head(g.group(1)); picks[cur] = picks.get(cur, 0) + 1
        if "Failed to switch extruder" in m and cur: fails[cur] = fails.get(cur, 0) + 1
        g = re.search(r"normal extruder activation.*?retry_extruder_id:\s*(\d)", m)      # the wait on the prime tower before parking
        if g: k = int(g.group(1)) + 1; waits[k] = waits.get(k, 0) + 1
    return {"minutes_covered": round((time.time() - t0) / 60, 1), "picks_per_head": picks, "failed_picks_per_head": fails, "activation_retries_per_head": waits}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--gcode"); ap.add_argument("--json", action="store_true"); ap.add_argument("--toolchange", action="store_true", help="count tool-change retries per head"); a = ap.parse_args()
    s = status(); p = s["print_stats"]; info = p.get("info") or {}; L = info.get("current_layer"); now = datetime.now()
    out = {"file": p.get("filename"), "state": p.get("state"), "paused": s["pause_resume"]["is_paused"], "layer": L, "layers": info.get("total_layer"),
           "progress": round(s["virtual_sdcard"]["progress"], 3), "printing_min": round(p.get("print_duration", 0) / 60, 1), "since_start_min": round(p.get("total_duration", 0) / 60, 1)}
    if a.gcode and L:
        lay, stops, tot = PT.read(a.gcode); lay = lay or {0: (0, 0)}; tot = tot or 0; m0 = lay.get(L, lay[max(lay)])[0]
        if out["layers"] and out["layers"] != len(lay): out["WARNING"] = f"the printer says {out['layers']} layers, this G-code has {len(lay)}: NOT the running file, do not use the times below"
        out["next_pauses"] = [{"layer": z, "in_min": round(lay[z][0] - m0), "clock": (now + timedelta(minutes=lay[z][0] - m0)).strftime("%H:%M")} for z in stops if z > L]
        out["end"] = {"in_min": round(tot - m0), "clock": (now + timedelta(minutes=tot - m0)).strftime("%H:%M"), "note": "plus the time you wait at a pause"}
    if a.toolchange: out["toolchange"] = toolchange_health()
    print(json.dumps(out, indent=1) if a.json else "\n".join(f"{k}: {v}" for k, v in out.items()))


if __name__ == "__main__": main()
