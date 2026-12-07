"""Copy a READY 3MF with only sparse_infill_pattern changed in Metadata/*.config (model, paint, pauses untouched).
Usage: set_infill.py IN.3mf OUT.3mf gyroid   (owner 2026-12-07: figurines Gyroid 10 %; used for the couple r8 READY)."""
import sys, re, zipfile, shutil
src, dst, pat = sys.argv[1], sys.argv[2], sys.argv[3]
def zi_new(info):
    z = zipfile.ZipInfo(info.filename, info.date_time); z.compress_type = zipfile.ZIP_DEFLATED; return z
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as zo:
    for info in zi.infolist():
        if info.filename.endswith(".config") and info.filename.startswith("Metadata/"):
            t = zi.read(info).decode("utf-8")
            t2, n = re.subn(r'("sparse_infill_pattern"\s*[:=]\s*")[^"]*(")', r'\g<1>' + pat + r'\2', t)
            if n: print(info.filename, "pattern ->", pat, f"({n})")
            zo.writestr(info, t2.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
        else:
            with zi.open(info) as fi, zo.open(zi_new(info), "w", force_zip64=True) as fo:
                shutil.copyfileobj(fi, fo, 1 << 22)
