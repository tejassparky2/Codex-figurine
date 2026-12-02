---
name: figurines-live-api-status
description: The figurines Tripo API key returns 403; generation goes through the web account in Chrome instead
metadata:
  type: project
---

**The `TRIPO_API_KEY` in `.env` returns HTTP 403 Forbidden** (checked against
`/v2/openapi/user/balance`, 16 Nov 2026). The headless path in
`scripts/image_to_3d.py` and `scripts/tripo.py` cannot be used.

Credits live on the **web account** (`tejassparky`) at studio.tripo3d.ai, which
had 610 before and 555 after one generation at 55 credits. So generation is
driven through Chrome: upload on the studio home page, settings already at
Ultra Mesh Quality / 4K texture / triangle topology / 2 M polycount / Remove
Lighting on, then Export as **GLB** (OBJ exports can arrive without the .mtl).

fal.ai calls for Stages 1-2 have not been re-checked since.

**Why:** two separate credit pools; an API 403 does not mean the account is out.

**How to apply:** do not try the API first. Open Chrome, check the credit
figure in the header, and record every task id to disk immediately -- Tripo has
no task-listing endpoint. See `projects/tripo_body_join/regen/tasks.json`.
