import hashlib

from recolour import *

def label_image(z):
    V, F, L = (z[k] for k in ("v", "f", "l"))
    look = rv.Look(V, F, L)
    ids, _ = look.ids(O - 3 * B, 17, 0, 0, 1100, 900)
    return np.where(ids >= 0, L[np.maximum(ids, 0)], -1)


def main():
    source = WORK / "figure_a10.npz"
    with source.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    assert sha == "23fbe9ac728b316bcc5bbb0443c43772bcf1de36fb25f6d6a46f17087fe8cb62"
    z = np.load(source)
    f = np.load(HERE / "figure_codex.npz")
    assert f.files == z.files
    assert np.array_equal(z["v"], f["v"][:len(z["v"])])
    assert set(np.unique(f["l"])) == set(np.unique(z["l"]))
    assert len(f["f"]) == len(f["l"])
    old, new = label_image(z), label_image(f)
    old_cc, _ = ndi.label(old == WHITE)
    new_cc, _ = ndi.label(new == WHITE)
    y, x = np.indices(old.shape)
    audit = {}
    for name, cx, cy in (("viewer-left", 374, 332), ("viewer-right", 793, 352)):
        old_spot = old_cc == old_cc[cy, cx]
        new_spot = new_cc == new_cc[cy, cx]
        assert old_cc[cy, cx] > 0 and new_cc[cy, cx] > 0
        assert 1200 < old_spot.sum() < 2800
        assert np.array_equal(old_spot, new_spot), (name, int((old_spot != new_spot).sum()))
        audit[name] = {"unchanged catchlight pixels": int(old_spot.sum())}
    # These patches lie well inside the part, independently of the cut curves.
    fixtures = [
        ("left owner-circled white", 210, 326, 6, WHITE),
        ("right owner-circled wing", 910, 354, 3, BLACK),
        ("left outer sclera", 210, 376, 8, WHITE),
        ("right outer sclera", 847, 383, 5, WHITE),
        ("left lower lash", 171, 408, 2, BLACK),
        ("right lower lash", 860, 448, 2, BLACK),
        ("skin at right spike tip", 918, 304, 3, SKIN),
    ]
    for name, cx, cy, r, expected in fixtures:
        region = (x - cx)**2 + (y - cy)**2 <= r*r
        seen = new[region]
        assert np.all(seen == expected), (name, np.unique(seen, return_counts=True))
        audit[name] = {"old labels": np.unique(old[region]).tolist(), "new label": int(expected), "pixels": int(region.sum())}
    off = ~(((x > 122) & (x < 448) & (y > 195) & (y < 485))
            | ((x > 629) & (x < 937) & (y > 232) & (y < 499)))
    audit["other front pixels changed"] = int((old[off] != new[off]).sum())
    assert audit["other front pixels changed"] <= 5
    assert Image.open(HERE / "face_front.png").size == Image.open(WORK / "renders/a10_face_front.png").size == (1100, 900)
    audit["source sha256"] = sha
    (DIAG / "render_checks.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()

