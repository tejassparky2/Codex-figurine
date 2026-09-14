# Agent skills

These four skills belong at `figurines/.claude/skills/` so Claude picks them up
automatically. They were delivered here because the remote file bridge refuses
to write into a `.claude` directory.

One manual step, from inside `figurines/`:

    # PowerShell
    New-Item -ItemType Directory -Force .claude | Out-Null
    Move-Item skills .claude\skills

    # bash / WSL
    mkdir -p .claude && mv skills .claude/skills

| Skill | Covers |
|---|---|
| `pixar-figurine-render` | Stages 1-2: photo -> renders -> review PDF. Stops at the approval gate. |
| `figurine-colorize` | Stages 3-5, per-vertex colouring. The default colour path. |
| `figurine-blockcolor` | Stage 4 alternative: one flat colour per geometric part. |
| `figurine-split` | Stage 6: split a painted model to fit a slot budget. |
