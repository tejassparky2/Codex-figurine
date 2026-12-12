"""r1j phase 2 numbers for REPORT.md: edge audit (k1) j2s vs j2 per label pair, sawtooth j vs j2, autocheck / hair
j vs j2.  usage: k10_summary.py   (prints markdown)"""
import json, re
import j_common as jc
C = jc.CHK
def aud(who, t):
    p = C / f"edge_audit_{who}_{t}.json"
    return json.load(open(p)) if p.exists() else None
print("| part | pair | on crease % (j2s -> j2) | off 0.3-0.8 mm % | no crease % |")
print("|---|---|---|---|---|")
for who in ("groom", "bride"):
    a, b = aud(who, "j2s"), aud(who, "j2")
    for k, v in a["per_pair"].items():
        w = (b or {}).get("per_pair", {}).get(k, {})
        print(f"| {who} | {k} | {v['on_pct']} -> {w.get('on_pct', '?')} | {v['off_pct']} -> {w.get('off_pct', '?')} | {v['nocrease_pct']} -> {w.get('nocrease_pct', '?')} |")
for who in ("groom", "bride"):
    a, b = aud(who, "j2s"), aud(who, "j2")
    f = lambda r: (len(r["spots"]), round(sum(s["run_mm"] for s in r["spots"]), 1)) if r else ("?", "?")
    print(f"\n{who}: OFF spots (count, total run mm) j2s {f(a)} -> j2 {f(b)}")
def saw(t):
    out = {}
    p = C / f"saw_{t}.log"
    if not p.exists(): return out
    for l in open(p):
        m = re.match(r"(PASS|FAIL)\s+(\S+): (\d+) .*\(([\d.]+) mm2\)", l)
        if m: out[m.group(2)] = (m.group(1), int(m.group(3)), float(m.group(4)))
    return out
s0, s1 = saw("j"), saw("j2")
print("\n| zone | sawtooth j | sawtooth j2 |\n|---|---|---|")
for k in s0:
    print(f"| {k} | {s0[k][0]} {s0[k][1]} spots {s0[k][2]} mm2 | {s1.get(k, ('?',)*3)[0]} {s1.get(k, ('?',)*3)[1]} spots {s1.get(k, ('?',)*3)[2]} mm2 |")
for t in ("j", "j2"):
    p = C / f"undeclared_{t}.json"
    if p.exists(): print(f"\nundeclared {t}:", json.dumps(json.load(open(p)))[:400])
for who in ("groom", "bride"):
    for t in ("j", "j2"):
        p = C / f"hair_{who}_{t}.json"
        if p.exists():
            r = json.load(open(p)); print(f"hair {who} {t}:", json.dumps(r)[:300])
