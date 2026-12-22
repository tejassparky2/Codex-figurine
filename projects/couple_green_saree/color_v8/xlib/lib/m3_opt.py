"""m3 step 2 (partfield venv, torch + CUDA): per-face soft labels (softmax of logits over skin/black/white) optimised so
the flat front render matches the warped art: loss = weighted pixel cross-entropy (pixels -> their visible face)
+ lam_s * sum_e len_e exp(-4 crease_e) |p_a - p_b|^2 / sum + lam_p * (1 - conf_f) CE(p_f, baseline label).
Fixed geometry: with the camera fixed the rasteriser's only label gradient is through the visible face of each pixel,
so this is the nvdiffrast loss without nvdiffrast (no nvcc / cl.exe on this PC: nvdiffrast cannot JIT-compile;
PyTorch3D has no Windows wheel for torch 2.4).  usage: m3_opt.py IN.npz OUT.npy [iters] [lam_s] [lam_p]"""
import sys, time
import numpy as np, torch
t0 = time.time()
z = np.load(sys.argv[1]); out = sys.argv[2]
iters = int(sys.argv[3]) if len(sys.argv) > 3 else 400
lam_s = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
lam_p = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
dev = "cuda" if torch.cuda.is_available() else "cpu"
L = torch.tensor(z["L"], device=dev); edit = torch.tensor(z["edit"], device=dev)
nf = len(z["L"])
init = torch.zeros(nf, 3, device=dev)
Lc = torch.clamp(L, 0, 2)
init[torch.arange(nf, device=dev), Lc] = 3.0
theta = init.clone().requires_grad_(True)
fixed_p = torch.nn.functional.one_hot(Lc, 3).float()
pf = torch.tensor(z["pf"], device=dev); pc = torch.tensor(z["pc"], device=dev); pw = torch.tensor(z["pw"], device=dev)
fa = torch.tensor(z["fa"], device=dev); fb = torch.tensor(z["fb"], device=dev)
we = torch.tensor(z["elen"] * np.exp(-4 * z["crease"]), device=dev)
conf = torch.tensor(np.clip(z["conf"], 0, 1), device=dev)
opt = torch.optim.Adam([theta], lr=0.1)
for it in range(iters):
    p = torch.where(edit[:, None], torch.softmax(theta, 1), fixed_p)
    lp = torch.log(p.clamp_min(1e-6))
    l_pix = -(pw * lp[pf, pc]).sum() / pw.sum()
    l_s = (we * ((p[fa] - p[fb]) ** 2).sum(1)).sum() / we.sum()
    l_p = -((1 - conf) * lp[torch.arange(nf, device=dev), Lc] * edit).sum() / edit.sum()
    loss = l_pix + lam_s * l_s + lam_p * l_p
    opt.zero_grad(); loss.backward(); opt.step()
    if it % 100 == 0 or it == iters - 1:
        print(f"it {it} loss {loss.item():.4f} pix {l_pix.item():.4f} smooth {l_s.item():.5f} prior {l_p.item():.4f}", flush=True)
p = torch.where(edit[:, None], torch.softmax(theta, 1), fixed_p).detach().cpu().numpy()
np.save(out, p.astype(np.float32))
print("done", round(time.time() - t0, 1), "s", "peak MB", round(torch.cuda.max_memory_allocated() / 2**20, 1) if dev == "cuda" else 0)
