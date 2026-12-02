"""Put a transparent-film render on the studio gradient, keeping the contact
shadow and dropping the catcher's faint uniform veil.

A shadow catcher darkens its WHOLE area by ~0.6% (about 1.5 grey levels), not
just where the figure shades it. Over a gradient that is invisible as a tone
but obvious as a line, because it ends on a straight horizon behind the feet.
Rendering the catcher on a transparent film lets us threshold that veil away:
shadow alpha below T is set to zero and the rest rescaled, so the real contact
shadow survives and the seam does not.

composite_bg.py <rgba.png> <out.png> [threshold]
"""
import sys
import numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
T = float(sys.argv[3]) if len(sys.argv) > 3 else 0.05
im = np.asarray(Image.open(src).convert('RGBA')).astype(np.float64)/255.0
rgb, a = im[..., :3], im[..., 3]
H, W = a.shape
# studio gradient matching the world ramp the scripts used (sRGB, bottom dark -> top light)
top = np.array([0.952, 0.954, 0.958]); bot = np.array([0.800, 0.808, 0.825])
t = np.linspace(1.0, 0.0, H)[:, None, None]                     # 1 at the top row
t = np.clip((t - 0.05)/0.90, 0, 1)
bg = bot + (top - bot)*t; bg = np.broadcast_to(bg, (H, W, 3))
# pure-shadow pixels: catcher writes black with alpha = shadow strength
lum = rgb.max(2)
shadow_only = (lum < 0.02) & (a < 0.98)
a2 = a.copy()
a2[shadow_only] = np.clip((a[shadow_only] - T)/(1 - T), 0, 1)
out = rgb + bg*(1 - a2[..., None])                             # premultiplied over
Image.fromarray((np.clip(out, 0, 1)*255 + 0.5).astype(np.uint8)).save(dst)
print('composited', dst, 'veil threshold', T)
