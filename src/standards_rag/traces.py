"""Sample call-flow traces (PCAP/PCAPNG) and NF logs from local files, listed in input/traces.yaml.

A packet capture becomes one document:
- "Overview": what the capture is, the network elements and the protocols seen;
- "Call flow": one row per signalling message (frame, time, from, to, protocol, message);
- one section per message with its decoded content: the protocol tree from tshark, compacted
  (bit patterns, lengths, spare bits and wrapper nodes removed), or for SBI (HTTP/2) the method,
  path, status, headers and JSON body, with each response paired with its request.

A log file becomes one document with an overview and the (optionally filtered) log lines.

Traces are examples from one implementation, not normative text; their chunk prefix says so.
"""

from __future__ import annotations

import glob
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

from .layout import Layout, load_layout
from .models import Block, DocMeta, ParsedDoc, Section
from .paths import rel

log = logging.getLogger("standards_rag.traces")

FORMAT_VERSION = "1"  # bump when the conversion changes, so existing traces are re-processed
PCAP_SUFFIXES = (".pcap", ".pcapng", ".cap", ".pcap.gz", ".pcapng.gz")
TSHARK_CANDIDATES = ("/Applications/Wireshark.app/Contents/MacOS/tshark", "/opt/homebrew/bin/tshark",
                     "/usr/local/bin/tshark", "/usr/bin/tshark")
# 3GPP signalling. GTP-U user data (message type 255) is left out; HTTP/2 only HEADERS and DATA frames.
DEFAULT_DISPLAY_FILTER = (
    "ngap || s1ap || x2ap || xnap || f1ap || e1ap || nas-5gs || nas-eps || nr-rrc || lte_rrc || pfcp || "
    "gtpv2 || (gtp && gtp.message != 255) || diameter || sip || http2.type == 0 || http2.type == 1"
)
# Protocols shown in full in the per-message decode (tshark -O); HTTP/2 is handled separately.
DETAIL_PROTOCOLS = "ngap,s1ap,x2ap,xnap,f1ap,e1ap,nas-5gs,nas-eps,nr-rrc,lte_rrc,pfcp,gtpv2,gtp,diameter,sip"
# Well-known SCTP server ports: (server, client) node names.
SCTP_ROLES = {"38412": ("AMF", "gNB"), "36412": ("MME", "eNB"), "38472": ("gNB-CU", "gNB-DU"),
              "38462": ("gNB-CU-CP", "gNB-CU-UP")}
SBI_SERVICE_RE = re.compile(r"^/n([a-z0-9]+)-")
NF_USER_AGENT_RE = re.compile(r"^([A-Z][A-Z0-9]{2,6})(?:-|$)")
SCTP_CONTROL_RE = re.compile(
    r"^(?:(?:SACK|INIT_ACK|INIT|COOKIE_ECHO|COOKIE_ACK|HEARTBEAT_ACK|HEARTBEAT|DATA)\b(?:\s*\([^)]*\))?\s*,\s*)+")
BIT_PATTERN_RE = re.compile(r"^[01.]{4}(?: [01.]{4})* = ")
HEX_VALUE_RE = re.compile(r"^(.*?: )([0-9a-f]{48,})$")
DROP_LINE_RE = re.compile(
    r"^(?:Spare\b|Reserved\b|Padding\b|Length\b|IE Length\b|IE Type\b|Element ID\b|criticality\b|id: id-|"
    r"ProtocolIE-Field$|ProtocolIE-SingleContainer$|value$|Extraneous Data|Spare Half Octet|"
    r"Extended protocol discriminator|Message Length\b|\[)"
)
MAX_DETAIL_LINES = 400


@dataclass
class TraceEntry:
    path: str  # file, folder or glob, relative to traces.yaml
    title: str = ""
    type: str = "auto"  # auto | pcap | log
    description: str = ""
    network: str = ""  # where it was captured: "free5GC v3.0 lab", "vendor X pre-production"
    release: str = ""
    procedures: list[str] = field(default_factory=list)  # layout node ids (resolved)
    nodes: dict[str, str] = field(default_factory=dict)  # "ip" or "ip:port" -> network element name
    decode_as: list[str] = field(default_factory=list)  # tshark -d values, e.g. "tcp.port==7777,http2"
    display_filter: str = ""
    include: list[str] = field(default_factory=list)  # logs: keep only lines matching one of these regexes
    max_messages: int = 2000
    max_lines: int = 20000


@dataclass
class TraceSettings:
    path: Path
    tshark: str | None = None
    display_filter: str = DEFAULT_DISPLAY_FILTER
    layout: Layout | None = None
    traces: list[TraceEntry] = field(default_factory=list)


def load_traces(path: Path) -> TraceSettings:
    path = Path(path)
    raw = yaml.safe_load(path.read_text()) or {}
    layout = None
    if raw.get("procedure_layout"):
        layout_path = (path.parent / raw["procedure_layout"]).resolve()
        if not layout_path.exists():
            raise ValueError(f"{path}: procedure_layout file {layout_path} not found")
        layout = load_layout(layout_path)
    settings = TraceSettings(path=path, tshark=raw.get("tshark"),
                             display_filter=str(raw.get("display_filter") or DEFAULT_DISPLAY_FILTER), layout=layout)
    for i, item in enumerate(raw.get("traces") or [], 1):
        where = f"{path}: traces[{i}]"
        if not isinstance(item, dict) or not item.get("path"):
            raise ValueError(f"{where}: each entry needs a 'path'")
        kind = str(item.get("type", "auto")).lower()
        if kind not in ("auto", "pcap", "log"):
            raise ValueError(f"{where}: 'type' must be auto, pcap or log, got {kind!r}")
        procedures = []
        for name in item.get("procedures") or []:
            if layout is None:
                raise ValueError(f"{where}: 'procedures' needs 'procedure_layout' to be set")
            try:
                procedures.append(layout.resolve(str(name)).id)
            except KeyError as exc:
                raise ValueError(f"{where}: {exc.args[0]}") from None
        for pattern in item.get("include") or []:
            try:
                re.compile(str(pattern))
            except re.error as exc:
                raise ValueError(f"{where}: bad 'include' pattern {pattern!r}: {exc}") from None
        settings.traces.append(TraceEntry(
            path=str(item["path"]), title=str(item.get("title") or ""), type=kind,
            description=str(item.get("description") or "").strip(), network=str(item.get("network") or ""),
            release=str(item.get("release") or ""), procedures=procedures,
            nodes={str(k): str(v) for k, v in (item.get("nodes") or {}).items()},
            decode_as=[str(d) for d in item.get("decode_as") or []],
            display_filter=str(item.get("display_filter") or ""),
            include=[str(p) for p in item.get("include") or []],
            max_messages=int(item.get("max_messages", 2000)), max_lines=int(item.get("max_lines", 20000)),
        ))
    return settings


def is_pcap(path: Path) -> bool:
    return path.name.lower().endswith(PCAP_SUFFIXES)


def expand(settings: TraceSettings, entry: TraceEntry) -> list[tuple[Path, str]]:
    """(file, kind) for an entry: a file, every file in a folder (recursive), or a glob.

    A single file is a capture when its name ends in .pcap/.pcapng/.cap (optionally .gz), else a log.
    In a folder or glob, only captures are taken, unless the entry says 'type: log' (then every file).
    """
    expanded = os.path.expanduser(entry.path)
    target = Path(expanded) if os.path.isabs(expanded) else settings.path.parent / expanded
    if any(c in entry.path for c in "*?["):
        files, single = [Path(p) for p in sorted(glob.glob(str(target), recursive=True))], False
    elif target.is_dir():
        files, single = sorted(target.rglob("*")), False
    elif target.exists():
        files, single = [target], True
    else:
        raise FileNotFoundError(f"{settings.path}: trace path {target} does not exist")
    out = []
    for f in files:
        if not f.is_file() or f.name.startswith("."):
            continue
        if entry.type == "log" or (entry.type == "auto" and single and not is_pcap(f)):
            out.append((f.resolve(), "log"))
        elif is_pcap(f) or (entry.type == "pcap" and single):
            out.append((f.resolve(), "pcap"))
    if not out:
        raise FileNotFoundError(f"{settings.path}: no trace files found for {entry.path!r}")
    return out


def find_tshark(configured: str | None) -> str:
    for candidate in (configured, os.environ.get("TSHARK"), shutil.which("tshark"), *TSHARK_CANDIDATES):
        if candidate and Path(candidate).exists():
            return candidate
    raise FileNotFoundError("tshark not found: install Wireshark (brew install --cask wireshark) or set "
                            "'tshark:' in traces.yaml or the TSHARK environment variable")


def doc_id_for(path: Path, kind: str) -> str:
    return f"{'Trace' if kind == 'pcap' else 'Log'} {path.name}"


def fingerprint(file_sha: str, entry: TraceEntry, display_filter: str) -> str:
    """Changes when the file or anything that affects its conversion changes."""
    settings = {k: v for k, v in asdict(entry).items() if k not in ("title", "description", "procedures")}
    blob = json.dumps([FORMAT_VERSION, file_sha, settings, display_filter, entry.title, entry.description],
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def trace_label(doc_id: str, entry: TraceEntry, kind: str) -> str:
    what = "packet capture" if kind == "pcap" else "log"
    parts = [f"example {what}, not normative"]
    if entry.network:
        parts.append(entry.network)
    if entry.release:
        parts.append(entry.release)
    title = f' "{entry.title}"' if entry.title else ""
    return f"{doc_id} ({'; '.join(parts)}){title}"


# ---------------------------------------------------------------------------------------------- tshark


def _run(tshark: str, args: list[str]) -> str:
    proc = subprocess.run([tshark, *args], capture_output=True, text=True, errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"tshark failed ({' '.join(args[:4])} ...): {proc.stderr.strip()[:500]}")
    return proc.stdout


def _base_args(path: Path, entry: TraceEntry) -> list[str]:
    args = ["-r", str(path), "-n", "-o", "nas-5gs.null_decipher:TRUE"]
    for d in entry.decode_as:
        args += ["-d", d]
    return args


FLOW_FIELDS = ("frame.number", "frame.time_relative", "ip.src", "ip.dst", "ipv6.src", "ipv6.dst",
               "sctp.srcport", "sctp.dstport", "tcp.srcport", "tcp.dstport", "udp.srcport", "udp.dstport",
               "tcp.stream", "_ws.col.Protocol", "_ws.col.Info")


def read_flow(tshark: str, path: Path, entry: TraceEntry, display_filter: str) -> list[dict]:
    args = _base_args(path, entry) + ["-Y", display_filter, "-T", "fields", "-E", "separator=\t",
                                      "-E", "occurrence=f"]
    for f in FLOW_FIELDS:
        args += ["-e", f]
    rows = []
    for line in _run(tshark, args).splitlines():
        values = line.split("\t")
        if len(values) < len(FLOW_FIELDS):
            continue
        rows.append(dict(zip(FLOW_FIELDS, values)))
    return rows


def read_http2(tshark: str, path: Path, entry: TraceEntry) -> dict[str, list[dict]]:
    """frame number -> HTTP/2 HEADERS/DATA frames: {stream, type, headers [(name, value)], data (bytes)}."""
    args = _base_args(path, entry) + ["-Y", "http2.type == 0 || http2.type == 1", "-T", "json",
                                      "--no-duplicate-keys", "-J", "frame tcp http2"]
    out: dict[str, list[dict]] = {}
    for packet in json.loads(_run(tshark, args) or "[]"):
        layers = packet["_source"]["layers"]
        frame_no = _first(layers.get("frame", {}).get("frame.number"))
        tcp_stream = _first(layers.get("tcp", {}).get("tcp.stream"))
        for h2 in _as_list(layers.get("http2")):
            for s in _as_list(h2.get("http2.stream")):
                ftype = _first(s.get("http2.type"))
                if ftype not in ("0", "1"):
                    continue
                headers = [(_first(h.get("http2.header.name")), _first(h.get("http2.header.value")))
                           for h in _as_list(s.get("http2.header"))]
                data = _first(s.get("http2.data.data")) or ""
                out.setdefault(frame_no, []).append({
                    "stream": f"{tcp_stream}/{_first(s.get('http2.streamid'))}", "type": ftype,
                    "headers": [(n, v) for n, v in headers if n],
                    "data": bytes.fromhex(data.replace(":", "")) if data else b"",
                })
    return out


def read_details(tshark: str, path: Path, entry: TraceEntry, display_filter: str) -> dict[str, list[str]]:
    """frame number -> compacted protocol tree lines (non-HTTP/2 signalling)."""
    args = _base_args(path, entry) + ["-Y", display_filter, "-V", "-O", DETAIL_PROTOCOLS]
    frames: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in _run(tshark, args).splitlines():
        m = re.match(r"^Frame (\d+):", line)
        if m:
            current = frames.setdefault(m.group(1), [])
            continue
        if current is not None:
            current.append(line)
    return {k: compact_tree(v) for k, v in frames.items()}


def _first(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


# ------------------------------------------------------------------------------------------ conversion


def compact_tree(lines: list[str]) -> list[str]:
    """Shorten tshark -V output to what an engineer reads: decoded names and values, re-indented.

    Layers shown on one line (frame, link, IP, transport) are dropped; bit patterns, lengths, spare bits,
    generated fields and wrapper nodes are removed; long hex values are replaced by their size.
    """
    items = []  # (indent, text)
    for i, raw in enumerate(lines):
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        text = BIT_PATTERN_RE.sub("", raw.strip())
        if indent == 0:
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not nxt.startswith(" "):
                continue  # a layer without detail
        if DROP_LINE_RE.match(text):
            items.append((indent, None))
            continue
        hexed = HEX_VALUE_RE.match(text)
        if hexed:
            text = f"{hexed.group(1)}<{len(hexed.group(2)) // 2} bytes>"
        items.append((indent, text))
    out: list[str] = []
    stack: list[int] = []  # indents of the kept ancestors
    for indent, text in items:
        while stack and stack[-1] >= indent:
            stack.pop()
        if text is None:
            continue
        out.append("  " * len(stack) + text)
        stack.append(indent)
    return out


def _endpoint(row: dict, side: str) -> tuple[str, str]:
    ip = row.get(f"ip.{side}") or row.get(f"ipv6.{side}") or "?"
    port = row.get(f"sctp.{side}port") or row.get(f"tcp.{side}port") or row.get(f"udp.{side}port") or ""
    return ip, port


class NodeNamer:
    """Names endpoints: configured nodes first, then SCTP roles, SBI service names and user agents."""

    def __init__(self, configured: dict[str, str]):
        self.configured = configured
        self.learned: dict[str, str] = {}

    def learn(self, ip: str, port: str, name: str) -> None:
        self.learned.setdefault(f"{ip}:{port}", name)

    def name(self, ip: str, port: str) -> str:
        key = f"{ip}:{port}" if port else ip
        for k in (key, ip):
            if k in self.configured:
                return self.configured[k]
        return self.learned.get(key, key)


def _sctp_roles(rows: list[dict], namer: NodeNamer) -> None:
    for r in rows:
        src, dst = _endpoint(r, "src"), _endpoint(r, "dst")
        for (ip, port), (other_ip, other_port) in ((dst, src), (src, dst)):
            if port in SCTP_ROLES and r.get("sctp.srcport"):
                server, client = SCTP_ROLES[port]
                namer.learn(ip, port, server)
                namer.learn(other_ip, other_port, client)


def _sbi_messages(http2: dict[str, list[dict]], rows_by_frame: dict[str, dict], namer: NodeNamer) -> dict[str, dict]:
    """frame -> {title, lines}: requests and responses, bodies attached, responses paired with requests."""
    requests: dict[str, str] = {}  # stream -> "POST /path"
    last: dict[str, dict] = {}  # stream -> the message the next DATA frame belongs to
    out: dict[str, dict] = {}
    for frame in sorted(http2, key=int):
        row = rows_by_frame.get(frame, {})
        src, dst = _endpoint(row, "src"), _endpoint(row, "dst")
        for f in http2[frame]:
            headers = dict(f["headers"])
            if f["type"] == "1":
                method, path, status = headers.get(":method"), headers.get(":path", ""), headers.get(":status")
                if method:
                    m = SBI_SERVICE_RE.match(path)
                    if m:
                        namer.learn(*dst, m.group(1).upper())
                    ua = NF_USER_AGENT_RE.match(headers.get("user-agent", ""))
                    if ua:
                        namer.learn(*src, ua.group(1))
                    title = f"{method} {path}"
                    requests[f["stream"]] = title
                elif status:
                    reason = row.get("_ws.col.Info", "").split(f"{status} ", 1)[-1].split(",")[0] if status else ""
                    title = f"{status} {reason}".strip()
                    if f["stream"] in requests:
                        title += f" (response to {requests[f['stream']]})"
                else:
                    continue
                shown = [f"{n}: {v}" for n, v in f["headers"]
                         if n in (":method", ":path", ":status", "content-type", "location", "user-agent", ":authority")]
                msg = out.setdefault(frame, {"title": title, "lines": []})
                if msg["title"] != title:
                    msg["title"] += f"; {title}"
                msg["lines"] += shown
                last[f["stream"]] = msg
            elif f["data"] and f["stream"] in last:
                last[f["stream"]]["lines"] += body_lines(f["data"])
    return out


def body_lines(data: bytes) -> list[str]:
    """A JSON body pretty-printed; a multipart body as its JSON part plus a note on binary parts."""
    text = data.decode("utf-8", errors="replace")
    start = text.find("{")
    if start == -1:
        return [f"body: <{len(data)} bytes>"]
    try:
        obj, end = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        return [f"body: <{len(data)} bytes, not JSON>"]
    lines = ["body:"] + ["  " + line for line in json.dumps(obj, indent=1, ensure_ascii=False).splitlines()]
    if len(text) - start - end > 100:
        lines.append(f"  (+ {len(text) - start - end} bytes of further multipart content, e.g. a binary NAS or NGAP part)")
    return lines


def pcap_document(tshark: str, path: Path, entry: TraceEntry, meta: DocMeta, display_filter: str) -> ParsedDoc:
    rows = read_flow(tshark, path, entry, display_filter)
    if len(rows) > entry.max_messages:
        log.warning("%s: %d messages, only the first %d are kept (raise max_messages or narrow display_filter)",
                    path.name, len(rows), entry.max_messages, extra={"doc_id": meta.doc_id})
        rows = rows[: entry.max_messages]
    rows_by_frame = {r["frame.number"]: r for r in rows}
    namer = NodeNamer(entry.nodes)
    _sctp_roles(rows, namer)
    http2 = {k: v for k, v in read_http2(tshark, path, entry).items() if k in rows_by_frame}
    sbi = _sbi_messages(http2, rows_by_frame, namer)
    details = read_details(tshark, path, entry, display_filter)

    flow = ["No | Time (s) | From | To | Protocol | Message"]
    sections: list[Section] = []
    protocols: dict[str, int] = {}
    for r in rows:
        frame = r["frame.number"]
        src, dst = namer.name(*_endpoint(r, "src")), namer.name(*_endpoint(r, "dst"))
        proto = r["_ws.col.Protocol"]
        if frame in sbi:
            message = sbi[frame]["title"]
            proto = "SBI (HTTP/2)" + ("/" + proto.split("/", 1)[1] if "/" in proto else "")
        elif proto.startswith("HTTP2"):
            continue  # a DATA frame, shown with its HEADERS
        else:
            message = SCTP_CONTROL_RE.sub("", r["_ws.col.Info"]).strip()
        protocols[proto] = protocols.get(proto, 0) + 1
        time_s = f"{float(r['frame.time_relative'] or 0):.3f}"
        flow.append(f"{frame} | {time_s} | {src} | {dst} | {proto} | {message}")
        lines = (sbi[frame]["lines"] if frame in sbi else []) + details.get(frame, [])
        if len(lines) > MAX_DETAIL_LINES:
            lines = lines[:MAX_DETAIL_LINES] + [f"... ({len(lines) - MAX_DETAIL_LINES} more lines)"]
        title = f"Frame {frame}: {src} -> {dst} {proto} {message}"
        sections.append(Section(clause=title, title=title, parent="",
                                blocks=[Block("code", "\n".join(lines))] if lines else []))

    names = {namer.name(*_endpoint(r, side)) for r in rows for side in ("src", "dst")}
    named = sorted(n for n in names if not re.fullmatch(r"[\d.:a-fA-F\[\]?]+", n))
    unnamed = len(names) - len(named)
    between = ", ".join(named) + (f" and {unnamed} unnamed endpoints (address:port)" if unnamed else "")
    overview = [
        f"{entry.title or path.name}.",
        f"Packet capture {path.name}: {len(flow) - 1} signalling messages between {between or 'no nodes'}.",
        "Protocols: " + ", ".join(f"{p} ({n})" for p, n in sorted(protocols.items())) + ".",
    ]
    if entry.network:
        overview.append(f"Captured on: {entry.network}.")
    if entry.description:
        overview.append(entry.description)
    overview.append("This is an example from one implementation, not normative text; where it differs from "
                    "the specifications, the specifications apply.")
    head = [Section("Overview", "Overview", "", [Block("para", " ".join(overview))]),
            Section("Call flow", "Call flow", "", [Block("table", "\n".join(flow))])]
    return ParsedDoc(meta=meta, sections=head + sections)


def log_document(path: Path, entry: TraceEntry, meta: DocMeta) -> ParsedDoc:
    patterns = [re.compile(p) for p in entry.include]
    lines = []
    with path.open(errors="replace") as fh:
        for line in fh:
            line = line.rstrip()
            if line and (not patterns or any(p.search(line) for p in patterns)):
                lines.append(line)
    if len(lines) > entry.max_lines:
        log.warning("%s: %d lines, only the first %d are kept (raise max_lines or use include)",
                    path.name, len(lines), entry.max_lines, extra={"doc_id": meta.doc_id})
        lines = lines[: entry.max_lines]
    overview = [f"{entry.title or path.name}.", f"Log file {path.name}: {len(lines)} lines"
                + (f" matching {', '.join(entry.include)}" if entry.include else "") + "."]
    if entry.network:
        overview.append(f"Collected on: {entry.network}.")
    if entry.description:
        overview.append(entry.description)
    overview.append("This is an example from one implementation, not normative text.")
    return ParsedDoc(meta=meta, sections=[
        Section("Overview", "Overview", "", [Block("para", " ".join(overview))]),
        Section("Log", "Log", "", [Block("code", "\n".join(lines))] if lines else []),
    ])


# ------------------------------------------------------------------------------------------- ingestion


class TraceIngest:
    """Index the traces of a traces.yaml; independent of the spec and meeting pipeline."""

    def __init__(self, settings: TraceSettings, opts, prune: bool = False):
        from .embed import OllamaEmbedder
        from .store_lance import ChunkStore
        from .store_sqlite import SqliteLogHandler, SqliteStore

        self.settings = settings
        self.opts = opts
        self.prune = prune
        self.sqlite = SqliteStore(opts.data_dir / "rag.sqlite")
        self._log_handler = SqliteLogHandler(self.sqlite)
        logging.getLogger("standards_rag").addHandler(self._log_handler)
        self.embedder = self.lance = None
        if opts.embed:
            self.embedder = OllamaEmbedder(opts.ollama_url, opts.embed_model, opts.batch_size, dimensions=opts.embed_dim)
            self.lance = ChunkStore(opts.data_dir / "lancedb", self.embedder.dimension(), opts.embed_model)
        self.done_status = "indexed" if opts.embed else "parsed"
        self.failures: list[str] = []
        self.indexed: list[str] = []
        self.skipped: list[str] = []

    def close(self) -> None:
        logging.getLogger("standards_rag").removeHandler(self._log_handler)
        if self.embedder:
            self.embedder.close()
        self.sqlite.close()

    def run(self) -> None:
        from .http import sha256_file

        tshark = None
        seen: dict[str, Path] = {}
        for entry in self.settings.traces:
            try:
                files = expand(self.settings, entry)
            except FileNotFoundError as exc:
                self.failures.append(str(exc))
                log.error("%s", exc)
                continue
            for path, kind in files:
                doc_id = doc_id_for(path, kind)
                if doc_id in seen and seen[doc_id] != path:
                    msg = f"{path}: same file name as {seen[doc_id]}; rename one of them (documents are named by file name)"
                    self.failures.append(msg)
                    log.error("%s", msg, extra={"doc_id": doc_id})
                    continue
                seen[doc_id] = path
                try:
                    display_filter = entry.display_filter or self.settings.display_filter
                    key = fingerprint(sha256_file(path), entry, display_filter if kind == "pcap" else "")
                    row = self.sqlite.registry_get(doc_id, "")
                    if (not self.opts.force and row and row["sha256"] == key
                            and (row["status"] == self.done_status or row["status"] == "indexed")):
                        self.skipped.append(doc_id)
                    else:
                        meta = DocMeta(doc_id=doc_id, source_type="trace" if kind == "pcap" else "log",
                                       number=path.name, release=entry.release, title=entry.title or path.name,
                                       url=rel(path), local_path=str(path), sha256=key,
                                       label_text=trace_label(doc_id, entry, kind))
                        if kind == "pcap":
                            tshark = tshark or find_tshark(self.settings.tshark)
                            parsed = pcap_document(tshark, path, entry, meta, display_filter)
                        else:
                            parsed = log_document(path, entry, meta)
                        self._store(parsed)
                        self.indexed.append(doc_id)
                    self.sqlite.replace_trace_procedures(doc_id, entry.procedures)
                except FileNotFoundError as exc:  # tshark missing: every capture would fail
                    self.failures.append(str(exc))
                    log.error("%s", exc, extra={"doc_id": doc_id})
                    return
                except Exception as exc:
                    self.failures.append(f"{path}: {exc}")
                    log.exception("failed %s", path, extra={"doc_id": doc_id})
        if self.prune:
            for doc_id in self.sqlite.trace_documents():
                if doc_id not in seen:
                    self.sqlite.delete_document(doc_id, "")
                    if self.lance:
                        self.lance.replace_document(doc_id, "", [])
                    log.info("pruned %s (no longer in %s)", doc_id, self.settings.path.name, extra={"doc_id": doc_id})
        if self.lance and self.indexed:
            log.info("building full-text and scalar indexes")
            self.lance.build_indexes()

    def _store(self, parsed: ParsedDoc) -> None:
        from .pipeline import store_parsed

        store_parsed(parsed, self.sqlite, self.lance, self.embedder, self.opts.data_dir / "parsed",
                     self.opts.max_tokens, self.opts.min_tokens)
