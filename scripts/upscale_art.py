"""Upscale art for Tripo: Real-ESRGAN x4plus via spandrel, LOCAL on the GPU (no upload of customer images).

Usage (partfield venv has torch + spandrel):
  C:/Users/tejas/.venvs/partfield/Scripts/python.exe scripts/upscale_art.py in.png out.png [--max-side 3400] [--tile 256]
Model: C:/Users/tejas/tools/upscale/RealESRGAN_x4plus.pth

Owner 2026-12-14: "Don't run 2 upscale ai at once pc will slow down" / "Pc freezing".
Two whole-image 4x runs at once (1024x1536 -> 4096x6144) froze the PC. So:
  * ONE copy at a time: a lock file refuses a second run (exit 3).
  * Tiled: the image runs in --tile px pieces (default 256, 12 px overlap), so GPU memory stays small.
  * Output capped at --max-side px (default 3400; Tripo does not need more), resized with LANCZOS.
  * Torch threads limited so the desktop stays responsive.
"""
import argparse, os, sys, atexit
import numpy as np

LOCK = os.path.join(os.environ.get("TEMP", "."), "upscale_art.lock")
MODEL = r"C:\Users\tejas\tools\upscale\RealESRGAN_x4plus.pth"


def take_lock():
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        pid = open(LOCK).read().strip()
        alive = False
        try:
            import psutil
            alive = psutil.pid_exists(int(pid))
        except Exception:
            alive = True
        if alive:
            print(f"another upscale is running (pid {pid}); wait for it (lock {LOCK})")
            sys.exit(3)
        os.remove(LOCK)
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode()); os.close(fd)
    atexit.register(lambda: os.path.exists(LOCK) and os.remove(LOCK))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--max-side", type=int, default=3400)
    ap.add_argument("--tile", type=int, default=256)
    ap.add_argument("--pad", type=int, default=12)
    a = ap.parse_args()
    take_lock()
    import torch
    from PIL import Image
    from spandrel import ModelLoader
    torch.set_num_threads(max(1, (os.cpu_count() or 4) // 4))
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    m = ModelLoader().load_from_file(MODEL).to(dev).eval()
    if dev == "cuda":
        m = m.half()
    img = np.asarray(Image.open(a.src).convert("RGB"), np.float32) / 255
    H, W, _ = img.shape; S = 4
    out = np.zeros((H * S, W * S, 3), np.float32)
    t, p = a.tile, a.pad
    with torch.no_grad():
        for y0 in range(0, H, t):
            for x0 in range(0, W, t):
                y1, x1 = min(y0 + t, H), min(x0 + t, W)
                ya, xa, yb, xb = max(y0 - p, 0), max(x0 - p, 0), min(y1 + p, H), min(x1 + p, W)
                x = torch.from_numpy(img[ya:yb, xa:xb]).permute(2, 0, 1)[None].to(dev)
                if dev == "cuda":
                    x = x.half()
                y = m(x).float().clamp(0, 1)[0].permute(1, 2, 0).cpu().numpy()
                oy, ox = (y0 - ya) * S, (x0 - xa) * S
                out[y0 * S:y1 * S, x0 * S:x1 * S] = y[oy:oy + (y1 - y0) * S, ox:ox + (x1 - x0) * S]
                del x
        if dev == "cuda":
            torch.cuda.empty_cache()
    im = Image.fromarray((out * 255 + 0.5).astype(np.uint8))
    if max(im.size) > a.max_side:
        k = a.max_side / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    im.save(a.dst)
    print(a.src, (W, H), "->", a.dst, im.size)


if __name__ == "__main__":
    main()
