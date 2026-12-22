"""Local VLM test: can Florence-2 ground colour faults on paint-zoom tiles?

Cuts the middle tile (paint zoom, 320x320) of N before/after pairs from judge/sheets,
upscales to 768, runs Florence-2 phrase grounding + open-vocabulary detection with a few
fault phrases, and scores a hit = box (<= 60 % of image) containing or within 40/320 px of
the tile centre. Everything local; only open weights are downloaded from Hugging Face.

usage: python florence_test.py [--model florence-community/Florence-2-large] [--pairs 30] [--cpu]
"""
import argparse, json, os, sys, time
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
AR = os.path.dirname(HERE)
PHRASES = ["paint that crosses the edge", "jagged edge", "wrong colour patch", "speck"]
TASKS = ["<CAPTION_TO_PHRASE_GROUNDING>", "<OPEN_VOCABULARY_DETECTION>"]
UP = 768
TOL = 40 * UP / 320.0


def pick_items(n):
    key = json.load(open(os.path.join(AR, "judge", "key.json")))
    b = {(e["id"], e["set"]): e for e in key if e["role"] == "before"}
    a = {(e["id"], e["set"]): e for e in key if e["role"] == "after"}
    common = sorted(set(a) & set(b), key=lambda k: b[k]["no"])
    # spread over the list
    step = max(1, len(common) // n)
    sel = common[::step][:n]
    out = []
    for k in sel:
        out.append(b[k]); out.append(a[k])
    return out


def crop(no):
    i = no - 1
    sheet, idx = i // 8 + 1, i % 8
    col, row = idx % 2, idx // 2
    im = Image.open(os.path.join(AR, "judge", "sheets", "s%02d.jpg" % sheet)).convert("RGB")
    x0, y0 = col * 968 + 320, row * 324
    return im.crop((x0, y0, x0 + 320, y0 + 320)).resize((UP, UP), Image.BICUBIC)


def is_hit(box):
    x0, y0, x1, y1 = box
    if (x1 - x0) * (y1 - y0) > 0.6 * UP * UP:
        return False, "big"
    c = UP / 2
    dx = max(x0 - c, 0, c - x1)
    dy = max(y0 - c, 0, c - y1)
    return (dx * dx + dy * dy) ** 0.5 <= TOL, "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="florence-community/Florence-2-large")
    ap.add_argument("--pairs", type=int, default=30)
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "results_florence.json"))
    args = ap.parse_args()
    import torch
    from transformers import AutoProcessor, Florence2ForConditionalGeneration
    dev = "cpu" if args.cpu or not torch.cuda.is_available() else "cuda"
    dt = torch.float16 if dev == "cuda" else torch.float32
    t0 = time.time()
    proc = AutoProcessor.from_pretrained(args.model)
    model = Florence2ForConditionalGeneration.from_pretrained(args.model, dtype=dt).to(dev).eval()
    load_s = time.time() - t0
    print("loaded %s on %s in %.1f s" % (args.model, dev, load_s), flush=True)
    if dev == "cuda":
        torch.cuda.reset_peak_memory_stats()
    items = pick_items(args.pairs)
    cropdir = os.path.join(HERE, "crops"); os.makedirs(cropdir, exist_ok=True)
    recs = []
    t_run = time.time()
    for it in items:
        img = crop(it["no"])
        img.save(os.path.join(cropdir, "%03d_%s.jpg" % (it["no"], it["role"])), quality=90)
        rec = {"no": it["no"], "role": it["role"], "id": it["id"], "set": it["set"],
               "feature": it.get("feature"), "defect": it.get("defect"), "res": {}}
        ti = time.time()
        for task in TASKS:
            for ph in PHRASES:
                inp = proc(text=task + ph, images=img, return_tensors="pt").to(dev, dt)
                with torch.no_grad():
                    gen = model.generate(input_ids=inp["input_ids"], pixel_values=inp["pixel_values"],
                                         max_new_tokens=256, num_beams=3, do_sample=False)
                txt = proc.batch_decode(gen, skip_special_tokens=False)[0]
                parsed = proc.post_process_generation(txt, task=task, image_size=(UP, UP))[task]
                boxes = parsed.get("bboxes", [])
                labels = parsed.get("labels", parsed.get("bboxes_labels", []))
                hits = [is_hit(bx) for bx in boxes]
                rec["res"][task + ph] = {"boxes": [[round(v, 1) for v in bx] for bx in boxes],
                                         "labels": labels, "hit": any(h for h, _ in hits),
                                         "n_big": sum(1 for _, w in hits if w == "big")}
        rec["sec"] = time.time() - ti
        recs.append(rec)
        print(it["no"], it["role"], "%.1fs" % rec["sec"],
              {k[-22:]: v["hit"] for k, v in rec["res"].items()}, flush=True)
        json.dump({"partial": True, "records": recs}, open(args.out, "w"), indent=1)
    summ = {}
    for task in TASKS:
        for ph in PHRASES:
            k = task + ph
            nb = sum(1 for r in recs if r["role"] == "before")
            na = sum(1 for r in recs if r["role"] == "after")
            hb = sum(1 for r in recs if r["role"] == "before" and r["res"][k]["hit"])
            ha = sum(1 for r in recs if r["role"] == "after" and r["res"][k]["hit"])
            nob = sum(1 for r in recs if r["role"] == "before" and not r["res"][k]["boxes"])
            noa = sum(1 for r in recs if r["role"] == "after" and not r["res"][k]["boxes"])
            summ[k] = {"before_hits": hb, "n_before": nb, "after_hits": ha, "n_after": na,
                       "before_no_box": nob, "after_no_box": noa}
    meta = {"model": args.model, "device": dev, "dtype": str(dt), "load_s": round(load_s, 1),
            "sec_per_image_all_8_prompts": round((time.time() - t_run) / max(1, len(recs)), 2),
            "peak_vram_mb": round(torch.cuda.max_memory_allocated() / 2**20) if dev == "cuda" else None,
            "upscale": UP, "tol_px_at_upscale": TOL}
    json.dump({"meta": meta, "summary": summ, "records": recs}, open(args.out, "w"), indent=1)
    print(json.dumps(meta, indent=1)); print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
