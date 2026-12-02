---
name: chatgpt-side-views-lose-pose
description: "For couples turned toward each other, ChatGPT \"turntable\" side views re-pose them facing the same way; check every view against the front, and use front + back only for such poses"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 09f8783b-2c19-4dc1-befb-3e4947af5e67
  modified: 2026-11-26T10:16:20.482Z
---

ChatGPT's "same bust turned 90 degrees" side views keep the faces and clothes but often re-pose a couple. Two people turned toward each other (a garland exchange, a forehead kiss) come back as two profiles facing the same way, one behind the other.

**Why:** on 2026-11-17 the user caught it on the garland-exchange bust ("when rotating the pose positing getting change see 1st photo position not in other photos"). That Tripo run (task 7576ca81) still kept the front pose, because Tripo weights the front heavily, but the input was contradictory.

**What works (user's method, confirmed 2026-11-17):** one fresh chat per view, attach only the approved front, prompt in plain short words: "Rotate to right side and give me right side view of this". Long turntable prompts re-posed the couple. Two small fixes were still needed: the left view came back facing the same way as the right, so add "Bride side near camera, both faces looking right. Same pose". The back view added a hug, so add "Same pose, don't add any hug". Check: in a left view the faces point to image-right; in a right view they point to image-left.

**Back views swap who hugs whom (2026-11-26, army/doctor couple):** in the photo and the front, HER right arm goes behind HIS back, with her hand showing at his far waist. ChatGPT's back view instead put HIS arm round HER waist and dropped her arm entirely. Tripo followed the back view in both the H3.1 and H3.5 runs: the model has his arm around her, and only a stray hand of hers stuck to his side at the front. The owner caught it: "where is girl other hand??". Trace every arm, hand to shoulder, from the front through to the back view.

**How to apply:** before uploading to Tripo, put the 4 views side by side and check that the side views show the SAME body angles as the front: who faces whom, where the arms are. If the pose is anything but both facing the camera, give Tripo front + back only, or front alone, rather than wrong sides. Related: [[bride-hair-jasmine-veni]], [[previews-in-slicer-colours]].
