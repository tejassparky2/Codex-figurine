---
name: colour-checkpoint
description: Fixed point of the colouring (2 Jan 2027, tag colour-2027-01-02); every change to a colour tool is tested against it with scripts/checkpoint_colour.py
metadata:
  type: project
---

Owner 2 Jan 2027: "Our coloring has came very far and very good compared with previous one where we do 1 models days and still not perfect make a checkpoint on current version".

**Why:** he wants to be able to go back, and that a later "improvement" never makes the colouring worse without being seen.

**How to apply:** after any change in `scripts/auto`, `scripts/qa` or `pipeline` that touches colour: `python scripts/checkpoint_colour.py test colour-2027-01-02` (about 5 min); WORSE = take the change back. Document: `docs/checkpoints/COLOUR_2027-01-02.md`. Reference models are local only: `archive/checkpoints/colour-2027-01-02/` (494 MB), never delete or overwrite them, also not in a clean-up. A better version gets a new name. Method itself: [[fast-colour-method]].
