"""Gentle detail pass for upscaled art before Tripo (2026-12-14, couple art 4K).

Sharpens edges and small features (eyes, lashes, jewellery filigree, stones, hair waves) WITHOUT redrawing:
  1. (off by default) local contrast: CLAHE on L at --clahe-mix. 0.35 darkened under-eye shading on the couple art
     (Tripo would carve eye bags), so the default is 0;
  2. unsharp mask on L (sigma --sigma px, --amount), with a threshold so flat skin and cloth stay smooth;
  3. the white background stays pure white (near-white, low-chroma pixels are not touched).
CPU only, a few seconds. Usage:
  python scripts/detail_enhance.py in.png out.png [--amount 0.8 --sigma 2.0 --clahe-mix 0]
"""
import argparse
import cv2
import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--amount", type=float, default=0.8)
    ap.add_argument("--sigma", type=float, default=2.0)
    ap.add_argument("--threshold", type=float, default=1.5, help="L units; smaller differences are not sharpened")
    ap.add_argument("--clahe-mix", type=float, default=0.0, help="0 = off; 0.35 darkened under-eye shading (eye bags for Tripo)")
    ap.add_argument("--clahe-clip", type=float, default=1.6)
    a = ap.parse_args()

    bgr = cv2.imread(a.src, cv2.IMREAD_COLOR)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    L = lab[..., 0].astype(np.float32)
    tiles = max(4, round(max(bgr.shape[:2]) / 256))
    cl = cv2.createCLAHE(clipLimit=a.clahe_clip, tileGridSize=(tiles, tiles)).apply(lab[..., 0]).astype(np.float32)
    L2 = (1 - a.clahe_mix) * L + a.clahe_mix * cl
    blur = cv2.GaussianBlur(L2, (0, 0), a.sigma)
    d = L2 - blur
    d = np.where(np.abs(d) < a.threshold, 0, d)
    L3 = np.clip(L2 + a.amount * d, 0, 255)
    chroma = np.hypot(lab[..., 1].astype(np.float32) - 128, lab[..., 2].astype(np.float32) - 128)
    bg = (L > 245) & (chroma < 6)
    bg = cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 1.5)
    L4 = bg * L + (1 - bg) * L3
    lab[..., 0] = np.round(L4).astype(np.uint8)
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    cv2.imwrite(a.dst, out)
    print(f"{a.src} -> {a.dst} {out.shape[1]}x{out.shape[0]}")


if __name__ == "__main__":
    main()
