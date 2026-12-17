"""partmap_masks.py: the 2D mask plug-ins of scripts/auto/partmap.py.  Runs in the TORCH venv (the e3d venv has no torch):

    C:/Users/tejas/.venvs/partfield/Scripts/python.exe scripts/auto/partmap_masks.py sam3 VIEWS_DIR PROMPTS.json [--model DIR] [--thr 0.4]
    C:/Users/tejas/.venvs/partfield/Scripts/python.exe scripts/auto/partmap_masks.py sam2 VIEWS_DIR [--points 24]

VIEWS_DIR holds views.json + <name>.png written by partmap.py.  Output per view: <name>_<source>.npz with
  bits  (n, H*W/8) uint8 packed masks     score (n,)     label (n,) palette index or -1 (sam2: no names)
  prompt (n,) the text that found it (sam3)
sam3  text prompts, `transformers` Sam3Model in half precision, weights ONLY from a local folder
      (default C:/Users/tejas/models/facebook_sam3: config.json, model.safetensors, processor + tokenizer files).
      One image at a time, image encoded once, at most --cap masks per prompt (many masks at once is what overflows 4 GB).
sam2  SAM 2.1 (facebook/sam2.1-hiera-tiny, Apache-2.0) with a grid of point prompts: class-agnostic masks.
PROMPTS.json: {"labels": {"black": {"prompts": ["hair", "beard", "eyeglasses"]}, "skin": {"prompts": ["face", ...]}}, "names": [palette order]}
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

SAM3_DIR = "C:/Users/tejas/models/facebook_sam3"


def save(path, masks, score, label, prompt):
    """written to a side file and renamed, so partmap.py can read each view the moment it is complete"""
    import os
    m = np.asarray(masks, bool).reshape(len(masks), -1) if len(masks) else np.zeros((0, 8), bool)
    tmp = str(path) + ".part.npz"
    np.savez_compressed(tmp, bits=np.packbits(m, axis=1), score=np.asarray(score, np.float32), label=np.asarray(label, np.int16),
                        prompt=np.asarray(prompt, dtype="U64"), shape=np.asarray(masks.shape[1:] if len(masks) else (0, 0)))
    os.replace(tmp, path)


def run_sam3(a):
    import torch
    from transformers import Sam3Model, Sam3Processor
    P = json.loads(Path(a.prompts).read_text())
    names = P["names"]
    todo = [(names.index(lab), t) for lab, d in P["labels"].items() if lab in names for t in d.get("prompts", [])]
    dt = torch.bfloat16 if a.dtype == "bf16" else torch.float16
    t0 = time.time()
    proc = Sam3Processor.from_pretrained(a.model, local_files_only=True)
    model = Sam3Model.from_pretrained(a.model, local_files_only=True, torch_dtype=dt, low_cpu_mem_usage=True).eval()
    model = model.to("cuda")
    print(f"sam3 loaded in {time.time() - t0:.0f} s as {a.dtype}; VRAM {torch.cuda.memory_allocated() / 2**20:.0f} MiB", flush=True)
    views = json.loads((Path(a.views) / "views.json").read_text())
    if a.only:
        views = [v for v in views if v["name"] in a.only.split(",")]
    text_cache = {}
    for v in views:
        out = Path(a.views) / f"{v['name']}_{a.tag or 'sam3'}.npz"
        if out.exists() and not a.force:
            continue
        t1 = time.time(); torch.cuda.reset_peak_memory_stats()
        img = Image.open(Path(a.views) / f"{v['name']}.png").convert("RGB")
        masks, score, label, prompt = [], [], [], []
        with torch.inference_mode():
            ii = proc(images=img, return_tensors="pt").to("cuda")
            pv = ii["pixel_values"].to(dt)
            vis = model.get_vision_features(pixel_values=pv)
            for lab, text in todo:
                if text not in text_cache:      # text features once per prompt, not once per prompt per view (same masks, 2026-12-18)
                    ti = proc(text=text, return_tensors="pt").to("cuda")
                    text_cache[text] = dict(text_embeds=model.get_text_features(input_ids=ti["input_ids"], attention_mask=ti["attention_mask"]).pooler_output,
                                            attention_mask=ti["attention_mask"])
                o = model(vision_embeds=vis, **text_cache[text])
                r = proc.post_process_instance_segmentation(o, threshold=a.thr, mask_threshold=0.5, target_sizes=[img.size[::-1]])[0]
                m = r["masks"]; s = r["scores"].float().cpu().numpy()
                if len(s) > a.cap:
                    k = np.argsort(-s)[:a.cap]; m = m[torch.as_tensor(k, device=m.device)]; s = s[k]
                m = m.bool().cpu().numpy()
                for j in range(len(s)):
                    if m[j].any():
                        masks.append(m[j]); score.append(float(s[j])); label.append(lab); prompt.append(text)
                del o, r
        save(out, np.array(masks) if masks else np.zeros((0, img.size[1], img.size[0]), bool), score, label, prompt)
        print(f"  {v['name']}: {len(masks)} masks from {len(todo)} prompts, {time.time() - t1:.1f} s, peak VRAM {torch.cuda.max_memory_allocated() / 2**20:.0f} MiB", flush=True)
    return 0


def run_sam2(a):
    import torch
    from transformers import Sam2Model, Sam2Processor
    proc = Sam2Processor.from_pretrained(a.model2)
    model = Sam2Model.from_pretrained(a.model2).to("cuda").eval()
    views = json.loads((Path(a.views) / "views.json").read_text())
    if a.only:
        views = [v for v in views if v["name"] in a.only.split(",")]
    for v in views:
        out = Path(a.views) / f"{v['name']}_{a.tag or 'sam2'}.npz"
        if out.exists() and not a.force:
            continue
        t1 = time.time()
        img = Image.open(Path(a.views) / f"{v['name']}.png").convert("RGB")
        W, H = img.size
        arr = np.asarray(img).astype(int)
        g = (np.arange(a.points) + 0.5) / a.points
        pts = np.stack(np.meshgrid(g * W, g * H), -1).reshape(-1, 2)
        fg = np.abs(arr[pts[:, 1].astype(int), pts[:, 0].astype(int)] - 255).sum(1) > 12      # not on the white background
        pts = pts[fg]
        masks, score = [], []
        with torch.inference_mode():
            for s in range(0, len(pts), a.batch):
                b = pts[s:s + a.batch]
                ii = proc(images=img, input_points=[[[[float(x), float(y)]] for x, y in b]], input_labels=[[[1]] * len(b)], return_tensors="pt").to("cuda")
                o = model(**ii, multimask_output=True)
                pm = proc.post_process_masks(o.pred_masks.cpu(), ii["original_sizes"].cpu())[0]          # (n, 3, H, W)
                iou = o.iou_scores.float().cpu().numpy().reshape(len(b), -1)
                pm = pm.numpy().astype(bool)
                for i in range(len(b)):
                    for j in range(pm.shape[1]):
                        if iou[i, j] >= a.iou and 30 <= pm[i, j].sum() <= 0.6 * W * H:
                            masks.append(pm[i, j]); score.append(float(iou[i, j]))
        # drop near-duplicates (IoU > 0.85), best score first
        keep = []
        if masks:
            M = np.array(masks); sc = np.array(score); o_ = np.argsort(-sc)
            small = M[:, ::4, ::4].reshape(len(M), -1).astype(np.float32); ar = small.sum(1)
            for i in o_:
                if keep:
                    inter = small[keep] @ small[i]
                    if (inter / (ar[keep] + ar[i] - inter + 1e-9)).max() > 0.85:
                        continue
                keep.append(int(i))
            M = M[keep]; sc = sc[keep]
        else:
            M = np.zeros((0, H, W), bool); sc = np.zeros(0)
        save(out, M, sc, np.full(len(M), -1), [""] * len(M))
        print(f"  {v['name']}: {len(M)} masks from {len(pts)} points, {time.time() - t1:.1f} s", flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", choices=["sam3", "sam2"]); ap.add_argument("views"); ap.add_argument("prompts", nargs="?")
    ap.add_argument("--model", default=SAM3_DIR); ap.add_argument("--model2", default="facebook/sam2.1-hiera-tiny")
    ap.add_argument("--dtype", default="bf16", choices=["bf16", "fp16"]); ap.add_argument("--thr", type=float, default=0.4)
    ap.add_argument("--cap", type=int, default=24); ap.add_argument("--only"); ap.add_argument("--force", action="store_true")
    ap.add_argument("--tag", help="output name: <view>_<tag>.npz (default: the source name)")
    ap.add_argument("--points", type=int, default=24); ap.add_argument("--batch", type=int, default=48); ap.add_argument("--iou", type=float, default=0.75)
    a = ap.parse_args(argv)
    return run_sam3(a) if a.source == "sam3" else run_sam2(a)


if __name__ == "__main__":
    sys.exit(main())
