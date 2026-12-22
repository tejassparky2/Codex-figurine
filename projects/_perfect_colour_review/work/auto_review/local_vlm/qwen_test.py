"""Local Qwen3-VL-2B grounding test on paint-zoom tiles (CPU, bf16, few images).

Same crops/scoring as florence_test.py. Qwen3-VL returns bbox_2d in 0..1000 relative coords.
usage: python qwen_test.py [--pairs 5] [--side 448]
"""
import argparse, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from florence_test import pick_items, crop, UP

PROMPT = ("This is a close-up of a painted 3D-printed figurine. Find colour-painting faults: paint that "
          "crosses a sculpted edge, a jagged colour edge, a wrong-colour patch, or a stray speck. "
          "Return a JSON list like [{\"bbox_2d\": [x1, y1, x2, y2], \"label\": \"jagged edge\"}]. "
          "If there is no fault, return [].")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen3-VL-2B-Instruct")
    ap.add_argument("--pairs", type=int, default=5)
    ap.add_argument("--side", type=int, default=448)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_qwen.json"))
    a = ap.parse_args()
    import torch
    from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
    torch.set_num_threads(10)
    t0 = time.time()
    proc = AutoProcessor.from_pretrained(a.model)
    model = Qwen3VLForConditionalGeneration.from_pretrained(a.model, dtype=torch.bfloat16).eval()
    load_s = time.time() - t0
    print("loaded in %.1f s" % load_s, flush=True)
    recs = []
    items = pick_items(30)[: 2 * a.pairs]
    for it in items:
        img = crop(it["no"]).resize((a.side, a.side))
        msgs = [{"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": PROMPT}]}]
        inp = proc.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                       return_dict=True, return_tensors="pt")
        ti = time.time()
        with torch.no_grad():
            out = model.generate(**inp, max_new_tokens=160, do_sample=False)
        txt = proc.batch_decode(out[:, inp["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        boxes = [[float(v) for v in m] for m in re.findall(r"\[\s*(\d+\.?\d*)\s*,\s*(\d+\.?\d*)\s*,\s*(\d+\.?\d*)\s*,\s*(\d+\.?\d*)\s*\]", txt)]
        hit = False
        for x0, y0, x1, y1 in boxes:  # 0..1000 relative
            if (x1 - x0) * (y1 - y0) > 0.6e6:
                continue
            c = 500; dx = max(x0 - c, 0, c - x1); dy = max(y0 - c, 0, c - y1)
            if (dx * dx + dy * dy) ** 0.5 <= 125:  # 40/320 of the image
                hit = True
        rec = {"no": it["no"], "role": it["role"], "id": it["id"], "text": txt, "boxes": boxes,
               "hit": hit, "sec": round(time.time() - ti, 1)}
        recs.append(rec); print(rec, flush=True)
        json.dump({"load_s": load_s, "records": recs}, open(a.out, "w"), indent=1)
    nb = [r for r in recs if r["role"] == "before"]; na = [r for r in recs if r["role"] == "after"]
    summ = {"before_hits": sum(r["hit"] for r in nb), "n_before": len(nb),
            "after_hits": sum(r["hit"] for r in na), "n_after": len(na),
            "before_any_box": sum(bool(r["boxes"]) for r in nb), "after_any_box": sum(bool(r["boxes"]) for r in na),
            "sec_per_image": round(sum(r["sec"] for r in recs) / max(1, len(recs)), 1)}
    json.dump({"load_s": load_s, "device": "cpu bf16", "side": a.side, "summary": summ, "records": recs},
              open(a.out, "w"), indent=1)
    print(summ)


if __name__ == "__main__":
    main()
