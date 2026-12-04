---
name: gpu-render-nvidia
description: ALWAYS use GPU + all CPU threads (scripts/speed.py: CuPy, Numba, pmap, crop/splice); renders forced to the RTX 3050 by the e3d sitecustomize.py (also holds the EGL shim)
metadata:
  type: project
---

The PC has an NVIDIA RTX 3050 Laptop GPU (4 GB) and an Intel UHD iGPU. Until 2026-12-05 every moderngl render
(pipeline/render.py, intake.Ortho, rt.py, preview_sheets, autocheck views) ran on the Intel UHD.

- Fix: `C:\Users\tejas\.venvs\e3d\Lib\site-packages\sitecustomize.py` sets `SHIM_MCCOMPAT=0x800000001` (NVIDIA
  Optimus shim) at interpreter start, before the OpenGL driver loads. Check:
  `python -c "import moderngl;print(moderngl.create_standalone_context().info['GL_RENDERER'])"` -> NVIDIA.
- The Windows per-app GPU preference (HKCU DirectX UserGpuPreferences, GpuPreference=2) does NOT work for OpenGL on
  this laptop: tried, still Intel, entries removed.
- The SAME sitecustomize.py also holds the Codex EGL shim (drops backend='egl' on win32) [[codex-figurine-repo]].
  2026-12-05 it was overwritten by mistake and restored from the 2026-11-18 transcript: always read it before editing.
- Measured: groom part (3.4 M faces) scene build 0.2 s, 8 close-ups at 700 px 0.8 s.
- 2026-12-05 installed in e3d (numpy pinned 2.3.3 via -c): cupy-cuda13x[ctk] 14.2 (driver 621.24, CUDA 13.5) and
  numba 0.68.1. Measured on the groom (3.37 M faces): face geometry numpy 0.683 s -> CuPy 0.014 s; boundary pass
  numpy 0.258 s -> Numba 12 threads 0.028 s. Shared helper scripts/speed.py (xp, face_geometry, crop/splice, pmap,
  njit_parallel; falls back to numpy). RULES 8.6.
- Owner 2026-12-05: "You can install on gpu just use both cpu and gpu effectively always to speedup".

**Why:** owner 2026-12-05 "use gpu to speed up or any effetive methods" during the couple r6 round.
**How to apply:** if renders look slow, check GL_RENDERER first; if a venv is rebuilt, recreate sitecustomize.py
with both parts.
