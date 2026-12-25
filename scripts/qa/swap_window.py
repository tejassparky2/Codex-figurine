"""swap_window.py plate.gcode --swap LAYER:HEAD [LAYER:HEAD ...] [--max-late 6] : is every colour swap as EARLY as it can be?  HEAD = 0-3 as in the G-code (T0-T3) of the spool that is changed.
Owner 2026-12-26 02:42, photo of the coder's white shoe: "you waited so many layers after white finished also to swap please don't do this atlest at night for sleep": white ended at layer 92, black starts
at 182, the pause stood at 176 = 1 h 25 later than needed.  Without --swap: only the free windows of every head round every pause (no verdict).  check_ready.py runs it with the heads of --expect.
FAIL (exit 1) = a pause more than --max-late layers after the last use of the old spool, or outside the free window."""
import argparse, collections, re, sys
def read(path):
    lay, t = 0, None; U = collections.defaultdict(set); P = []; T = {}
    for l in open(path, errors="ignore"):
        c = l[0]
        if c == ";":
            if l.startswith(("; CHANGE_LAYER", ";LAYER_CHANGE")): lay += 1
        elif c == "T" and re.match(r"T\d\s*$", l): t = int(l[1])
        elif c == "G" and " E" in l and ("X" in l or "Y" in l) and lay and t is not None:
            if lay not in U[t] and float(re.search(r" E(-?[\d.]+)", l).group(1)) > 0: U[t].add(lay)
        elif c == "M":
            if l.startswith("M600"): P.append(lay)
            elif l.startswith("M73"):
                m = re.search(r" R(\d+)", l); T.setdefault(lay, int(m.group(1))) if m else None
    return U, P, T, lay
def window(U, p, t): b = max((x for x in U[t] if x < p), default=None); s = min((x for x in U[t] if x >= p), default=None); return b, s
def judge(path, swaps, max_late=6):
    """[(ok, text)] for swaps = [(layer, head)]"""
    U, P, T, n = read(path); at = lambda k: T.get(k) or next((T[j] for j in range(k, 0, -1) if j in T), 0); out = []
    for p, t in swaps:
        b, s = window(U, p, t)
        if p not in P: out.append((False, f"layer {p}: no pause there (pauses {P})")); continue
        if b is None or s is None: out.append((False, f"layer {p}, head {t}: the head prints only {'after' if b is None else 'before'} it")); continue
        late = p - b - 1; m = at(b + 1) - at(p); ok = 0 <= late <= max_late and p <= s
        out.append((ok, f"layer {p}, head {t}: old colour ends at {b}, new one starts at {s}, pause {late} layers (about {m} min) after the earliest place"))
    return out
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("gcode"); a.add_argument("--swap", nargs="*", default=[]); a.add_argument("--max-late", type=int, default=6); a = a.parse_args()
    if not a.swap:
        U, P, T, n = read(a.gcode)
        for p in P: print(f"pause {p}:", "; ".join(f"head {t} ends {b} starts {s}" for t in sorted(U) for b, s in [window(U, p, t)] if b and s and s - b > 2) or "no head is free")
        return
    r = judge(a.gcode, [tuple(map(int, s.split(":"))) for s in a.swap], a.max_late); [print("PASS" if ok else "FAIL", t) for ok, t in r]; sys.exit(not all(ok for ok, _ in r))
if __name__ == "__main__": main()
