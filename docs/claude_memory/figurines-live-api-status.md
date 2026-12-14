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

**Downloads (2026-12-05):** use Chrome (Claude in Chrome) for Tripo Studio exports: it saves straight to Downloads.
The in-app browser pane opens a Windows Save dialog Claude cannot click. A Studio re-export of the same task gives
the same mesh (same face count) but DIFFERENT file bytes (new sha1), so keep the owner's ORIGINAL downloads: the white
tee original was still in Downloads and matched its JOB.lock sha1. Tripo Studio MCP (msapi.tripo3d.ai/mcp, OAuth,
added 2026-12-05 at user scope + plugin tripo-studio-mcp) uses the SAME Studio credits; no free retries via MCP;
exports of own models cost no credits (plan limits). Owner must sign in once via /mcp.

2026-12-15 (owner, with a Tripo newsletter screenshot): the Tripo Studio MCP uses the STUDIO SUBSCRIPTION credits, NOT API credits ("that other session was wrong"). So the MCP works where the API key 403s. The tripo MCP server is configured but needs sign-in via /mcp before its tools load. Prefer the MCP over clicking Studio in Chrome; every spend still needs the owner OK.
