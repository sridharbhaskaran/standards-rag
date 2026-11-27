import shutil
from pathlib import Path

import pytest

from standards_rag.chunk import make_chunks
from standards_rag.models import DocMeta
from standards_rag.pipeline import Options
from standards_rag.store_sqlite import SqliteStore
from standards_rag.traces import (
    DEFAULT_DISPLAY_FILTER, SCTP_CONTROL_RE, NodeNamer, TraceEntry, TraceIngest, _sbi_messages, body_lines,
    compact_tree, expand, fingerprint, find_tshark, load_traces, log_document, pcap_document, trace_label,
)

FREE5GC = Path(__file__).resolve().parents[1] / "data" / "pcap" / "free5gc.pcap"


def test_compact_tree():
    lines = [
        "Linux cooked capture v1",
        "Stream Control Transmission Protocol, Src Port: 9487, Dst Port: 38412",
        "NG Application Protocol (InitialUEMessage)",
        "    NGAP-PDU: initiatingMessage (0)",
        "        Item 1: id-NAS-PDU",
        "            ProtocolIE-Field",
        "                id: id-NAS-PDU (38)",
        "                criticality: reject (0)",
        "                value",
        "                    NAS-PDU: " + "7e" * 31,
        "                        Message type: Registration request (0x41)",
        "                        Length: 12",
        "                        .... 1... = Follow-On Request bit (FOR): Follow-on request pending",
        "                        [Expert Info (Note/Protocol): Extraneous Data]",
    ]
    assert compact_tree(lines) == [
        "NG Application Protocol (InitialUEMessage)",
        "  NGAP-PDU: initiatingMessage (0)",
        "    Item 1: id-NAS-PDU",
        "      NAS-PDU: <31 bytes>",
        "        Message type: Registration request (0x41)",
        "        Follow-On Request bit (FOR): Follow-on request pending",
    ]


def test_sctp_control_prefix():
    info = "SACK (Ack=1, Arwnd=106496) , DownlinkNASTransport, Authentication request"
    assert SCTP_CONTROL_RE.sub("", info) == "DownlinkNASTransport, Authentication request"
    assert SCTP_CONTROL_RE.sub("", "InitialUEMessage, Registration request") == "InitialUEMessage, Registration request"


def test_body_lines():
    assert body_lines(b'{"dnn":"internet"}') == ["body:", "  {", '   "dnn": "internet"', "  }"]
    multipart = b'--b\r\nContent-Type: application/json\r\n\r\n{"a":1}\r\n--b\r\n' + b"\x00" * 150
    assert body_lines(multipart)[-1].startswith("  (+ ")
    assert body_lines(b"\x01\x02") == ["body: <2 bytes>"]


def test_sbi_pairing_and_names():
    rows = {
        "4": {"ip.src": "127.0.0.1", "ip.dst": "127.0.0.1", "tcp.srcport": "37824", "tcp.dstport": "29518",
              "_ws.col.Info": "HEADERS[3]: POST /namf-comm/v1/subscriptions"},
        "5": {"ip.src": "127.0.0.1", "ip.dst": "127.0.0.1", "tcp.srcport": "37824", "tcp.dstport": "29518"},
        "9": {"ip.src": "127.0.0.1", "ip.dst": "127.0.0.1", "tcp.srcport": "29518", "tcp.dstport": "37824",
              "_ws.col.Info": "HEADERS[3]: 201 Created"},
    }
    http2 = {
        "4": [{"stream": "0/3", "type": "1", "data": b"", "headers": [
            (":method", "POST"), (":path", "/namf-comm/v1/subscriptions"), ("user-agent", "SMF-1")]}],
        "5": [{"stream": "0/3", "type": "0", "headers": [], "data": b'{"amfStatusUri":"x"}'}],
        "9": [{"stream": "0/3", "type": "1", "data": b"", "headers": [(":status", "201")]}],
    }
    namer = NodeNamer({})
    out = _sbi_messages(http2, rows, namer)
    assert out["4"]["title"] == "POST /namf-comm/v1/subscriptions"
    assert '   "amfStatusUri": "x"' in out["4"]["lines"]
    assert out["9"]["title"] == "201 Created (response to POST /namf-comm/v1/subscriptions)"
    assert namer.name("127.0.0.1", "29518") == "AMF" and namer.name("127.0.0.1", "37824") == "SMF"
    assert NodeNamer({"127.0.0.1:29518": "AMF-1"}).name("127.0.0.1", "29518") == "AMF-1"


def _yaml(tmp_path, body, layout=True):
    if layout:
        (tmp_path / "layout.md").write_text("system procedure\n  - registration\n")
    path = tmp_path / "traces.yaml"
    path.write_text(("procedure_layout: layout.md\n" if layout else "") + body)
    return path


def test_load_and_expand(tmp_path):
    (tmp_path / "caps").mkdir()
    for name in ("a.pcap", "b.pcapng", "notes.txt", ".DS_Store"):
        (tmp_path / "caps" / name).write_text("x")
    (tmp_path / "amf.log").write_text("x")
    s = load_traces(_yaml(tmp_path, (
        "traces:\n  - {path: caps, procedures: [Registration], nodes: {10.0.0.1: SMF}}\n"
        "  - {path: amf.log}\n  - {path: 'caps/*.txt', type: log}\n")))
    caps, log_file, glob_logs = s.traces
    assert caps.procedures == ["registration"] and caps.nodes == {"10.0.0.1": "SMF"}
    assert [(p.name, k) for p, k in expand(s, caps)] == [("a.pcap", "pcap"), ("b.pcapng", "pcap")]
    assert [(p.name, k) for p, k in expand(s, log_file)] == [("amf.log", "log")]
    assert [(p.name, k) for p, k in expand(s, glob_logs)] == [("notes.txt", "log")]
    with pytest.raises(FileNotFoundError, match="does not exist"):
        expand(s, TraceEntry(path="missing.pcap"))


@pytest.mark.parametrize("body, message", [
    ("traces:\n  - {title: x}\n", "needs a 'path'"),
    ("traces:\n  - {path: a.pcap, type: video}\n", "'type' must be auto, pcap or log"),
    ("traces:\n  - {path: a.log, include: ['[']}\n", "bad 'include' pattern"),
    ("traces:\n  - {path: a.pcap, procedures: [paging]}\n", "paging"),
])
def test_load_validation(tmp_path, body, message):
    with pytest.raises(ValueError, match=message):
        load_traces(_yaml(tmp_path, body))
    with pytest.raises(ValueError, match="needs 'procedure_layout'"):
        load_traces(_yaml(tmp_path, "traces:\n  - {path: a.pcap, procedures: [registration]}\n", layout=False))


def test_fingerprint_ignores_procedures_only():
    base = TraceEntry(path="a.pcap", procedures=["registration"])
    same = TraceEntry(path="a.pcap", procedures=["session-setup"])
    other = TraceEntry(path="a.pcap", nodes={"10.0.0.1": "SMF"})
    assert fingerprint("f", base, "ngap") == fingerprint("f", same, "ngap")
    assert fingerprint("f", base, "ngap") != fingerprint("f", other, "ngap")
    assert fingerprint("f", base, "ngap") != fingerprint("g", base, "ngap")


def test_log_document(tmp_path):
    path = tmp_path / "amf.log"
    path.write_text("10:00 [gmm] Registration request\n10:01 [sbi] GET /nudm\n\n10:02 [gmm] Registration accept\n")
    entry = TraceEntry(path="amf.log", title="AMF registration", include=[r"\[gmm\]"])
    meta = DocMeta(doc_id="Log amf.log", source_type="log", number="amf.log",
                   label_text=trace_label("Log amf.log", entry, "log"))
    doc = log_document(path, entry, meta)
    assert doc.sections[1].blocks[0].text == "10:00 [gmm] Registration request\n10:02 [gmm] Registration accept"
    records, _ = make_chunks(doc)
    assert records[0]["text"].startswith('Log amf.log (example log, not normative) "AMF registration" Overview')


def test_trace_ingest_prune_and_procedure_map(tmp_path):
    (tmp_path / "layout.md").write_text("system procedure\n  - registration\n")
    (tmp_path / "a.log").write_text("[gmm] Registration request\n")
    (tmp_path / "b.log").write_text("[gmm] Deregistration request\n")
    opts = Options(data_dir=tmp_path / "data", embed=False)

    def run(body, prune=False):
        ingest = TraceIngest(load_traces(_yaml(tmp_path, body)), opts, prune=prune)
        ingest.run()
        ingest.close()
        return ingest

    first = run("traces:\n  - {path: a.log, procedures: [registration]}\n  - {path: b.log}\n")
    assert first.indexed == ["Log a.log", "Log b.log"] and not first.failures
    again = run("traces:\n  - {path: a.log, procedures: [registration]}\n  - {path: b.log}\n")
    assert again.indexed == [] and again.skipped == ["Log a.log", "Log b.log"]
    run("traces:\n  - {path: a.log, procedures: [registration]}\n", prune=True)
    db = SqliteStore(opts.data_dir / "rag.sqlite")
    assert db.trace_documents() == ["Log a.log"]
    assert [(r["doc_id"], r["node_id"]) for r in db.get_procedure_map()] == [("Log a.log", "registration")]
    db.close()


@pytest.mark.skipif(not FREE5GC.exists(), reason="sample capture data/pcap/free5gc.pcap not present")
def test_free5gc_capture():
    try:
        tshark = find_tshark(None)
    except FileNotFoundError:
        pytest.skip("tshark not installed")
    entry = TraceEntry(path=str(FREE5GC), nodes={"10.200.200.1": "SMF", "10.200.200.101": "UPF"})
    doc = pcap_document(tshark, FREE5GC, entry, DocMeta(doc_id="Trace free5gc.pcap", source_type="trace",
                                                        number="free5gc.pcap"), DEFAULT_DISPLAY_FILTER)
    flow = doc.sections[1].blocks[0].text
    assert "| gNB | AMF | NGAP/NAS-5GS | InitialUEMessage, Registration request" in flow
    assert "| AUSF | 127.0.0.1:55922 | SBI (HTTP/2) | 201 Created (response to POST /nausf-auth/v1/ue-authentications)" in flow
    assert "| SMF | UPF | PFCP | PFCP Session Establishment Request" in flow
    assert "AMF, AUSF, PCF, SMF, UDM, UDR, UPF, gNB" in doc.sections[0].blocks[0].text
