"""fal.ai client.

Prefers the official `fal-client` package when it is installed, and falls back
to the plain queue REST API over `requests` when it is not.  The fallback also
sidesteps fal's storage upload by inlining images as data: URIs, which every
fal `image_url` / `image_urls` field accepts.

Endpoints this pipeline uses:
  fal-ai/moondream2/object-detection   person/pet detection for group photos
  fal-ai/birefnet/v2                   background removal
  openai/gpt-image-2/edit              every styled render and touch-up
"""

from __future__ import annotations

import base64
import mimetypes
import time
from pathlib import Path

import requests

from _common import require_key

QUEUE_ROOT = "https://queue.fal.run"
_POLL_INTERVAL = 2.0
_TIMEOUT = 900  # seconds for one generation

try:
    import fal_client as _fal_client  # type: ignore
    _HAVE_FAL_CLIENT = True
except Exception:  # noqa: BLE001
    _fal_client = None
    _HAVE_FAL_CLIENT = False


def _headers():
    return {"Authorization": f"Key {require_key('FAL_KEY')}",
            "Content-Type": "application/json"}


def data_uri(path: str | Path) -> str:
    """Inline a local image as a data: URI."""
    path = Path(path)
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def upload(path: str | Path) -> str:
    """Return a URL fal can read. Uses fal storage when available, else a
    data: URI (fine up to a few MB, which is all a figurine render ever is)."""
    if _HAVE_FAL_CLIENT:
        try:
            return _fal_client.upload_file(str(path))
        except Exception:  # noqa: BLE001
            pass
    return data_uri(path)


def subscribe(endpoint: str, arguments: dict, timeout: int = _TIMEOUT) -> dict:
    """Submit a job and block until it finishes. Returns the result payload."""
    require_key("FAL_KEY")
    if _HAVE_FAL_CLIENT:
        return _fal_client.subscribe(endpoint, arguments=arguments)

    r = requests.post(f"{QUEUE_ROOT}/{endpoint}", json=arguments,
                      headers=_headers(), timeout=120)
    if r.status_code >= 400:
        raise RuntimeError(f"fal submit {endpoint} -> HTTP {r.status_code}: {r.text[:400]}")
    sub = r.json()
    status_url = sub.get("status_url")
    response_url = sub.get("response_url")
    if not status_url:
        return sub  # synchronous reply

    deadline = time.time() + timeout
    while time.time() < deadline:
        s = requests.get(status_url, headers=_headers(), timeout=60)
        if s.status_code >= 400:
            raise RuntimeError(f"fal status -> HTTP {s.status_code}: {s.text[:300]}")
        st = s.json().get("status")
        if st == "COMPLETED":
            out = requests.get(response_url, headers=_headers(), timeout=120)
            if out.status_code >= 400:
                raise RuntimeError(
                    f"fal response -> HTTP {out.status_code}: {out.text[:300]}")
            return out.json()
        if st in ("FAILED", "ERROR", "CANCELLED"):
            raise RuntimeError(f"fal job {st}: {s.text[:400]}")
        time.sleep(_POLL_INTERVAL)
    raise TimeoutError(f"fal job on {endpoint} exceeded {timeout}s")


def download(url: str, dest: str | Path, timeout: int = 180) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if url.startswith("data:"):
        dest.write_bytes(base64.b64decode(url.split(",", 1)[1]))
        return dest
    r = requests.get(url, timeout=timeout)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def first_image_url(result: dict) -> str:
    """Pull the first image URL out of whatever shape the endpoint returned."""
    if "images" in result and result["images"]:
        return result["images"][0]["url"]
    if "image" in result:
        img = result["image"]
        return img["url"] if isinstance(img, dict) else img
    raise RuntimeError(f"no image in fal result: {str(result)[:300]}")
