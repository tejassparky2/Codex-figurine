"""zip_tight.py IN.3mf OUT.3mf : the same print file, packed tighter (7-Zip deflate), so it stays under the 30 MiB that reach the owner's phone.
7-Zip sorts the entries and puts 3D/ first, which verify_3mf.py rejects (2026-12-23, Krishna v8 went out that way): the packed blocks are written again in the ORIGINAL order, [Content_Types].xml first, no folder entries.
Every entry's checksum and size is compared with the input before OUT is kept.   --from-packed X.zip : skip 7-Zip, only reorder a file it already packed."""
import os, shutil, struct, subprocess, sys, tempfile, zipfile
from pathlib import Path
a = [x for x in sys.argv[1:] if not x.startswith("--")]; src, dst = Path(a[0]), Path(a[1]); Z = r"C:\Program Files\7-Zip\7z.exe"; tmp = None
if "--from-packed" in sys.argv: packed = Path(a[2])
else:
    tmp = Path(tempfile.mkdtemp(prefix="ziptight_")); zipfile.ZipFile(src).extractall(tmp / "x"); packed = tmp / "p.zip"
    subprocess.run([Z, "a", "-tzip", "-mx=9", "-mfb=200", "-mpass=2", str(packed), "*"], cwd=tmp / "x", check=True, stdout=subprocess.DEVNULL)
A, B = zipfile.ZipFile(src), zipfile.ZipFile(packed); order = sorted((i for i in A.infolist() if not i.is_dir()), key=lambda i: i.filename != "[Content_Types].xml"); R = {i.filename: i for i in B.infolist()}; raw = open(packed, "rb"); cen = []
with open(dst, "wb") as w:
    for i in order:
        r = R[i.filename]; assert (r.CRC, r.file_size) == (i.CRC, i.file_size), i.filename
        raw.seek(r.header_offset); h = raw.read(30); n, e = struct.unpack("<HH", h[26:30]); raw.seek(r.header_offset + 30 + n + e); nm = i.filename.encode(); t = (r.date_time[3] << 11) | (r.date_time[4] << 5) | (r.date_time[5] // 2); d = ((r.date_time[0] - 1980) << 9) | (r.date_time[1] << 5) | r.date_time[2]
        f = 0x800 if not i.filename.isascii() else 0; core = struct.pack("<HHHHHIIIHH", 20, f, r.compress_type, t, d, r.CRC, r.compress_size, r.file_size, len(nm), 0); cen.append((core, nm, w.tell())); w.write(b"PK\x03\x04" + core + nm); left = r.compress_size
        while left: b = raw.read(min(left, 1 << 22)); assert b; w.write(b); left -= len(b)
    s = w.tell()
    for core, nm, o in cen: w.write(b"PK\x01\x02" + struct.pack("<H", 20) + core + struct.pack("<HHHII", 0, 0, 0, 0, o) + nm)
    e = w.tell(); w.write(b"PK\x05\x06" + struct.pack("<HHHHIIH", 0, 0, len(cen), len(cen), e - s, s, 0))
raw.close(); C = zipfile.ZipFile(dst); bad = C.testzip(); ok = bad is None and [i.filename for i in C.infolist()] == [i.filename for i in order]
print(f"{dst}  {os.path.getsize(src) / 2**20:.1f} -> {os.path.getsize(dst) / 2**20:.1f} MiB, {len(cen)} entries, same contents {ok}, first {C.namelist()[0]}"); A.close(); B.close()
if tmp: shutil.rmtree(tmp, ignore_errors=True)
sys.exit(0 if ok else 1)
