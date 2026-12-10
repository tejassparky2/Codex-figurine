"""Smoke test: SAM 2.1 hiera-tiny (transformers Sam2Model) on the GPU, one point prompt on the elf head render."""
import time, numpy as np, torch
from PIL import Image
from transformers import Sam2Processor, Sam2Model
O = r"C:/Users/tejas/Documents/figurines/projects/anime_elf_staff/work/partfield"
t = time.time()
proc = Sam2Processor.from_pretrained("facebook/sam2.1-hiera-tiny")
model = Sam2Model.from_pretrained("facebook/sam2.1-hiera-tiny").to("cuda").eval()
print("load %.1f s" % (time.time() - t))
img = Image.open(O + "/partfield_clusters_sheet.png").convert("RGB").crop((990, 0, 1410, 420))   # reference head
pts = [[[[210.0, 330.0]]]]; lbl = [[[1]]]                                                         # a point on the face
t = time.time()
inp = proc(images=img, input_points=pts, input_labels=lbl, return_tensors="pt").to("cuda")
with torch.no_grad():
    out = model(**inp, multimask_output=True)
m = proc.post_process_masks(out.pred_masks.cpu(), inp["original_sizes"].cpu())[0][0]
iou = out.iou_scores.cpu().numpy().reshape(-1); k = int(iou.argmax())
print("predict %.2f s  device %s  masks %s  best iou %.3f  mask px %d  peak VRAM %.0f MB" % (
    time.time() - t, next(model.parameters()).device, tuple(m.shape), iou[k], int(m[k].sum()),
    torch.cuda.max_memory_allocated() / 2**20))
a = np.array(img); a[m[k].numpy().astype(bool)] = (0.5 * a[m[k].numpy().astype(bool)] + [0, 127, 0]).astype(np.uint8)
Image.fromarray(a).save(O + "/sam_check.png")
