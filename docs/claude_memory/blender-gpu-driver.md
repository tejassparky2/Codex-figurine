---
name: blender-gpu-driver
description: Blender 5.3 Cycles needs NVIDIA driver >= 580; on 577 it silently rendered on CPU. Fixed 2026-11-17 (driver 621.24)
metadata:
  node_type: memory
  type: project
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-17T05:13:13.953Z
---

Blender 5.3 Cycles needs NVIDIA driver >= 580; the RTX 3050 Laptop has 577.00 (checked 2026-11-17). Cycles still prints the OPTIX device and our scripts log "rendering on OPTIX", but `has_active_device()` is False and every render runs on the CPU (GPU 0% in nvidia-smi). That is why "GPU made no difference" in the barista job.

**Why:** a hero at 220 samples is ~5 min and a turnaround ~4 min/view on CPU.
**How to apply:** check `blender -b --factory-startup --debug-cycles` for "CUDA driver version 580 or above is required" before blaming scene setup. The driver update is the user's to do (system change). Until then use HERO_SAMPLES ~100 with denoising. Mesh build in hero.py/sheet.py now uses numpy foreach_set (2 s instead of minutes). Related: [[hero-render-recipe]], [[always-four-side-turnaround]].


**Update 2026-11-17:** user installed driver 621.24 (the GeForce Experience express install failed first; the standalone installer worked). `has_active_device()` is now True and OPTIX renders. If renders seem slow again, re-check the driver before anything else.
