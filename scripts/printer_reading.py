"""printer_reading.py PRINTER TOTAL [--changes 13714,15444,17993,17640] [--at 2026-12-21T01:15+05:30] [--get]
Owner 2026-12-21 ("Say website to note printer total time and all"): send the printer's own Usage Statistics reading
(total print time + toolhead change counts from the U1 screen) to the website and keep a copy in docs/print_log.json.

Website (yours3d session, live 2026-12-21): POST https://yours3dindia.com/api/admin/printer-reading with the same Bearer
key as the print queue (~/.config/yours3d/print-queue.env). Body {"printer","totalPrintTime"|"totalHours",
"toolheadChanges":[T1..T4],"readAt"}. Same total again = saved:false (retries are safe); 409 = lower than the last
reading. GET returns the latest reading per printer and the maintenance due (Admin -> Orders -> Filament & maintenance
-> Maintenance).
TOTAL = "821h47m" or hours as a number."""
import argparse, json, re, sys, datetime, urllib.request as U
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from publish_file import env  # noqa: E402

URL = "https://yours3dindia.com/api/admin/printer-reading"
LOG = Path(__file__).resolve().parents[1] / "docs" / "print_log.json"

ap = argparse.ArgumentParser()
ap.add_argument("printer", nargs="?"); ap.add_argument("total", nargs="?")
ap.add_argument("--changes"); ap.add_argument("--at"); ap.add_argument("--get", action="store_true")
a = ap.parse_args()
_, h = env()
if a.get:
    print(json.dumps(json.load(U.urlopen(U.Request(URL, headers=h), timeout=40)), indent=1, ensure_ascii=True)); sys.exit(0)
body = {"printer": a.printer}
m = re.fullmatch(r"\s*(\d+)\s*h\s*(\d+)\s*m(in)?\s*", a.total)
if m: body["totalPrintTime"] = f"{m.group(1)}h{m.group(2)}m"; body["totalHours"] = round(int(m.group(1)) + int(m.group(2)) / 60, 2)
else: body["totalHours"] = float(a.total)
if a.changes: body["toolheadChanges"] = [int(x) for x in a.changes.split(",")]
body["readAt"] = a.at or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).isoformat(timespec="minutes")
try:
    r = json.load(U.urlopen(U.Request(URL, data=json.dumps(body).encode(), headers=h, method="POST"), timeout=40))
    print("website:", "saved" if r.get("saved") else "already there", "| since previous:", r.get("sincePrevious"))
    for p in r.get("printers", []):
        for mt in p.get("maintenance", []): print(f"  {p['printer']} {mt.get('label', mt.get('kind'))}: {mt.get('hoursLeft')} h left")
except Exception as e:  # noqa: BLE001
    print("website NOT updated:", e)
d = json.load(open(LOG, encoding="utf-8")); rs = d.setdefault("printer_readings", [])
if not any(x.get("total_print_time_h") == body["totalHours"] and x.get("printer", "U1") == a.printer for x in rs):
    rs.append({"printer": a.printer, "date": body["readAt"][:10], "total_print_time_h": body["totalHours"],
               "toolhead_changes": body.get("toolheadChanges"), "source": "printer_reading.py"})
    json.dump(d, open(LOG, "w", encoding="utf-8"), indent=1)
