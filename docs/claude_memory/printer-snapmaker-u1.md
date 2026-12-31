---
name: printer-snapmaker-u1
description: "Target printer is a Snapmaker U1 (4 toolheads, up to 5 colours), not a Bambu — but the whole figurines pipeline is written against Bambu Studio."
metadata: 
  node_type: memory
  type: project
  originSessionId: 3200e43f-080b-461c-982d-3d9fc707e388
  modified: 2026-09-13T10:37:44.253Z
---

The figurines pipeline targets a **Snapmaker U1: 4 toolheads, up to 5 colours**
(stated by the user 13 Sep 2026). So the colour budget for a model is **5
filaments**, and Stage 6 splitting is only needed above that.

**Why this matters:** the pipeline's colour encoding is Bambu-specific —
`mesh3mf.PAINT_CODES` (`4, 8, 0C, 1C, 2C, …`), `Metadata/project_settings.config`,
and the `colorgroup_to_painted.py` project layout are all Bambu Studio
conventions. The docs, CLAUDE.md and `docs/auto_coloring.md` all say "Bambu"
throughout and assume it.

**How to apply:** default `--palette` to 5 colours, not 4 and not 6. Don't
propose a Stage 6 split for a 5-colour model — it is within budget and the spec
says not to. When handing off a file, give the **OBJ+MTL as the slicer-agnostic
fallback** alongside the 3MF, since Snapmaker's slicer is an OrcaSlicer fork and
Bambu-format compatibility has never actually been tested here. If a slicer
shows the wrong filament per region, suspect `PAINT_CODES` before the mesh.

Related: [[figurines-live-api-status]]

- The owner bought his U1 from Robocraze, Bengaluru (said 2026-12-31). Warranty claims go to Robocraze; terms read that day: https://robocraze.com/pages/after-sale-support (Snapmaker tab) and https://wiki.snapmaker.com/en/FAQ/u1/U1_Warranty_Policy. Purchase date not known yet.
