"""Upscale art for Tripo: Real-ESRGAN x4plus via spandrel, LOCAL on the GPU (no upload of customer images). Usage: partfield python scripts/upscale_art.py in.png out.png. Model at C:/Users/tejas/tools/upscale/RealESRGAN_x4plus.pth. First use: the couple real art 4x with Real-ESRGAN x4plus (local, no redraw, no upload). owner 2026-12-14."""
import sys, numpy as np, torch
from PIL import Image
from spandrel import ModelLoader
src, dst = sys.argv[1], sys.argv[2]
m = ModelLoader().load_from_file(r"C:\Users\tejas\tools\upscale\RealESRGAN_x4plus.pth").cuda().eval()
img = np.asarray(Image.open(src).convert("RGB"), np.float32) / 255
x = torch.from_numpy(img).permute(2, 0, 1)[None].cuda()
with torch.no_grad():
    y = m(x).clamp(0, 1)[0].permute(1, 2, 0).cpu().numpy()
Image.fromarray((y * 255 + 0.5).astype(np.uint8)).save(dst)
print(src, img.shape, '->', dst, y.shape)
