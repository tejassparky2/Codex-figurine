---
name: pull-new-orders-from-website
description: Every new order - pull its size, base text and reference render from the website API with scripts/pull_orders.py; never ask the owner for them
metadata:
  type: feedback
---

Owner 2026-12-22: "from now when new order comes always pull size and reference render for model from website api".

**Why:** the website order already holds the size, the base text and the customer-approved render; asking him or waiting for him to paste the picture costs him time.

**How to apply:** `python scripts/pull_orders.py` (from the repo, e3d python) saves each new order to `projects/_new_orders/order_<N>/` (order.json + render). Use its mm for `fig.py init --height`. Also compare "customer needs it by" with the ship date and tell him when shipping is on or after the need date. The Tripo spend still needs his yes per order. See [[base-text-from-website]], [[website-latest-files]].
