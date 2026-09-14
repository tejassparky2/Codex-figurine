"""Tripo3D client.

Tripo spends real credits and has NO endpoint that lists your tasks.  A task id
that never reached disk is therefore a task you have paid for and can never
recover.  Everything here is built around that single fact:

  * every task id is written to <out_dir>/<stem>_tasks.json BEFORE polling
    starts, so a killed terminal or a client timeout costs nothing -- re-run
    the same command and it resumes polling the task you already paid for;
  * a cached id for the same logical key is re-used instead of resubmitting;
  * `expired` is treated as terminal.  It is the easy one to miss: Tripo
    reports progress=100 with empty output and consumed_credit=0, so a poller
    that only stops on success/failed will spin on a dead task forever.

APIs:
  v2  https://api.tripo3d.ai/v2/openapi   image_to_model, convert_model, upload
  v3  https://openapi.tripo3d.ai/v3       mesh/segment, mesh/complete
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import requests

from _common import require_key

V2 = "https://api.tripo3d.ai/v2/openapi"
V3 = "https://openapi.tripo3d.ai/v3"

TERMINAL_BAD = {"failed", "failure", "cancelled", "canceled", "banned",
                "expired", "unknown"}
TASK_TIMEOUT = 3600     # a two-figure sculpture legitimately runs past 15 min
POLL_INTERVAL = 3.0

IMAGE_TYPES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}
MODEL_TYPES = {".glb": "glb", ".obj": "obj", ".fbx": "fbx", ".stl": "stl",
               ".3mf": "glb"}


# --------------------------------------------------------------------------
# task-id persistence
# --------------------------------------------------------------------------
class TaskStore:
    """A tiny JSON map of logical key -> task id, flushed on every write."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.data: dict = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                self.data = {}

    def get(self, key: str):
        return self.data.get(key)

    def put(self, key: str, task_id: str):
        self.data[key] = task_id
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def drop(self, key: str):
        if key in self.data:
            del self.data[key]
            self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")


# --------------------------------------------------------------------------
# client
# --------------------------------------------------------------------------
class Tripo:
    def __init__(self, store: TaskStore | None = None, verbose: bool = True):
        self.key = require_key("TRIPO_API_KEY")
        self.store = store
        self.verbose = verbose
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {self.key}"})

    def _log(self, *a):
        if self.verbose:
            print(*a, flush=True)

    # -- upload -----------------------------------------------------------
    def upload(self, path: str | Path) -> str:
        """Quick upload. Returns the token to pass as file.file_token."""
        path = Path(path)
        ext = path.suffix.lower()
        kind = IMAGE_TYPES.get(ext) or MODEL_TYPES.get(ext)
        if kind is None:
            raise ValueError(f"unsupported upload type: {ext}")
        with open(path, "rb") as fh:
            r = self.s.post(f"{V2}/upload",
                            files={"file": (path.name, fh,
                                            f"image/{kind}" if ext in IMAGE_TYPES
                                            else "application/octet-stream")},
                            timeout=300)
        if r.status_code >= 400:
            raise RuntimeError(f"upload -> HTTP {r.status_code}: {r.text[:300]}")
        body = r.json()
        if body.get("code") not in (0, None):
            raise RuntimeError(f"upload failed: {body}")
        data = body.get("data", body)
        token = data.get("image_token") or data.get("file_token") or data.get("token")
        if not token:
            raise RuntimeError(f"upload returned no token: {body}")
        return token

    def file_ref(self, path: str | Path) -> dict:
        path = Path(path)
        ext = path.suffix.lower()
        kind = IMAGE_TYPES.get(ext, "png")
        return {"type": kind, "file_token": self.upload(path)}

    # -- v2 ---------------------------------------------------------------
    def submit(self, body: dict, key: str | None = None) -> str:
        """Create a v2 task. Caches the id under `key` before returning."""
        if key and self.store:
            cached = self.store.get(key)
            if cached:
                self._log(f"  = reusing cached task {key} -> {cached}")
                return cached
        r = self.s.post(f"{V2}/task", json=body,
                        headers={"Content-Type": "application/json"}, timeout=120)
        if r.status_code >= 400:
            raise RuntimeError(
                f"task {body.get('type')} -> HTTP {r.status_code}: {r.text[:400]}")
        out = r.json()
        if out.get("code") not in (0, None):
            raise RuntimeError(f"task rejected: {out}")
        task_id = out["data"]["task_id"]
        # write BEFORE polling -- this is the whole safety net
        if key and self.store:
            self.store.put(key, task_id)
        self._log(f"  + task {body.get('type')} -> {task_id}")
        return task_id

    def poll(self, task_id: str, timeout: int = TASK_TIMEOUT) -> dict:
        deadline = time.time() + timeout
        last = -1
        while time.time() < deadline:
            r = self.s.get(f"{V2}/task/{task_id}", timeout=60)
            if r.status_code >= 400:
                raise RuntimeError(f"poll -> HTTP {r.status_code}: {r.text[:300]}")
            data = r.json().get("data", {})
            status = str(data.get("status", "")).lower()
            prog = data.get("progress", 0)
            if prog != last:
                self._log(f"    {task_id[:8]} {status} {prog}%")
                last = prog
            if status == "success":
                return data
            if status in TERMINAL_BAD:
                raise RuntimeError(
                    f"task {task_id} ended {status} "
                    f"(progress={prog}, credit={data.get('consumed_credit')})")
            time.sleep(POLL_INTERVAL)
        raise TimeoutError(f"task {task_id} still running after {timeout}s")

    def run(self, body: dict, key: str | None = None) -> dict:
        return self.poll(self.submit(body, key=key))

    # -- v3 ---------------------------------------------------------------
    def submit_v3(self, path: str, body: dict, key: str | None = None) -> str:
        if key and self.store:
            cached = self.store.get(key)
            if cached:
                self._log(f"  = reusing cached task {key} -> {cached}")
                return cached
        r = self.s.post(f"{V3}/{path.lstrip('/')}", json=body,
                        headers={"Content-Type": "application/json"}, timeout=120)
        if r.status_code >= 400:
            raise RuntimeError(f"v3 {path} -> HTTP {r.status_code}: {r.text[:400]}")
        out = r.json()
        if out.get("code") not in (0, None):
            raise RuntimeError(f"v3 {path} rejected: {out}")
        data = out.get("data", out)
        task_id = data.get("task_id") or data.get("id")
        if not task_id:
            raise RuntimeError(f"v3 {path} returned no task id: {out}")
        if key and self.store:
            self.store.put(key, task_id)
        self._log(f"  + v3 {path} -> {task_id}")
        return task_id

    def poll_v3(self, task_id: str, timeout: int = TASK_TIMEOUT) -> dict:
        deadline = time.time() + timeout
        last = -1
        while time.time() < deadline:
            r = self.s.get(f"{V3}/tasks/{task_id}", timeout=60)
            if r.status_code >= 400:
                raise RuntimeError(f"v3 poll -> HTTP {r.status_code}: {r.text[:300]}")
            data = r.json().get("data", {})
            status = str(data.get("status", "")).lower()
            prog = data.get("progress", 0)
            if prog != last:
                self._log(f"    {task_id[:8]} {status} {prog}%")
                last = prog
            if status == "success":
                return data
            if status in TERMINAL_BAD:
                raise RuntimeError(f"v3 task {task_id} ended {status} (progress={prog})")
            time.sleep(POLL_INTERVAL)
        raise TimeoutError(f"v3 task {task_id} still running after {timeout}s")

    def run_v3(self, path: str, body: dict, key: str | None = None) -> dict:
        return self.poll_v3(self.submit_v3(path, body, key=key))

    # -- download ---------------------------------------------------------
    def download(self, url: str, dest: str | Path) -> Path:
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with self.s.get(url, stream=True, timeout=600) as r:
            r.raise_for_status()
            with open(dest, "wb") as fh:
                for chunk in r.iter_content(1 << 20):
                    fh.write(chunk)
        self._log(f"  -> {dest}  ({dest.stat().st_size/1e6:.1f} MB)")
        return dest


def model_url(data: dict) -> str:
    """Pull the model URL out of a v2 or v3 task result."""
    out = data.get("output", {})
    for k in ("model", "pbr_model", "base_model", "model_url"):
        v = out.get(k)
        if isinstance(v, str) and v:
            return v
        if isinstance(v, dict) and v.get("url"):
            return v["url"]
    raise RuntimeError(f"task output has no model url: {out}")
