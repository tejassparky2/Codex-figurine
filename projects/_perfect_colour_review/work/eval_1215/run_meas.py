"""eval_1215: run one command, wait for >= 3 GB free RAM first, record runtime and peak RSS (process + children).
usage: python run_meas.py LOG.txt -- cmd args...   -> LOG.txt (stdout+stderr) + last line 'MEAS runtime_s=.. peak_mb=..'"""
import subprocess, sys, time
import psutil

log, cmd = sys.argv[1], sys.argv[sys.argv.index("--") + 1:]
while psutil.virtual_memory().available < 3 * 2**30:
    print(f"waiting: free RAM {psutil.virtual_memory().available / 2**30:.2f} GB < 3 GB", flush=True); time.sleep(20)
t0 = time.time(); peak = 0
with open(log, "w", encoding="utf-8", errors="replace") as fh:
    p = subprocess.Popen(cmd, stdout=fh, stderr=subprocess.STDOUT)
    pp = psutil.Process(p.pid)
    while p.poll() is None:
        try:
            rss = pp.memory_info().rss + sum(c.memory_info().rss for c in pp.children(recursive=True))
            peak = max(peak, rss)
        except psutil.Error:
            pass
        time.sleep(0.3)
dt = time.time() - t0
with open(log, "a") as fh:
    fh.write(f"\nMEAS exit={p.returncode} runtime_s={dt:.1f} peak_mb={peak / 2**20:.0f}\n")
print(f"{log}: exit {p.returncode}, {dt:.1f} s, peak {peak / 2**20:.0f} MB")
sys.exit(p.returncode)
