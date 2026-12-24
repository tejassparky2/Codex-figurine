---
name: printed-connectors
description: "owner 2026-12-24: glued pieces get a connector printed ON the piece (plug) and a matching slot in the other part, never loose connectors or filament bits"
metadata:
  type: feedback
---
A loose piece that is glued (thing held in a hand, small part) has its connector as part of the piece, like the plug connector of the slicer's cut tool; the other part has the slot.

Owner 2026-12-24 (order 55), after filament pins and then separate printed keys: "Why the connectors printing seperate i want them print together so i can glue slide in hand and it fits and stays perfectly please see how slicer connectors works".

**Why:** nothing to cut, sort or lose; he puts glue in the slot and slides the piece in.

**How to apply:** tab about 6 mm wide, 3 mm deep, printed flat with the piece or with a 45 degree underside (no support); slot 0.22 mm bigger all round (0.15 left only 0.06 as printed; test with scripts/qa/printed_plug.py), along the way the piece goes in, at least 1 mm of plastic round it (`projects/coder_six_arms_order55/ready/v5/h3_tabs.py`). Hands: count 5 fingers over front AND back. When one printer slot is used for two colours, say with the file that the slicer shows only the first colour. Related: [[glue-is-super-glue]], [[glue-fit-before-ready]], [[fix-hands-add-finger]].
