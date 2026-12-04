---
name: gpu-render-nvidia
description: moderngl renders ran on the Intel UHD iGPU; the e3d venv sitecustomize.py now forces the RTX 3050 (SHIM_MCCOMPAT) — keep it, and keep the EGL shim in the same file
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
- No torch / cupy / numba in the venv: numpy work stays on the CPU (12 threads). Crop to a local submesh instead.

**Why:** owner 2026-12-05 "use gpu to speed up or any effetive methods" during the couple r6 round.
**How to apply:** if renders look slow, check GL_RENDERER first; if a venv is rebuilt, recreate sitecustomize.py
with both parts.
