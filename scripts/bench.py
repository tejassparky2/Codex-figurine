#!/usr/bin/env python
"""Fair timing on a shared PC (owner 2026-12-05: three agents share the CPU and GPU, so wall-clock time lies).

Runs one command and records, per stage, in a TSV row:
  wall_s      wall-clock seconds (inflated when other work runs)
  cpu_s       CPU seconds used by the command and all its children (user + system). Sharing barely changes it,
              so compare methods on cpu_s while several agents are working.
  others_pct  mean CPU load of everything ELSE on the machine during the run (0 = idle machine, 100 = all cores)
  gpu_pct     mean whole-GPU utilisation during the run (nvidia-smi; includes other agents' GPU work)
  lock_wait_s seconds spent waiting for the bench lock (--lock)

--lock takes one machine-wide lock, so only ONE locked run times at a time; use it for the final before/after
comparison (and stop the other agents first, or the others_pct column shows they were busy).

usage:  python scripts/bench.py --name STAGE --tsv times.tsv [--lock] -- command args...
TSV columns: name wall_s cpu_s others_pct gpu_pct lock_wait_s exit   (header written when the file is new)
The exit code is the command's own.
"""
import argparse
import os
import subprocess
import sys
import threading
import time

import psutil

LOCK = os.path.join(os.path.expanduser("~"), ".figurines_bench.lock")


def acquire_lock():
    """Exclusive machine-wide lock (an OS file lock: it is released if the process dies)."""
    fh = open(LOCK, "a+")
    if os.name == "nt":
        import msvcrt
        while True:
            try:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                return fh
            except OSError:
                time.sleep(1.0)
    import fcntl
    fcntl.flock(fh, fcntl.LOCK_EX)
    return fh


def gpu_util():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5).stdout
        return float(out.split()[0])
    except Exception:
        return None


class Sampler(threading.Thread):
    """Polls the command's process tree: keeps the last CPU time seen per pid, plus machine and GPU load."""

    def __init__(self, root_pid, period=0.25):
        super().__init__(daemon=True)
        self.root, self.period = root_pid, period
        self.cpu = {}            # pid -> last (user + system) seconds seen
        self.others, self.gpu = [], []
        self.stop = threading.Event()
        self.ncpu = psutil.cpu_count() or 1

    def tree(self):
        try:
            p = psutil.Process(self.root)
            return [p] + p.children(recursive=True)
        except psutil.Error:
            return []

    def run(self):
        psutil.cpu_percent(None)
        last_gpu = 0.0
        while not self.stop.is_set():
            mine = 0.0
            for p in self.tree():
                try:
                    t = p.cpu_times()
                    key = (p.pid, p.create_time())
                    self.cpu[key] = t.user + t.system
                    mine += p.cpu_percent(None)
                except psutil.Error:
                    pass
            total = psutil.cpu_percent(None) * self.ncpu          # in "percent of one core" units
            self.others.append(max(0.0, total - mine) / self.ncpu)
            if time.time() - last_gpu > 2.0:
                g = gpu_util()
                if g is not None:
                    self.gpu.append(g)
                last_gpu = time.time()
            self.stop.wait(self.period)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", required=True)
    ap.add_argument("--tsv", required=True)
    ap.add_argument("--lock", action="store_true", help="wait for the machine-wide bench lock first")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        ap.error("no command after --")

    t0 = time.time()
    lock = acquire_lock() if a.lock else None
    wait = time.time() - t0
    try:
        start = time.time()
        proc = subprocess.Popen(cmd)
        s = Sampler(proc.pid)
        s.start()
        rc = proc.wait()
        s.stop.set()
        s.join()
        wall = time.time() - start
    finally:
        if lock is not None:
            lock.close()

    cpu = sum(s.cpu.values())
    others = sum(s.others) / len(s.others) if s.others else 0.0
    gpu = sum(s.gpu) / len(s.gpu) if s.gpu else float("nan")
    new = not os.path.exists(a.tsv) or os.path.getsize(a.tsv) == 0
    with open(a.tsv, "a") as fh:
        if new:
            fh.write("name\twall_s\tcpu_s\tothers_pct\tgpu_pct\tlock_wait_s\texit\n")
        fh.write(f"{a.name}\t{wall:.1f}\t{cpu:.1f}\t{others:.0f}\t{gpu:.0f}\t{wait:.1f}\t{rc}\n")
    print(f"[bench] {a.name}: wall {wall:.1f} s, cpu {cpu:.1f} s, others {others:.0f} %, gpu {gpu:.0f} %, "
          f"lock wait {wait:.1f} s, exit {rc}", file=sys.stderr)
    sys.exit(rc)


if __name__ == "__main__":
    main()
