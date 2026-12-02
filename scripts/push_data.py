"""Push the local job DATA (everything under projects/ and archive/ that git does not track: Tripo GLBs, print 3MFs,
working meshes, renders, customer photos) to GitHub branch `figurines-data`, binaries through Git LFS, in batches.

Owner 2026-12-02: "i want all stored so other team users other session can know and not do what you already did";
asked where the 44 GB should go: "Github ... push i approved".

It never touches master, its index or the working tree: each batch is added to a separate index
(.git/data_index) and committed with commit-tree onto refs/heads/figurines-data. After a batch is pushed, the local LFS
copies of its objects are deleted again (the C: drive had 12 GB free for 44 GB of data; the originals in projects/ stay).

Order: small text and photos first, then Tripo GLBs (paid to regenerate), renders, print 3MFs, the rest, npz last.
Stops at the first failed push (for example "over its data quota") and says so.

Get the data back into a checkout of branch `figurines`:
    git lfs install; git fetch origin figurines-data
    git checkout origin/figurines-data -- "projects/<job>"      # one job (or a single file)

usage: python scripts/push_data.py [--dry-run] [--max-batches N] [--batch-gb 1.5]
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

R = Path(__file__).resolve().parents[1]
GD = R / ".git"
BR = "refs/heads/figurines-data"
TEXT = ["json", "txt", "md", "py", "sh", "log", "mtl", "sha256", "yaml", "yml", "csv", "tsv", "cfg", "ini", "xml",
        "html", "svg", "gitkeep", "scad"]
ATTR = ["projects/** filter=lfs diff=lfs merge=lfs -text", "archive/** filter=lfs diff=lfs merge=lfs -text"]
for e in TEXT:
    for x in (e, e.upper()):
        ATTR.append(f"*.{x} !filter !diff !merge")
ORDER = [  # (label, extensions); anything else goes in the last-but-one group
    ("text and photos", set(TEXT) | {"jpg", "jpeg", "webp", "gif", "heic", "pdf"}),
    ("Tripo and 3D models (glb)", {"glb"}),
    ("renders (png)", {"png"}),
    ("print files (3mf)", {"3mf"}),
    ("G-code, stl, zip, fonts", {"gcode", "stl", "zip", "ttf"}),
    ("obj, npy, blend", {"obj", "npy", "blend", "blend1"}),
    ("other", None),
    ("working meshes (npz)", {"npz"}),
]
ENV = dict(os.environ, GIT_INDEX_FILE=str(GD / "data_index"), GIT_LITERAL_PATHSPECS="1", GIT_TERMINAL_PROMPT="0")


def git(*a, inp=None, check=True):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *a], cwd=R, env=ENV, input=inp, capture_output=True)
    if check and r.returncode:
        raise SystemExit(f"git {' '.join(a[:3])} failed:\n{r.stderr.decode('utf-8', 'replace')[-2000:]}")
    return r


def setup():
    (GD / "info").mkdir(exist_ok=True)
    (GD / "info" / "attributes").write_text("\n".join(ATTR) + "\n", encoding="utf-8")
    if not (GD / "hooks" / "pre-push").exists():
        git("lfs", "install", "--local")


def todo():
    """Untracked files under projects/ and archive/ not yet in figurines-data (or changed since)."""
    tracked = set(git("ls-files", "-z").stdout.decode("utf-8", "replace").split("\0"))
    have = {}
    if git("rev-parse", "-q", "--verify", BR, check=False).returncode == 0:
        for ln in git("ls-tree", "-r", "-z", "--long", BR).stdout.decode("utf-8", "replace").split("\0"):
            if ln:
                meta, path = ln.split("\t", 1)
                have[path] = meta
    out = []
    for top in ("projects", "archive"):
        for dp, dn, fn in os.walk(R / top):
            dn[:] = sorted(d for d in dn if d != "__pycache__")
            for f in sorted(fn):
                p = Path(dp) / f
                rel = p.relative_to(R).as_posix()
                if rel in tracked or f.endswith((".pyc", ".pyo")):
                    continue
                try:
                    st = p.stat()
                except OSError:
                    continue
                if rel in have and st.st_mtime < LAST:
                    continue
                out.append((rel, st.st_size))
    return out


def group(files, batch):
    def rank(path):
        e = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
        for i, (_, ex) in enumerate(ORDER):
            if ex is not None and e in ex:
                return i
        return [i for i, (_, ex) in enumerate(ORDER) if ex is None][0]
    files = sorted(files, key=lambda t: (rank(t[0]), t[0]))
    batches, cur, size, lab = [], [], 0, None
    for path, s in files:
        r = rank(path)
        if cur and (size + s > batch or r != lab):
            batches.append((ORDER[lab][0], cur, size))
            cur, size = [], 0
        cur.append(path)
        size += s
        lab = r
    if cur:
        batches.append((ORDER[lab][0], cur, size))
    return batches


def drop_local_lfs(commit):
    n = 0
    for ln in git("lfs", "ls-files", "--long", commit).stdout.decode("utf-8", "replace").splitlines():
        oid = ln.split(" ", 1)[0]
        p = GD / "lfs" / "objects" / oid[:2] / oid[2:4] / oid
        if len(oid) == 64 and p.exists():
            p.unlink()
            n += 1
    return n


def main():
    global LAST
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-batches", type=int, default=0)
    ap.add_argument("--batch-gb", type=float, default=1.5)
    a = ap.parse_args()
    stamp = GD / "data_pushed_at"
    LAST = float(stamp.read_text()) if stamp.exists() else 0.0
    files = todo()
    batches = group(files, a.batch_gb * 1e9)
    print(f"{len(files):,} files, {sum(s for _, s in files) / 1e9:.2f} GB in {len(batches)} batches", flush=True)
    for i, (lab, paths, size) in enumerate(batches):
        print(f"  {i + 1:3d}. {lab}: {len(paths)} files, {size / 1e9:.2f} GB", flush=True)
    if a.dry_run:
        return
    setup()
    start = time.time()
    parent = git("rev-parse", "-q", "--verify", BR, check=False).stdout.decode().strip()
    if parent and not (GD / "data_index").exists():
        git("read-tree", BR)
    blob = git("hash-object", "-w", str(GD / "info" / "attributes")).stdout.decode().strip()
    git("update-index", "--add", "--cacheinfo", f"100644,{blob},.gitattributes")
    for i, (lab, paths, size) in enumerate(batches):
        if a.max_batches and i >= a.max_batches:
            break
        t0 = time.time()
        git("add", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", inp="\0".join(paths).encode("utf-8"))
        tree = git("write-tree").stdout.decode().strip()
        msg = f"Job data: {lab}, {len(paths)} files, {size / 1e9:.2f} GB (scripts/push_data.py)"
        c = git("commit-tree", tree, *(["-p", parent] if parent else []), "-m", msg).stdout.decode().strip()
        r = git("push", "origin", f"{c}:{BR}", check=False)
        if r.returncode:
            print(f"STOPPED at batch {i + 1} ({lab}): push failed:\n{r.stderr.decode('utf-8', 'replace')[-1500:]}",
                  flush=True)
            git("read-tree", parent) if parent else None
            sys.exit(1)
        git("update-ref", BR, c)
        parent = c
        freed = drop_local_lfs(c)
        print(f"  pushed {i + 1}/{len(batches)} {lab}: {len(paths)} files, {size / 1e9:.2f} GB in "
              f"{(time.time() - t0) / 60:.1f} min ({size / 1e6 / max(time.time() - t0, 1):.1f} MB/s); "
              f"{freed} local LFS copies removed", flush=True)
    stamp.write_text(str(start))
    print("DONE", flush=True)


LAST = 0.0
if __name__ == "__main__":
    main()
