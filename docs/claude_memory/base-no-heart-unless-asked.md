---
name: base-no-heart-unless-asked
description: Display bases / plaques get the quote text only; add a heart (or any ornament) only when the owner asks
metadata:
  node_type: memory
  type: feedback
  originSessionId: 7166c202-1431-4dab-a0f5-0d545907a58d
  modified: 2026-11-26T08:47:37.009Z
---

Name/quote bases and plaques carry the text only. No heart unless the owner explicitly asks for one.

**Why:** 2026-11-26, family #00025 base "ONE YEAR OF US THREE". I copied the red heart from the Pretty Little Forever base and the owner said "remove heart only add heart when i say".

**How to apply:** build bases with no heart and no other ornament by default, so the plaque prints in just black and white (T1/T2). `projects/family_portrait_compare/base/build_base.py` has `SHOW_HEART = False`; turn it on only on request. Related: [[always-four-side-turnaround]].
