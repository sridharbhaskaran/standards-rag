"""A polite HTTP client: one request per host per interval, retries with backoff, atomic downloads."""

from __future__ import annotations

import hashlib
import logging
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx

log = logging.getLogger("standards_rag.http")

RETRY_STATUS = {429, 500, 502, 503, 504}


class PoliteClient:
    def __init__(self, user_agent: str, min_interval_s: float = 1.0, timeout_s: float = 120.0, retries: int = 3):
        self.min_interval_s = min_interval_s
        self.retries = retries
        self._last_request: dict[str, float] = {}
        self._client = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=timeout_s,
            follow_redirects=True,
        )

    def close(self) -> None:
        self._client.close()

    def _wait_turn(self, url: str) -> None:
        host = urlparse(url).netloc
        wait = self._last_request.get(host, 0.0) + self.min_interval_s - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last_request[host] = time.monotonic()

    def _with_retries(self, url: str, send):
        for attempt in range(self.retries + 1):
            self._wait_turn(url)
            try:
                result = send()
            except httpx.TransportError as exc:
                if attempt == self.retries:
                    raise
                log.warning("transport error on %s (%s), retrying", url, exc)
            else:
                status = result[0] if isinstance(result, tuple) else result.status_code
                if status not in RETRY_STATUS or attempt == self.retries:
                    return result
                log.warning("HTTP %s on %s, retrying", status, url)
            time.sleep(2 ** (attempt + 1))
        raise RuntimeError("unreachable")

    def get(self, url: str) -> httpx.Response:
        return self._with_retries(url, lambda: self._client.get(url))

    def download(self, url: str, dest: Path) -> tuple[int, str, str, int]:
        """Stream url to dest via a .part file. Returns (status, content_type, sha256, bytes).

        dest is written only on HTTP 200; on any other status nothing is left on disk.
        """
        dest.parent.mkdir(parents=True, exist_ok=True)
        part = dest.with_name(dest.name + ".part")

        def send():
            sha = hashlib.sha256()
            size = 0
            with self._client.stream("GET", url) as resp:
                ctype = resp.headers.get("content-type", "")
                if resp.status_code != 200:
                    return resp.status_code, ctype, "", 0
                expected = resp.headers.get("content-length")
                with part.open("wb") as fh:
                    for chunk in resp.iter_bytes(1 << 16):
                        fh.write(chunk)
                        sha.update(chunk)
                        size += len(chunk)
                if expected and expected.isdigit() and size != int(expected):  # connection cut: retried
                    raise httpx.ReadError(f"received {size} of {expected} bytes")
            return 200, ctype, sha.hexdigest(), size

        status, ctype, digest, size = self._with_retries(url, send)
        if status == 200:
            part.replace(dest)
        else:
            part.unlink(missing_ok=True)
        return status, ctype, digest, size


def sha256_file(path: Path) -> str:
    sha = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            sha.update(chunk)
    return sha.hexdigest()
