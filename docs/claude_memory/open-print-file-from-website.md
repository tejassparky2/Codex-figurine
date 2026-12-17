---
name: open-print-file-from-website
description: Website tracker never stores 3D files; its "Open 3D model" link opens the file on the owner's PC through docs/print_files.json
metadata:
  type: project
---

Owner 2026-12-17: "I don't want to save 3d model in website ... I click open 3d model it lands me on correct file on my pc so i can print". The print / ship tracker goes in the website admin (built by the website session); he marks printed / shipped there and fills ship dates and base text, and we read it to know what is printed and what is next.

**Why:** no files on the website server, one place for orders, he does not want to ask us what is next.

**How to apply:** for every new or replaced READY / base file, update `docs/print_files.json` (key `job/piece`, file, printer, optional `hold` reason) and run `python scripts/open_print_file.py check`. Put `hold` on a file as soon as a fault is found; remove it when the fixed file is in place. Links: `y3dprint://open/<key>` (slicer) and `y3dprint://show/<key>` (folder). See [[leak-check-every-print-file]], [[paint-fix-patch-ready]].
