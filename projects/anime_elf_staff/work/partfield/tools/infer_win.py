"""PartField feature extraction on Windows: single GPU, no DDP (NCCL is missing on Windows). Run with
PYTHONPATH=C:/Users/tejas/tools/partfield, cwd = output folder (writes exp_results/<result_name>/)."""
import random, time, numpy as np, torch
from partfield.config import default_argument_parser, setup
from lightning.pytorch import seed_everything, Trainer

def main():
    cfg = setup(default_argument_parser().parse_args(), freeze=False)
    seed_everything(cfg.seed); torch.manual_seed(0); random.seed(0); np.random.seed(0)
    from partfield.model_trainer_pvcnn_only_demo import Model
    t = time.time()
    trainer = Trainer(devices=1, accelerator="gpu", precision="16-mixed", strategy="auto", logger=False)
    trainer.predict(Model(cfg), ckpt_path=cfg.continue_ckpt)
    print("PREDICT_S %.1f  PEAK_VRAM_MB %.0f" % (time.time() - t, torch.cuda.max_memory_allocated() / 2**20))

if __name__ == "__main__":
    main()
