"""Data structures shared by the parsers, the chunker and the stores."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Block:
    """One structural element of a document, in reading order."""

    kind: str  # heading | para | code | table | caption
    text: str
    style: str = ""


@dataclass
class Section:
    """A numbered clause and the blocks directly under its heading."""

    clause: str
    title: str
    parent: str
    blocks: list[Block] = field(default_factory=list)


@dataclass
class Reference:
    """One entry of a 3GPP spec's References clause, e.g. "[14] IETF RFC 9113: HTTP/2"."""

    ref_no: int
    target_doc: str | None  # "TS 29.500", "RFC 9113", or None when not a 3GPP/IETF document
    kind: str  # 3gpp | rfc | draft | other
    text: str


@dataclass
class DocMeta:
    doc_id: str  # "TS 23.502" or "RFC 9113"
    source_type: str  # 3gpp_spec | ietf_rfc
    number: str  # "23.502" or "9113"
    version: str = ""  # "18.14.0" for specs, "" for RFCs (RFCs never change)
    version_code: str = ""  # "ie0"
    release: str = ""  # "Rel-18"
    series: str = ""
    stage: int | None = None
    wg: str = ""
    title: str = ""
    url: str = ""
    local_path: str = ""
    sha256: str = ""
    label_text: str = ""  # overrides the computed label (TDocs, meeting reports)
    covers: list[str] = field(default_factory=list)  # procedures/topics the spec defines (specs.yaml)

    @property
    def label(self) -> str:
        """Human-readable citation used as the chunk prefix."""
        if self.label_text:
            return self.label_text
        if self.source_type == "3gpp_spec":
            return f"{self.doc_id} v{self.version} ({self.release})"
        return self.doc_id


@dataclass
class ParsedDoc:
    meta: DocMeta
    sections: list[Section]
    references: list[Reference] = field(default_factory=list)
    attachments: list[str] = field(default_factory=list)  # e.g. OpenAPI YAML files shipped in the spec ZIP
