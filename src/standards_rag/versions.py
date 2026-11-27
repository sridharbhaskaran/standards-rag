"""3GPP file naming: spec numbers, version codes and releases.

A 3GPP archive file is named <spec number without dots>-<version code>.zip, for example
23502-ie0.zip is TS 23.502 v18.14.0. Each version field is one character: 0-9 then a-z (10-35).
"""

from __future__ import annotations

import re

_DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
SPEC_RE = re.compile(r"^(\d{2})\.(\d{3})(-\d+)?$")


def encode_version(version: str) -> str:
    if not VERSION_RE.match(version):
        raise ValueError(f"version must look like 18.12.0, got {version!r}")
    fields = [int(p) for p in version.split(".")]
    if any(f >= len(_DIGITS) for f in fields):
        raise ValueError(f"version field above 35 cannot be encoded: {version}")
    return "".join(_DIGITS[f] for f in fields)


def decode_version(code: str) -> str:
    if len(code) != 3 or any(c not in _DIGITS for c in code.lower()):
        raise ValueError(f"bad version code {code!r}")
    return ".".join(str(_DIGITS.index(c)) for c in code.lower())


def release_of(version: str) -> str:
    return f"Rel-{int(version.split('.')[0])}"


def doc_type(spec_no: str) -> str:
    """xx.8xx and xx.9xx are Technical Reports; everything else is a Technical Specification."""
    m = SPEC_RE.match(spec_no)
    if not m:
        raise ValueError(f"spec number must look like 23.502, got {spec_no!r}")
    return "TR" if m.group(2)[0] in "89" else "TS"


def spec_doc_id(spec_no: str) -> str:
    return f"{doc_type(spec_no)} {spec_no}"


def spec_series(spec_no: str) -> str:
    return spec_no.split(".")[0]


def spec_filename(spec_no: str, version: str) -> str:
    return f"{spec_no.replace('.', '')}-{encode_version(version)}.zip"


def spec_dir_url(base_url: str, spec_no: str) -> str:
    return f"{base_url.rstrip('/')}/{spec_series(spec_no)}_series/{spec_no}/"


def available_versions(listing_html: str, spec_no: str) -> list[str]:
    """Versions listed in an archive directory page, oldest first."""
    stem = re.escape(spec_no.replace(".", ""))
    codes = set(re.findall(rf"{stem}-([0-9a-z]{{3}})\.zip", listing_html))
    versions = []
    for code in codes:
        try:
            versions.append(decode_version(code))
        except ValueError:
            continue
    return sorted(versions, key=lambda v: tuple(int(p) for p in v.split(".")))
