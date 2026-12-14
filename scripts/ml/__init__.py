"""scripts/ml: the ONE shared learning module for the colour tools (owner 2026-12-14: "Keep training our script with
intelligent like ml").  features.py (per-face mesh + texture features, mm scale), colour_model.py (learned per-face
colour unary for scripts/auto/auto_colour.py --ml), fault_ranker.py (learned ranking of scripts/qa/wrong_colour.py
findings, --ml), data.py (the owner-approved training registry, read-only), train.py (build / leave-one-figurine-out
/ fit).  Model files live in scripts/ml/models/ (generated, never pushed; listed in docs/DATA_MANIFEST.md)."""
