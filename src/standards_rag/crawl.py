"""Fetchers for the 3GPP specification archive and the RFC Editor."""

from __future__ import annotations

import html
import logging
import re
import zipfile
from pathlib import Path
from urllib.parse import urljoin

from .config import SpecRequest
from .http import PoliteClient, sha256_file
from .store_sqlite import SqliteStore
from .versions import available_versions, release_of, spec_dir_url, spec_filename

log = logging.getLogger("standards_rag.crawl")

RFC_TITLE_RE = re.compile(r"<title>\s*RFC\s*\d+:\s*(.*?)\s*(?:\|\s*RFC Editor\s*)?</title>", re.S | re.I)


class FetchError(RuntimeError):
    pass


def is_zip(path: Path) -> bool:
    """A complete ZIP archive (has its end-of-archive record); a truncated download is not."""
    return zipfile.is_zipfile(path)


def _cached(store: SqliteStore, url: str, dest: Path) -> str | None:
    """Return the sha256 of dest if it was fully downloaded before and is unchanged on disk."""
    row = store.manifest_get(url)
    if dest.exists() and dest.suffix.lower() == ".zip" and not is_zip(dest):
        log.warning("%s is incomplete, downloading it again", dest.name)
        return None
    if dest.exists() and row and row["status"] == "ok":
        digest = sha256_file(dest)
        if digest == row["sha256"]:
            return digest
    return None


def fetch_spec(client: PoliteClient, store: SqliteStore, base_url: str, req: SpecRequest, raw_dir: Path) -> tuple[Path, str, str]:
    """Download one spec ZIP. Returns (local path, url, sha256)."""
    filename = spec_filename(req.spec, req.version)
    dir_url = spec_dir_url(base_url, req.spec)
    url = dir_url + filename
    dest = raw_dir / "3gpp" / f"{req.series}_series" / req.spec / filename

    digest = _cached(store, url, dest)
    if digest:
        log.info("cached %s", filename, extra={"doc_id": req.spec})
        return dest, url, digest

    log.info("downloading %s", url, extra={"doc_id": req.spec})
    status, ctype, digest, size = client.download(url, dest)
    if status == 200 and is_zip(dest):
        store.manifest_put(url, dest, digest, size, status, ctype, "ok")
        return dest, url, digest

    # The archive answers 403 (not 404) for a file that does not exist, so list the folder to explain.
    dest.unlink(missing_ok=True)
    store.manifest_put(url, None, None, size, status, ctype, "missing")
    listing = client.get(dir_url)
    if listing.status_code != 200:
        raise FetchError(f"{req.spec}: archive folder {dir_url} returned HTTP {listing.status_code}")
    versions = available_versions(listing.text, req.spec)
    same_release = [v for v in versions if release_of(v) == release_of(req.version)]
    hint = ", ".join(same_release[-5:]) or (", ".join(versions[-5:]) if versions else "none")
    raise FetchError(f"{req.spec} v{req.version} not in archive (HTTP {status}); available: {hint}")


def fetch_rfc(client: PoliteClient, store: SqliteStore, base_url: str, number: int, raw_dir: Path) -> tuple[Path, str, str, str]:
    """Read the RFC Editor info page, follow its plain-text link and download it.

    Returns (local path, info url, title, sha256).
    """
    info_url = f"{base_url}{number}"
    resp = client.get(info_url)
    if resp.status_code != 200:
        store.manifest_put(info_url, None, None, 0, resp.status_code, resp.headers.get("content-type"), "missing")
        raise FetchError(f"RFC {number}: info page returned HTTP {resp.status_code}")
    store.manifest_put(info_url, None, None, len(resp.content), 200, resp.headers.get("content-type"), "ok")

    m = RFC_TITLE_RE.search(resp.text)
    title = html.unescape(m.group(1)).strip() if m else ""
    link = re.search(rf'href="([^"]*/rfc{number}\.txt)"', resp.text)
    txt_url = urljoin(str(resp.url), link.group(1)) if link else f"https://www.rfc-editor.org/rfc/rfc{number}.txt"

    dest = raw_dir / "ietf" / f"rfc{number}.txt"
    digest = _cached(store, txt_url, dest)
    if digest:
        return dest, info_url, title, digest
    status, ctype, digest, size = client.download(txt_url, dest)
    if status != 200 or "html" in ctype.lower():
        dest.unlink(missing_ok=True)
        store.manifest_put(txt_url, None, None, size, status, ctype, "missing")
        raise FetchError(f"RFC {number}: text version {txt_url} returned HTTP {status} ({ctype})")
    store.manifest_put(txt_url, dest, digest, size, status, ctype, "ok")
    return dest, info_url, title, digest
