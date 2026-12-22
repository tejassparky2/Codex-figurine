"""pull_orders.py : every NEW website order (no 3D job yet) -> its size, base text, ship date and reference render on this PC, in one step.
Owner 2026-12-22: "from now when new order comes always pull size and reference render for model from website api".

  pull_orders.py                      list the new orders + save what is new to projects/_new_orders/order_<N>/ (order.json + render_*.png)
  pull_orders.py --file 53=<file id>  the render's file id by hand (only while the website list does not carry `renders`)
  pull_orders.py --list               only print, save nothing

order.json holds the size in mm: it is what goes into `fig.py init --height`; never ask the owner for a size the website already has.
Sizes 130 / 150 / 180 (200 semi-real) only: anything else is printed as CHECK.  Key + address stay in the user folder (see publish_file.py)."""
import argparse, json, re, sys, urllib.request as U
from pathlib import Path
import publish_file as pf
OUT = Path(__file__).resolve().parents[1] / "projects" / "_new_orders"; SIZES = (130, 150, 180, 200)


def mm(o):
    if o.get("sizeMm"): return int(o["sizeMm"])
    m = re.search(r"([\d.]+)\s*cm", o.get("size") or o.get("product") or ""); return round(float(m[1]) * 10) if m else None


def get(fid):
    url, h = pf.env(); h = {k: v for k, v in h.items() if k != "Content-Type"}
    r = U.urlopen(U.Request(url.split("/api/")[0] + "/api/files/" + fid, headers=h), timeout=60); return r.read(), r.headers.get("content-type", "")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--file", action="append", default=[]); a.add_argument("--list", action="store_true"); a = a.parse_args()
    hand = {}
    for x in a.file: n, f = x.split("=", 1); hand.setdefault(int(n), []).append(f)
    todo = 0; sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for o in pf.web().get("ordersWithoutJob") or []:
        n = o["orderNumber"]; s = mm(o); ids = hand.get(n) or [r["id"] if isinstance(r, dict) else r for r in o.get("renders") or []]
        d = OUT / f"order_{n}"; got = sorted(p.name for p in d.glob("render_*")) if d.is_dir() else []
        if not a.list:
            d.mkdir(parents=True, exist_ok=True); json.dump({**o, "sizeMm": s, "renders": ids}, open(d / "order.json", "w", encoding="utf8"), indent=1, ensure_ascii=False)
            for i, f in enumerate(ids):
                if any(g.startswith(f"render_{i}_{f[:8]}") for g in got): continue
                b, ct = get(f); p = d / f"render_{i}_{f[:8]}.{ct.split('/')[-1].split(';')[0].replace('jpeg', 'jpg') or 'png'}"; p.write_bytes(b); got.append(p.name)
        print(f"order {n}: {s} mm{'' if s in SIZES else '  <-- CHECK the size'} | {o.get('product')} | ship by {o.get('shipBy')} | needs it by {o.get('needBy') or '-'}{'  <-- SHIPS ON OR AFTER THAT DAY' if o.get('needBy') and (o.get('shipBy') or '') >= o['needBy'] else ''} | base text {o.get('baseTexts') or '-'} | {', '.join(got) or 'NO RENDER in the list'}")
        todo += not got
    raise SystemExit(1 if todo and not a.list else 0)


if __name__ == "__main__": main()
