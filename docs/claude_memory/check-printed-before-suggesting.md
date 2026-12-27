---
name: check-printed-before-suggesting
description: "Before suggesting what to print next, check what is already printed (website queue status + owner photos), never only print_files.json"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-20T18:17:59.341Z
---

Owner 2026-12-21 (photo of printed bases): "krishna base already printed and beach couple too why you keep forgetting".

**Why:** I suggested printing bases that were already done; print_files.json lists files, not print state.

**How to apply:** before any "what next on U1/A1" answer, read the website print-queue status (printed / printing) and the latest SESSION_LOG print lines; only suggest pieces not yet printed. When the owner says a piece is printed, mark it on the website at once ([[mark-prints-on-website]]).

**Also before saying "everything is printed" (27 Dec 2026, coder base: "Base of coder man not printed why you hallucinate"):** I took a black disc in a photo for the base, while the website piece still said ready and my own log said "not known". Read the status of every piece of the order first; a photo is no proof; unknown = say "I don't know, is it printed?".
