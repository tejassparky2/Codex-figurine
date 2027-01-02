"""clean_white.py IN OUT : the background of a ChatGPT render becomes pure white without a cut edge; the figurine and the soft shadow under the base stay."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ni
a = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(np.float32)
grey = (a.min(2) >= 190) & (a.max(2) - a.min(2) < 8)
lab, _ = ni.label(grey)
edge = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]); edge = edge[edge > 0]
m = np.isin(lab, edge)
a[m] = np.clip(190 + (a[m] - 190) * 65 / 56, 0, 255)   # 246 -> 255, 190 stays: no step at the shadow
Image.fromarray(a.round().astype(np.uint8)).save(sys.argv[2], quality=95)
print(sys.argv[2], 'white share', round(float((a.min(2) >= 255).mean()), 3))
