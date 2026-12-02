# Multi-view input set for regenerating the whole couple

The 150 mm body was generated from ONE front-facing image. Everything still
wrong with it traces back to that: the back is invented and does not match the
client's art, the sherwani carries maroon bleed, and the neck seam exists only
because a better head had to be grafted onto that body.

These are the widest-spread views from the 13 supplied on 16 Nov 2026:

| file | view |
|---|---|
| `v06.png` | front, both faces clear |
| `v01.jpg` | front-left three-quarter |
| `v03.png` | right / back-right |
| `v04.png` | back, groom's dupatta over the cream kurta |
| `v10.png` | back-left |
| `v07.png` | face close-up (facial reference, not a body view) |

All full-body views are 1024x1536, white background, subject ~1475 px tall, so
they are already consistent in scale and need no preprocessing.

Generating the couple in ONE pass removes the join entirely -- there is no
bust to graft, so there is no seam to reconcile.

The Tripo API key in `.env` returns HTTP 403, so this has to go through the web
account in Chrome, which held 555 credits after the first regeneration.
