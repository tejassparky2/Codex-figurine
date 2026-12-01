# Agent skills

Four skills, loaded automatically from `figurines/.claude/skills/`. Since 2026-12-02 they describe the default
workflow and point at `docs/RULES.md` for every owner rule:

`JOB.yaml -> intake -> plan -> colour -> contacts pre -> crease cut -> contacts post -> specks -> soles -> parts
-> export -> gate -> preview -> base`

| Skill | Covers |
|---|---|
| `pixar-figurine-render` | JOB.yaml and the art: photo -> render -> art checklist -> review. Stops at the approval gate. |
| `figurine-colorize` | The default job after approval, from intake to the base. Start here. |
| `figurine-blockcolor` | Designed edges and flat blocks: contacts and face primitives (free); Tripo segmentation as the paid fallback. |
| `figurine-split` | The end of a job: soles, per-person parts, export with the pause plan, gate, previews, base. |

Tools, measurements and limits: `pipeline/README.md`. Design: `docs/WORKFLOW_V2.md`.
The old P1/P2 texture-router path is retired to `scripts/legacy/` (stubs keep it runnable).
