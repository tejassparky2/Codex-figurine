---
name: taskstop-leaves-children-windows
description: "On this Windows machine, stopping a background Bash task leaves its bash/python children running — they keep writing pipeline files and corrupt the next run"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-17T19:53:04.848Z
---

On this Windows machine, TaskStop on a background Bash task stops only the outer shell. The child `bash.exe` and `python3.13.exe` processes (repair.py, filament_color.py and so on) keep running. They then overwrite the next run's `bust_r.npz`.

**Why:** on 2026-11-18 the user changed the pixar couples from 120 to 150 mm in the middle of a run. I stopped the run and restarted it. Orphans from the old runs wrote a 120 mm `bust_r.npz` over the new 150 mm one, and the files showed "Device or resource busy". Two restarts were mixed together before I found the cause.

**How to apply:** after stopping a pipeline run, list leftover processes before restarting:
`Get-CimInstance Win32_Process | ? { $_.CommandLine -match 'repair\.py|orient\.py|prep_glb|filament_color|<script>' }`
Stop them with Stop-Process, then clear the print folder and run again. Better still, avoid stopping a run part-way: when a parameter changes, let it finish and rerun.
