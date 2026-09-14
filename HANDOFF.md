# Live test — how to run it, and why it can't run from Cowork

## What's blocking Cowork

This pipeline was built in a Cowork cloud sandbox. All egress from that sandbox
goes through a mandatory proxy that only reaches an allow-listed set of hosts,
and the sandbox cannot reconfigure or bypass it. Measured from inside:

| Host | Result |
|---|---|
| `pypi.org`, `files.pythonhosted.org` | `403` — blocked |
| `queue.fal.run`, `fal.run` | CONNECT rejected (organization policy) |
| `api.tripo3d.ai`, `openapi.tripo3d.ai` | CONNECT rejected (organization policy) |
| `raw.githubusercontent.com` | CONNECT rejected |

That is an organization-level network policy (Organization settings → Cowork),
not a bug and not something a session can work around. It is also why the build
avoids `trimesh` and `fal-client` as hard dependencies: neither could be
installed to test against.

The Linux workspace that would normally give Claude a shell on this PC is also
down — a Windows update released 8 September prevents it from reaching your
files. **Claude Code is unaffected**, which is why it is the right tool for the
live run.

## Option A — Claude Code (recommended)

Claude Code runs on this machine with a real shell and your normal internet, so
there is nothing to work around.

```powershell
cd $HOME\Documents\figurines
claude
```

Then give it:

> Run the live end-to-end test. Start with `python scripts\live_test.py --stage 12`,
> show me the review PDF, and stop at the approval gate.

The four skills in `.claude/skills/` load automatically once you've done the
one-time move described in `README.md`, so Claude Code picks up the whole
procedure — including every trap — without being told.

## Option B — just double-click

No Claude involvement needed.

1. **`RUN_LIVE_TEST.bat`** — installs dependencies, runs the 25 offline checks,
   then Stages 1–2 against the real fal.ai API. Costs cents. Stops at the
   approval gate. Writes `projects\livetest\review.pdf`.
2. Open the PDF, pick an option, copy that PNG from
   `projects\livetest\renders_fixed\` into `projects\livetest\approved\`.
3. **`RUN_LIVE_TEST_STAGE3.bat`** — Stages 3–6. **Spends Tripo credits**
   (~35/model). Refuses to start if `approved\` is empty.

Both windows stay open so you can read the output. Everything is also logged to
`projects\livetest\live_log.txt`.

## About the test photo

`live_test.py` uses whatever images are already in `projects\livetest\input\`.
If that folder is empty it generates a synthetic portrait of a fictional person
via GPT-Image-2, so the pipeline can be exercised without involving a real
person's likeness. **To test with a real photo, drop it into
`projects\livetest\input\` before running** — one photo per person.

Add `--group` to also exercise `extract_people.py` on a generated two-person
photo.

## Your API keys

They are in `.env` in this folder, which `.gitignore` excludes. The scripts read
it directly, so no `source .env` is needed on Windows. Rotate them whenever you
like — nothing else stores them.

- fal.ai keys: <https://fal.ai/dashboard/keys>
- Tripo keys: <https://platform.tripo3d.ai/api-keys>

## What has and hasn't been tested

**Verified offline, 25/25 passing** (`python scripts\selftest.py`) — the 3MF
read/write round trip in both encodings, GLB parsing and texture sampling, the
whole Stage 4 colour path, `--black-chroma` measurably reducing black
(41.5% → 14.6% on a fixture built to reproduce the ambient-occlusion defect),
`--open` removing thin bands while keeping thick ones, the part-space→mm global
affine recovering a rotated up-axis at 0.0000 mm with 100% verbatim paint
transfer, the bare-3MF hard stop, and `verify_3mf.py` rejecting a file with an
emptied `<build>`.

**Not yet exercised against the live APIs** — every fal.ai call (background
removal, the two render passes, detection) and every Tripo call (image→model,
convert, segment, complete). The request shapes come from the current published
API docs, but no response has been seen yet. Two specifics to watch on the
first run:

- **Tripo quick upload.** `tripo.py` posts to `POST /v2/openapi/upload` with
  multipart field `file` and accepts `image_token`, `file_token` or `token`
  back. This is the one endpoint I could not confirm from live documentation.
- **Bambu `paint_color` codes.** `mesh3mf.PAINT_CODES` maps slot 1..N to
  `4, 8, 0C, 1C, 2C, …`. If Bambu Studio shows the wrong filament per region on
  the first painted file, check that table against a project Bambu saved itself.
  `split_painted_3mf.py` never assumes it — it reads the codes out of the file.

If either needs correcting, the fix is a few lines and the rest of the pipeline
is unaffected.
