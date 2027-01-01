---
name: confirm-size-website-and-owner
description: Every order, before any print starts - read the order on the website again (cm, base text, need date) AND confirm the cm with the owner; never pick a size myself
metadata:
  type: feedback
---

Owner 2 Jan 2027: "You should have confirmed with website and me the cm before print they paid for 15cm why I give them 13cm", "please save this as rule", "Please for every order check with website and with me".

**Why:** order 64 (family of 4) was paid as 15 cm at 15:39 on 1 Jan; I had looked at the website at 15:34 (not there yet), planned 130 mm because of the date, never looked again and started the 13 cm father. About 2 h of printing and the filament were lost in an urgent order.

**How to apply:** run `scripts/pull_orders.py` at the start of a job AND right before every print start; say "order N: website says X cm, base text Y, needed by Z, I print X cm, OK?" and wait for the yes. Checker row `size-web` in `docs/OWNER_PRINT_RULES.json` fails every file without it. A smaller size to save time is the owner's decision only. See [[new-orders-pull-from-website]], [[sizes-130-150-180]], [[owner-rules-checker]].
