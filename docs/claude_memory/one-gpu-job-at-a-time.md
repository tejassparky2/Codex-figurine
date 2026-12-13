---
name: one-gpu-job-at-a-time
description: Only ONE AI upscale (or other heavy GPU job) at a time; two 4x Real-ESRGAN runs froze the owner's PC (2026-12-14)
metadata:
  type: feedback
---

Run only one AI upscale at a time on the owner's PC. On 2026-12-14 two whole-image 4x Real-ESRGAN runs at once
(1024x1536 -> 4096x6144 each) froze it. The owner said "Don't run 2 upscale ai at once pc will slow down", then
"Pc freezing", then "Only run 1 upscale at a time".

**Why:** an RTX 3050 laptop GPU plus shared RAM. A whole-image 4x pass spills into system memory, and two of them
lock up the desktop.

**How to apply:**
- Use `scripts/upscale_art.py`. It is tiled (256 px), runs in fp16, caps the output at 3400 px, and holds a lock file
  that refuses a second run (exit 3).
- Never put an upscale in the background while another GPU job is running.
- Stop any orphaned children before rerunning: [[taskstop-leaves-children-windows]].
- Related: [[pc-memory-crashes]], [[gpu-render-nvidia]].
