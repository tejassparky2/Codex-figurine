"""a1_music.py : a Bambu A1 file that plays a tune with its motors while the head jumps on the long notes (owner 2026-12-25, a reel).

    python scripts/a1_music.py jingle_bells OUT.gcode.3mf --shell sliced.gcode.3mf [--video preview.mp4]

Notes use M1006, the command the A1's own start and end jingles use (copied from Bambu's A1 profile, 2026-05-13):
    M1006 A<note> B<time> L<loud>  C<note> D<time> M<loud>  E<note> F<time> N<loud>      time unit 10 ms, note 0 = rest
Only values the stock jingles use: notes 37-49 on voices C and E, loudness up to 80, voice A off.  Nothing is heated, nothing is
extruded, the head stays high over the plate.  Moves and notes take turns: no source says they can run together.
--shell: any file sliced for the A1 with the Bambu CLI (`--export-3mf x.gcode.3mf`); only its wrapper is kept.
check() refuses the file when a line is not on the short list of allowed commands or a move leaves the safe box."""
import argparse, hashlib, io, re, subprocess, sys, tempfile, wave, zipfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

Q = 30                                  # one beat = 300 ms (unit 10 ms)
TONIC = 41                              # stock range 37-49; the chorus needs tonic .. tonic+7
C, D, E, F, G = 0, 2, 4, 5, 7
A_ = [(E, 1), (E, 1), (E, 2, "x")] * 2 + [(E, 1), (G, 1), (C, 1.5), (D, .5), (E, 4, "xyx")]
B_ = [(F, 1), (F, 1), (F, 1.5), (F, .5), (F, 1), (E, 1), (E, 1), (E, .5), (E, .5)]
SONGS = {"jingle_bells": ("Jingle Bells", A_ + B_ + [(E, 1), (D, 1), (D, 1), (E, 1), (D, 2, "x"), (G, 2, "x")]
                          + A_ + B_ + [(G, 1), (G, 1), (F, 1), (D, 1), (C, 4, "xxx")])}
XS, YS = (75, 181), (108, 148)          # where the head jumps to (head = X, bed = Y)
BOX = dict(X=(60, 196), Y=(95, 160))    # check() refuses anything outside
VX, VY = 24000, 9000                    # mm/min; the stock file moves both at 30000


def note(n, units, gap):
    on = units - gap; p = TONIC + n
    s = [f"M1006 A0 B{on} L100 C{p} D{on} M80 E{p} F{on} N80"]
    if gap: s.append(f"M1006 A0 B{gap} L100 C0 D{gap} M60 E0 F{gap} N60")
    return s


def build(song, dance):
    """-> G-code lines + events [(t0, seconds, kind, value)] for the preview."""
    out, ev, t, xi, yi = [], [], 0., 0, 0
    block = []
    def flush():
        if block: out.extend(["M1006 S1"] + block + ["M1006 W"]); block.clear()
    for n, beats, *mv in song:
        u = round(beats * Q); mv = mv[0] if mv and dance else ""
        if not mv:
            block += note(n, u, 4 if beats <= .5 else 6); ev.append((t, (u - 5) / 100, "note", n)); t += u / 100; continue
        play = u - Q * len(mv); block += note(n, play, 0); ev.append((t, play / 100, "note", n)); t += play / 100; flush()
        for m in mv:
            if m == "x": xi ^= 1; out.append(f"G1 X{XS[xi]} F{VX}"); ev.append((t, .24, "x", XS[xi]))
            else: yi ^= 1; out.append(f"G1 Y{YS[yi]} F{VY}"); ev.append((t, .28, "y", YS[yi]))
            out.append("M400"); t += Q / 100
    flush()
    return out, ev, t


START = f"""M104 S0 ; nozzle heater off
M140 S0 ; bed heater off
M106 S0 ; fan off
M17 X0.65 Y1.2 Z0.6 ; motors on, stock current
M960 S5 P1 ; logo lamp on
G91
G380 S2 Z40 F1200 ; head up 40 mm, stops by itself at the top (stock command)
G90
G28 X ; home the head and the bed (stock command)
G90
M220 S100
M204 S6000
G1 X{XS[0]} F12000
G1 Y{YS[0]} F6000
M400 S1"""
END = """G1 X128 F12000
G1 Y128 F6000
M400
M104 S0
M140 S0
M106 S0
M18 X Y Z"""

ALLOW = [r"M104 S0", r"M140 S0", r"M106 S0", r"M17 X0\.65 Y1\.2 Z0\.6", r"M960 S5 P1", r"G9[01]", r"G380 S2 Z40 F1200", r"G28 X", r"M220 S100",
         r"M204 S6000", r"G1 X\d+ F\d+", r"G1 Y\d+ F\d+", r"M400( S1)?", r"M18 X Y Z", r"M73 (P\d+ R\d+|L1)", r"M1006 [SW]1?",
         r"M1006 A0 B\d+ L100 C\d+ D\d+ M[68]0 E\d+ F\d+ N[68]0"]


def check(lines):
    """Every problem found in the finished G-code ([] = safe)."""
    bad, rel, homed, mode = [], False, False, False
    for i, l in enumerate(lines):
        s = l.split(";")[0].strip()
        if not s: continue
        if not any(re.fullmatch(a, s) for a in ALLOW): bad.append(f"{i}: not on the list: {s}")
        if s in ("G90", "G91"): rel = s == "G91"
        if s == "G28 X": homed = True
        if s == "M1006 S1": bad += [f"{i}: tune opened twice"] * mode; mode = True
        if s == "M1006 W": bad += [f"{i}: tune closed twice"] * (not mode); mode = False
        for ax, v, f in re.findall(r"^G1 ([XY])(\d+) F(\d+)", s):
            lo, hi = BOX[ax]
            if rel or not homed or mode or not lo <= int(v) <= hi or int(f) > 24000: bad.append(f"{i}: unsafe move {s}")
        for b, c, d, e, f in re.findall(r"B(\d+) L100 C(\d+) D(\d+) M\d+ E(\d+) F(\d+)", s):
            if not mode or not (int(c) == int(e) and (int(c) == 0 or 37 <= int(c) <= 49) and b == d == f and int(b) >= 4): bad.append(f"{i}: note {s}")
    return bad + ["tune left open"] * mode


def sound(ev, total, sr=22050):
    """How it goes, two octaves above the note numbers so a phone speaker can play it: not the printer's own tone."""
    y = np.zeros(int((total + .5) * sr), np.float32); rng = np.random.default_rng(0)
    for t0, dur, k, v in ev:
        n = int(dur * sr); t = np.arange(n) / sr; env = np.minimum(1, np.minimum(t / .006, (dur - t) / .012)).clip(0)
        if k == "note": f = 440 * 2 ** ((TONIC + v + 24 - 69) / 12); w = sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 3, 5)) * .28
        else: w = np.convolve(rng.standard_normal(n), np.ones(12) / 12, "same") * .22 * np.sin(np.pi * t / dur)
        i = int(t0 * sr); y[i:i + n] += (w * env)[: len(y) - i]
    return y, sr


def video(ev, total, title, dst, W=540, H=960, fps=25):
    y, sr = sound(ev, total); tmp = Path(tempfile.mkdtemp()); wv = tmp / "a.wav"
    with wave.open(str(wv), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y.clip(-1, 1) * 30000).astype("<i2").tobytes())
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", str(wv),
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(dst)], stdin=subprocess.PIPE)
    big, small = (ImageFont.truetype("arialbd.ttf", s) for s in (40, 22))
    def at(kind, t, first):
        v = first
        for t0, d, k, val in ev:
            if k != kind or t < t0: continue
            u = min(1, (t - t0) / d); v += (val - v) * (u * u * (3 - 2 * u))
        return v
    for i in range(int((total + .4) * fps)):
        t = i / fps; x, yb = at("x", t, XS[0]), at("y", t, YS[0]); on = next((v for t0, d, k, v in ev if k == "note" and t0 <= t < t0 + d), None)
        im = Image.new("RGB", (W, H), (24, 28, 36)); dr = ImageDraw.Draw(im); X = 70 + x / 256 * 400; dy = (yb - 128) * 1.6
        dr.text((W / 2, 90), title, font=big, fill=(255, 255, 255), anchor="mm"); dr.text((W / 2, 135), "preview: the printer's own tone will differ", font=small, fill=(150, 160, 175), anchor="mm")
        dr.polygon([(90, 700 + dy), (450, 700 + dy), (500, 790 + dy), (40, 790 + dy)], fill=(70, 74, 84))
        dr.rectangle((40, 300, 62, 800), fill=(200, 203, 208)); dr.rectangle((478, 300, 500, 800), fill=(200, 203, 208)); dr.rectangle((40, 440, 500, 462), fill=(170, 174, 182))
        dr.rounded_rectangle((X - 42, 400, X + 42, 520), 12, fill=(235, 237, 240)); dr.polygon([(X - 9, 520), (X + 9, 520), (X, 540)], fill=(190, 150, 70))
        dr.ellipse((X - 16, 440, X + 16, 472), fill=(214, 40, 40) if on is not None else (90, 95, 105))
        if on is not None: dr.text((X + 62, 385 - on * 9), "\u266a", font=ImageFont.truetype("seguisym.ttf", 54), fill=(255, 210, 90), anchor="mm")
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait(): sys.exit("ffmpeg failed")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("song", choices=SONGS); ap.add_argument("out", type=Path); ap.add_argument("--shell", type=Path, required=True); ap.add_argument("--video", type=Path)
    a = ap.parse_args(); title, song = SONGS[a.song]
    g1, e1, t1 = build(song, True); g2, e2, t2 = build(song, False); gap = 1.0; total = t1 + gap + t2; mins = 1
    body = ["M73 P0 R1", "M73 L1", *START.splitlines(), "; round 1: the head jumps on the long notes", *g1, "M73 P50 R1", "M400 S1",
            "; round 2: the tune alone, in one block", *g2, "M400", *END.splitlines(), "M73 P100 R0"]
    bad = check(body)
    if bad: sys.exit("REFUSED:\n" + "\n".join(bad))
    zi = zipfile.ZipFile(a.shell); old = zi.read("Metadata/plate_1.gcode").decode("utf8")
    head = old[:old.index("; EXECUTABLE_BLOCK_START")]; secs = round(total + 25)
    head = re.sub(r"; model printing time:.*", f"; model printing time: {secs}s; total estimated time: {secs}s", head)
    head = re.sub(r"; total layer number:.*", "; total layer number: 1", head)
    head = re.sub(r"(; total filament (?:length|volume|weight) \[[^\]]+\] :) .*", r"\1 0.00", head)
    g = (head + "; EXECUTABLE_BLOCK_START\n" + "\n".join(body) + "\n; EXECUTABLE_BLOCK_END\n").encode("utf8")
    pic = Image.new("RGBA", (512, 512), (30, 34, 44, 255)); d = ImageDraw.Draw(pic)
    d.text((256, 190), "\u266b", font=ImageFont.truetype("seguisym.ttf", 210), fill=(255, 210, 90), anchor="mm"); d.text((256, 350), title, font=ImageFont.truetype("arialbd.ttf", 62), fill="white", anchor="mm"); d.text((256, 420), "EMPTY PLATE, no filament", font=ImageFont.truetype("arial.ttf", 32), fill=(170, 180, 195), anchor="mm")
    def png(n): b = io.BytesIO(); pic.resize((n, n), Image.LANCZOS).save(b, "PNG"); return b.getvalue()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            b = zi.read(it.filename); n = it.filename
            if n.startswith(("3D/Objects/", "3D/_rels/")) or n.endswith("cut_information.xml"): continue      # no model inside: Bambu Studio then opens it as a finished
            if n == "3D/3dmodel.model":                                                                       # G-code file; with the model it opens a project that can be re-sliced
                b = re.sub(rb"<resources>.*</resources>", b"<resources>\n </resources>", b, flags=re.S); b = re.sub(rb"<build .*</build>", b"<build/>", b, flags=re.S)
            if n.endswith("/model_settings.config"):
                b = re.sub(rb"\s*<object id=.*?</object>", b"", b, flags=re.S); b = re.sub(rb"\s*<model_instance>.*?</model_instance>", b"", b, flags=re.S)
            if n.endswith("plate_1.gcode"): b = g
            elif n.endswith("plate_1.gcode.md5"): b = hashlib.md5(g).hexdigest().upper().encode()
            elif n.endswith(("plate_1.png", "plate_no_light_1.png")): b = png(512)
            elif n.endswith("plate_1_small.png"): b = png(128)
            elif n.endswith("slice_info.config"):
                s = b.decode("utf8"); s = s.replace('key="printer_model_id" value=""', 'key="printer_model_id" value="N2S"')
                s = re.sub(r'key="prediction" value="\d+"', f'key="prediction" value="{secs}"', s); s = re.sub(r'key="weight" value="[\d.]+"', 'key="weight" value="0.01"', s)
                s = re.sub(r'used_m="[\d.]+" used_g="[\d.]+"', 'used_m="0.01" used_g="0.01"', s); s = re.sub(r"\s*<(warning|object) [^>]*/>", "", s); b = s.encode("utf8")
            zo.writestr(it, b)
    print(f"{a.out.name}: {title}, tune {t1:.1f} s with jumps + {t2:.1f} s alone, about {secs} s with homing; {sum(l.startswith('G1') for l in body)} moves, {sum(' C' in l and 'M1006' in l and ' C0 ' not in l for l in body)} notes; check PASS")
    if a.video: video(e1 + [(t + t1 + gap, *r) for t, *r in e2], total, title, a.video)


if __name__ == "__main__": main()
