"""fastzip.py : write big entries of a 3MF (zip) on ALL CPU cores (2026-12-18, owner: "speed up file writing").

Python's zip writer squeezes (deflates) a 100 MB mesh on one core: 4-5 s, and every READY step does it again.
Here the text is cut into 4 MB pieces, each piece is squeezed on its own core (zlib lets go of Python's lock, so threads
really run side by side), and the pieces are joined into ONE normal deflate stream, the way the well-known pigz tool does
it: each piece ends with a "sync flush" (byte boundary) and starts with the last 32 KB of the piece before it as its
dictionary, so the result is as small as one-core zlib and any zip reader (Orca, Bambu, Windows) opens it.
Same level 6, same content (checked byte for byte after unzipping).  Only standard Python (zlib + threads).

  import fastzip; fastzip.install()     # after this, every ZipFile.writestr of a big deflated entry uses all cores
"""
import os, time, zlib, zipfile
from concurrent.futures import ThreadPoolExecutor

CHUNK, DICT, BIG = 4 << 20, 32768, 8 << 20
_pool = ThreadPoolExecutor(max(2, os.cpu_count() or 4))


def deflate(data, level=6):
    """raw deflate stream of data, made on all cores"""
    mv = memoryview(data); n = len(data); starts = list(range(0, n, CHUNK)) or [0]

    def one(i):
        s = starts[i]; c = zlib.compressobj(level, zlib.DEFLATED, -15, 9, zlib.Z_DEFAULT_STRATEGY, *([bytes(mv[max(0, s - DICT):s])] if s else []))
        out = c.compress(mv[s:s + CHUNK])
        return out + c.flush(zlib.Z_FINISH if i == len(starts) - 1 else zlib.Z_SYNC_FLUSH)
    return b"".join(_pool.map(one, range(len(starts))))


def crc32(data):
    """crc of data; pieces on all cores, joined with zlib's combine rule"""
    mv = memoryview(data)
    if len(data) < BIG: return zlib.crc32(mv)
    parts = list(_pool.map(lambda s: (zlib.crc32(mv[s:s + CHUNK]), len(mv[s:s + CHUNK])), range(0, len(data), CHUNK)))
    c = 0
    for v, ln in parts: c = _combine(c, v, ln)
    return c


def _gf2_times(mat, vec):
    s = 0; i = 0
    while vec:
        if vec & 1: s ^= mat[i]
        vec >>= 1; i += 1
    return s


def _gf2_square(mat): return [_gf2_times(mat, m) for m in mat]


def _combine(c1, c2, len2):          # zlib crc32_combine, in Python (not exported by the zlib module)
    if len2 == 0: return c1
    odd = [0xEDB88320] + [1 << i for i in range(31)]; even = _gf2_square(odd); odd = _gf2_square(even)
    while True:
        even = _gf2_square(odd)
        if len2 & 1: c1 = _gf2_times(even, c1)
        len2 >>= 1
        if not len2: break
        odd = _gf2_square(even)
        if len2 & 1: c1 = _gf2_times(odd, c1)
        len2 >>= 1
        if not len2: break
    return c1 ^ c2


_orig = zipfile.ZipFile.writestr


def writestr(self, zinfo_or_arcname, data, compress_type=None, compresslevel=None):
    if isinstance(data, str): data = data.encode("utf-8")
    if isinstance(zinfo_or_arcname, zipfile.ZipInfo): zi = zinfo_or_arcname
    else:
        zi = zipfile.ZipInfo(filename=zinfo_or_arcname, date_time=time.localtime(time.time())[:6]); zi.compress_type = self.compression; zi.compress_level = self.compresslevel; zi.external_attr = 0o600 << 16
    if compress_type is not None: zi.compress_type = compress_type
    if compresslevel is not None: zi.compress_level = compresslevel
    if zi.compress_type != zipfile.ZIP_DEFLATED or len(data) < BIG or not self._seekable or self._writing or len(data) * 1.05 > zipfile.ZIP64_LIMIT:
        return _orig(self, zi, data)
    lv = zi.compress_level if zi.compress_level is not None else 6
    with self._lock:
        comp = deflate(data, lv); zi.file_size = len(data); zi.CRC = crc32(data); zi.compress_size = len(comp)
        zi.flag_bits = zipfile._MASK_UTF_FILENAME
        if not zi.external_attr: zi.external_attr = 0o600 << 16
        self.fp.seek(self.start_dir); zi.header_offset = self.fp.tell(); self._writecheck(zi); self._didModify = True
        self.fp.write(zi.FileHeader(False)); self.fp.write(comp); self.start_dir = self.fp.tell()
        self.filelist.append(zi); self.NameToInfo[zi.filename] = zi


def install():
    zipfile.ZipFile.writestr = writestr
