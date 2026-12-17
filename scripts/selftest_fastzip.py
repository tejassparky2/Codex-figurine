"""selftest_fastzip.py FILE.3mf ... : re-write each file with fastzip and with plain zipfile; unzipped content must be identical, testzip clean, size within 1 %"""
import sys, time, zipfile, io, zlib; sys.path.insert(0, "scripts"); import fastzip
def rewrite(src, fast):
    zipfile.ZipFile.writestr = fastzip.writestr if fast else fastzip._orig
    zi = zipfile.ZipFile(src); b = io.BytesIO(); t = time.time()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist(): zo.writestr(it.filename, zi.read(it.filename))
    return b.getvalue(), time.time() - t
bad = 0
for p in sys.argv[1:]:
    a, ta = rewrite(p, False); f, tf = rewrite(p, True); A, F = zipfile.ZipFile(io.BytesIO(a)), zipfile.ZipFile(io.BytesIO(f))
    ok = A.namelist() == F.namelist() and all(A.read(n) == F.read(n) for n in A.namelist()) and F.testzip() is None and abs(len(f) / len(a) - 1) < .01
    big = max(F.infolist(), key=lambda i: i.file_size); raw = F.read(big.filename); ok &= zlib.crc32(raw) == big.CRC
    print("same" if ok else "DIFFERENT", "one core %.1f s, all cores %.2f s, size %+.2f %%" % (ta, tf, 100 * (len(f) / len(a) - 1)), p.split("/")[-1]); bad += not ok
d = bytes(range(256)) * 50000
for n in (0, 1, 5 << 20, (8 << 20) + 7, 40 << 20): ok = zlib.decompress(fastzip.deflate(d[:n]), -15) == d[:n] and fastzip.crc32(d[:n]) == zlib.crc32(d[:n]); bad += not ok; print("edge size", n, "ok" if ok else "BAD")
print("PASS" if not bad else "FAIL"); sys.exit(bool(bad))
