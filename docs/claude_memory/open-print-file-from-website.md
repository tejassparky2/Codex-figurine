---
name: open-print-file-from-website
description: Website tracker never stores 3D files; its "Open 3D model" link opens the file on the owner's PC through docs/print_files.json
metadata:
  type: project
---

Owner 2026-12-17: "I don't want to save 3d model in website ... I click open 3d model it lands me on correct file on my pc so i can print". The print / ship tracker goes in the website admin (built by the website session); he marks printed / shipped there and fills ship dates and base text, and we read it to know what is printed and what is next.

**Why:** no files on the website server, one place for orders, he does not want to ask us what is next.

**How to apply:**
- Owner 2026-12-17: "I only need you to send print ready file after my approval not still fixing files". Send, list or link a print file ONLY when it is finished, every check has passed AND he approved the colours. Files still being fixed or checked are never sent, listed or linked: show pictures and say what is being fixed.
- `docs/print_files.json` (key `job/piece`, file, printer) holds only such files. Not approved, or a fault found later: set `file` to null with a `hold` reason at once. Then run `python scripts/open_print_file.py check`.
- Links: `y3dprint://open/<key>` (slicer), `y3dprint://show/<key>` (folder). Switched on in Windows 2026-12-17 and tested; after moving the repo or the venv run `register` again from a normal terminal (the app's own HKCU is a private copy). `unregister` switches them off.

See [[slice-only-after-approval]], [[leak-check-every-print-file]], [[no-open-rows-before-sending]].

Owner 2026-12-17: "In website seperate parts of same figurine should be in 1 group not seperate": one card per figurine, its parts (figure, base, seat, pot) as rows inside it.
