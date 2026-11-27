import copy

import pytest
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from standards_rag.config import MeetingSelection, load_spec_list
from standards_rag.meetings import (
    Entry, agenda_matches, is_cr, keep_report_section, list_dir, meeting_label, meeting_token, pick_report,
    read_tdoc_list, referenced_tdocs, select_tdocs, tdoc_label, wi_matches,
)
from standards_rag.models import Block
from standards_rag.parse_spec import build_sections, read_docx_blocks
from standards_rag.store_lance import scope_filter
from standards_rag.store_sqlite import SqliteStore


def test_meeting_token():
    assert meeting_token("TSGS2_177_Prague_2026-10") == "177"
    assert meeting_token("TSGR2_135bis") == "135bis"
    assert meeting_token("TSGCT4_98e_meeting") == "98e"
    assert meeting_token("CT4_137_Prague-2026-10") == "137"
    assert meeting_token("TSGS_95E_Electronic_2022_03") == "95E"


def test_agenda_and_wi_matching():
    assert agenda_matches("20.6.5", ["20.6"]) and agenda_matches("20.6.5", ["20.6.5"])
    assert not agenda_matches("20.60", ["20.6"]) and not agenda_matches("", ["20.6"])
    assert wi_matches(["5GSAT_Ph4-ARC"], ["5GSAT*"]) and wi_matches(["fs_6g_arc"], ["FS_6G_ARC"])
    assert not wi_matches(["NR_NTN_enh-Core"], ["5GSAT*"])


ROWS = [
    {"tdoc": "S2-1", "status": "agreed", "type": "CR", "agenda_item": "20.1.2", "related_wis": "5GSAT_Ph4-ARC"},
    {"tdoc": "S2-2", "status": "noted", "type": "discussion", "agenda_item": "20.1.2", "related_wis": "5GSAT_Ph4-ARC"},
    {"tdoc": "S2-3", "status": "approved", "type": "LS out", "agenda_item": "9.2.2", "related_wis": "5GSAT_Ph2, NR_NTN"},
    {"tdoc": "S2-4", "status": "revised", "type": "CR", "agenda_item": "20.1.2", "related_wis": "5GSAT_Ph4-ARC"},
    {"tdoc": "S2-5", "status": "approved", "type": "pCR", "agenda_item": "20.6.5", "related_wis": "FS_6G_ARC"},
]


def _ids(rows):
    return [r["tdoc"] for r in rows]


def test_select_tdocs():
    sel = MeetingSelection("SA", "WG2", ["177"], work_items=["5GSAT*"])
    assert _ids(select_tdocs(ROWS, sel)) == ["S2-1", "S2-3"]                 # status filter: no noted/revised
    sel = MeetingSelection("SA", "WG2", ["177"], agenda_items=["20.6"], work_items=["5GSAT_Ph2"])
    assert _ids(select_tdocs(ROWS, sel)) == ["S2-3", "S2-5"]                 # WI OR agenda item
    sel = MeetingSelection("SA", "WG2", ["177"], work_items=["5GSAT*"], statuses=["noted"])
    assert _ids(select_tdocs(ROWS, sel)) == ["S2-2"]
    sel = MeetingSelection("SA", "WG2", ["177"], types=["cr"])
    assert _ids(select_tdocs(ROWS, sel)) == ["S2-1"]                         # no WI/agenda filter: all CRs


def test_pick_report_highest_version():
    entries = [Entry(n, "u/" + n) for n in (
        "S2-177_Draft_Report_v005.zip", "S2-177_Draft_Report_v006_rm.zip", "Skeleton.doc", "notes.zip", "Old")]
    assert pick_report(entries).name == "S2-177_Draft_Report_v006_rm.zip"
    assert pick_report([Entry("Agenda.zip", "u")]) is None


def test_keep_report_section():
    sel = MeetingSelection("SA", "WG2", ["177"], work_items=["FS_6G_ARC"], agenda_items=["9.2"])
    assert keep_report_section("9.2.2", "NTN", "", sel, set())
    assert keep_report_section("20.6.5", "Study on 6G (FS_6G_ARC) - QoS", "", sel, set())
    assert keep_report_section("7.1", "Other", "S2-2610935 was agreed.", sel, {"S2-2610935"})
    assert not keep_report_section("7.1", "Other", "nothing relevant", sel, {"S2-2610935"})
    assert keep_report_section("7.1", "Other", "x", MeetingSelection("SA", "WG2", ["177"]), set())


def test_meeting_label_and_tdoc_label():
    sel = MeetingSelection("SA", "WG2", ["177"])
    assert meeting_label("TDoc_List_Meeting_SA2#177.xlsx", sel, "177") == "SA2#177"
    assert meeting_label("odd.xlsx", sel, "177") == "SA2#177"
    assert meeting_label("odd.xlsx", MeetingSelection("RAN", "TSG", ["110"]), "110") == "RAN#110"
    row = {"tdoc": "C4-264374", "type": "CR", "agenda_item": "20.48", "related_wis": "5GSAT_Ph4-CT",
           "cr": "2139", "spec": "29.274", "release": "Rel-20", "status": "agreed", "title": "Extended QoS"}
    assert tdoc_label(row, "CT4#137") == ('TDoc C4-264374 (CR; CT4#137; agenda item 20.48; WI 5GSAT_Ph4-CT; '
                                         'CR 2139 to TS 29.274; Rel-20; status: agreed) "Extended QoS"')


def test_read_tdoc_list(tmp_path):
    import openpyxl

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "TDoc_List"
    ws.append(["TDoc", "Title", "Type", "Agenda item", "TDoc Status", "Related WIs", "CR", "Unused"])
    ws.append(["S2-1", "A CR", "CR", "20.1.2", "agreed", "5GSAT_Ph4-ARC", 4009.0, "x"])
    ws.append(["S2-2", "LS", "LS out", 9.2, "approved", None, None, None])
    for _ in range(5):
        ws.append([None] * 8)                         # padding rows, as in the real spreadsheets
    ws.append(["S2-3", "after padding", "CR", "1", "noted", "", "", ""])
    path = tmp_path / "TDoc_List_Meeting_SA2#177.xlsx"
    wb.save(path)
    rows = read_tdoc_list(path)
    assert [r["tdoc"] for r in rows] == ["S2-1", "S2-2", "S2-3"]
    assert rows[0]["cr"] == "4009" and rows[0]["status"] == "agreed" and rows[1]["related_wis"] == ""
    assert "spec" not in rows[0]                      # columns absent from the sheet are simply missing


class FakeResponse:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


class FakeClient:
    def __init__(self, pages):
        self.pages = pages

    def get(self, url):
        return FakeResponse(self.pages[url]) if url in self.pages else FakeResponse("", 404)


def test_list_dir_decodes_and_keeps_direct_children():
    url = "https://www.3gpp.org/ftp/tsg_sa/WG2_Arch/TSGS2_177_Prague_2026-10/Docs/"
    html = ('<a href="https://www.3gpp.org/ftp/tsg_sa/WG2_Arch/TSGS2_177_Prague_2026-10/">up</a>'
            f'<a href="{url}S2-2610938.zip">a</a>'
            f'<a href="{url}TDoc_List_Meeting_SA2%23177.xlsx">b</a>'
            f'<a href="{url}Revisions">c</a>'
            '<a href="https://www.3gpp.org/ftp/other/x.zip">d</a>')
    entries = list_dir(FakeClient({url: html}), url)
    assert [e.name for e in entries] == ["S2-2610938.zip", "TDoc_List_Meeting_SA2#177.xlsx", "Revisions"]
    assert [e.is_dir for e in entries] == [False, False, True]


def _specs(tmp_path, meetings_yaml):
    (tmp_path / "layout.md").write_text("system procedure\n  - session setup\n")
    path = tmp_path / "specs.yaml"
    path.write_text("base_url: https://example/archive\nprocedure_layout: layout.md\n"
                    "series:\n  - number: '23'\n    specs:\n      - {spec: '23.502', version: '18.14.0'}\n"
                    f"meetings:\n{meetings_yaml}")
    return path


def test_meetings_config(tmp_path):
    cfg = load_spec_list(_specs(tmp_path, (
        "  statuses: [Approved, agreed]\n  max_tdocs: 50\n  selections:\n"
        "    - {tsg: sa, group: wg2, meetings: [177, '135bis'], work_items: ['5GSAT*'], layers: [Session Setup]}\n"
        "    - {tsg: CT, group: TSG, meetings: ['110'], statuses: [noted], report: false}\n"))).meetings
    a, b = cfg.selections
    assert (a.tsg, a.group, a.meetings, a.statuses, a.max_tdocs, a.layers) == (
        "SA", "WG2", ["177", "135bis"], ["approved", "agreed"], 50, ["session-setup"])
    assert (b.group, b.statuses, b.report) == ("TSG", ["noted"], False)


def test_work_item_sets(tmp_path):
    cfg = load_spec_list(_specs(tmp_path, (
        "  work_item_sets:\n    nr: [NR_newRAT, NR_IAB]\n    sec: [5GS_Ph1-SEC, NR_IAB]\n  selections:\n"
        "    - {tsg: RAN, group: WG2, meetings: ['136'], work_items: [X1], work_item_sets: [nr, sec]}\n"))).meetings
    assert cfg.selections[0].work_items == ["X1", "NR_newRAT", "NR_IAB", "5GS_Ph1-SEC"]
    with pytest.raises(ValueError, match="unknown work_item_sets entry 'core'"):
        load_spec_list(_specs(tmp_path, "  selections:\n    - {tsg: SA, group: WG2, meetings: ['1'], work_item_sets: [core]}\n"))


def test_find_meeting_folder_by_exact_name():
    from standards_rag.meetings import find_meeting_folder
    url = "https://www.3gpp.org/ftp/tsg_ran/WG1_RL1/"
    html = f'<a href="{url}TSGR1_100b">a</a><a href="{url}TSGR1_100b_e">b</a><a href="{url}TSGR1_101">c</a>'
    client, group = FakeClient({url: html}), Entry("WG1_RL1", url)
    assert find_meeting_folder(client, group, "TSGR1_100b_e").name == "TSGR1_100b_e"
    assert find_meeting_folder(client, group, "101").name == "TSGR1_101"
    with pytest.raises(Exception, match="ambiguous.*give the folder name"):
        find_meeting_folder(client, group, "100b")


@pytest.mark.parametrize("bad, message", [
    ("{tsg: GERAN, group: WG2, meetings: ['1']}", "'tsg' must be one of"),
    ("{tsg: SA, group: SA2, meetings: ['1']}", "'group' must be WG1"),
    ("{tsg: SA, group: WG2}", "at least one meeting"),
    ("{tsg: SA, group: WG2, meetings: ['1'], layers: [handover]}", "unknown procedure layer"),
])
def test_meetings_config_validation(tmp_path, bad, message):
    with pytest.raises(ValueError, match=message):
        load_spec_list(_specs(tmp_path, f"  selections:\n    - {bad}\n"))


def test_tracked_changes_and_cover_page(tmp_path):
    doc = Document()
    doc.add_paragraph("3GPP TSG-SA WG2 Meeting #177  S2-2610935")
    doc.add_paragraph("Reason for change: clarify broadcast")
    doc.add_heading("4.3.12\tIMS emergency", level=1)
    p = doc.add_paragraph("cell may indicate support in ")
    deleted, inserted = OxmlElement("w:del"), OxmlElement("w:ins")
    run_del, run_ins = copy.deepcopy(p.runs[0]._r), copy.deepcopy(p.runs[0]._r)
    del_text = run_del.find(qn("w:t"))
    del_text.tag = qn("w:delText")
    del_text.text = "any "
    run_ins.find(qn("w:t")).text = "broadcast information"
    deleted.append(run_del)
    inserted.append(run_ins)
    p._p.append(deleted)
    p._p.append(inserted)
    path = tmp_path / "cr.docx"
    doc.save(path)

    plain, _ = read_docx_blocks(path)
    full, _ = read_docx_blocks(path, include_insertions=True)
    assert plain[-1].text == "cell may indicate support in"          # python-docx drops the insertion
    assert full[-1].text == "cell may indicate support in broadcast information"  # deletion dropped too

    sections = build_sections(full, "Cover page")
    assert [s.clause for s in sections] == ["front", "4.3.12"]
    assert sections[0].blocks[1].text == "Reason for change: clarify broadcast"
    assert [s.clause for s in build_sections(full)] == ["4.3.12"]     # specs: front matter dropped
    assert build_sections([Block("heading", "1\tScope", "Heading 1")], "Cover page")[0].clause == "1"


def test_scope_filter_groups_whole_documents():
    where = scope_filter([("C4-1", "", ""), ("C4-2", "", ""), ("TS 23.502", "18.14.0", "4.3.2")])
    assert where == ("(doc_id = 'TS 23.502' AND version = '18.14.0' AND (clause_path = '4.3.2' OR "
                     "clause_path LIKE '4.3.2.%')) OR (doc_id IN ('C4-1', 'C4-2') AND version = '')")


def test_referenced_tdocs_and_is_cr():
    texts = ["SA WG2 Meeting #177\tS2-2610997 (rev. S2-2610932, S2-2610552)",
             "Reason for change: see the discussion in S2-2610552 and LS S4-261695 / R2-2605932; C4-264253, SP-260123."]
    assert referenced_tdocs(texts, "S2-2610997") == [
        "S2-2610932", "S2-2610552", "S4-261695", "R2-2605932", "C4-264253", "SP-260123"]
    assert referenced_tdocs(["TS 23.501 [2], clause 5.6-1, IETF RFC 9110"], "S2-1") == []
    assert is_cr({"type": "CR"}) and is_cr({"type": "pCR"}) and is_cr({"type": "draft CR"})
    assert not is_cr({"type": "discussion"}) and not is_cr({})
    assert "cited by S2-2610997" in tdoc_label({"tdoc": "S2-2610552", "type": "discussion"}, "SA2#177", ["S2-2610997"])


def test_discussion_papers_config(tmp_path):
    sel = "  selections:\n    - {tsg: SA, group: WG2, meetings: ['1']}\n"
    assert load_spec_list(_specs(tmp_path, sel)).meetings.discussion_papers is True
    assert load_spec_list(_specs(tmp_path, "  discussion_papers: false\n" + sel)).meetings.discussion_papers is False


def test_cited_discussion_papers(tmp_path):
    db = SqliteStore(tmp_path / "rag.sqlite")
    rows = [
        {"tdoc": "S2-10", "type": "CR", "status": "agreed"},
        {"tdoc": "S2-11", "type": "CR", "status": "noted"},
        {"tdoc": "S2-20", "type": "discussion", "status": "noted"},
        {"tdoc": "S2-21", "type": "discussion", "status": "noted"},
        {"tdoc": "S2-30", "type": "pCR", "status": "revised"},
    ]
    db.save_meeting("SA2#177", "SA", "WG2", "177", "https://x/ftp/tsg_sa/WG2_Arch/TSGS2_177/", "", None, rows, {"S2-10"})
    db.save_tdoc_references("S2-10", ["S2-20", "S2-30", "S4-999999"])  # selected CR
    db.save_tdoc_references("S2-11", ["S2-21"])                         # CR not selected (noted)
    found = db.cited_discussion_papers()
    assert [(r["tdoc"], r["cited_by"], r["cited_in"]) for r in found] == [("S2-20", "S2-10", "SA2#177")]
    assert found[0]["folder_url"].endswith("TSGS2_177/")
    assert db.unresolved_tdoc_references() == 1  # S4-999999: no crawled TDoc list has it
    assert db.has_tdoc_references("S2-10") and not db.has_tdoc_references("S2-20")

    db.replace_meeting_procedures("SA2#177", [("S2-10", "session-setup")])
    db.mark_discussion_paper("S2-20")
    db.add_meeting_procedures("SA2#177", "S2-20")
    assert db.stats()["discussion_papers"] == 1
    assert {(r["doc_id"], r["node_id"]) for r in db.conn.execute("SELECT * FROM meeting_procedure_map")} == {
        ("S2-10", "session-setup"), ("S2-20", "session-setup")}
    db.close()


def test_truncated_downloads_are_detected(tmp_path, monkeypatch):
    import io
    import zipfile

    import httpx

    from standards_rag import http
    from standards_rag.crawl import _cached, is_zip
    from standards_rag.store_sqlite import SqliteStore

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("C3-223505.docx", "x" * 5000)
    full = buf.getvalue()
    calls = []

    def handler(request):  # first answer cut short (as a dropped connection), then complete
        calls.append(1)
        body = full[:100] if len(calls) == 1 else full
        return httpx.Response(200, headers={"content-length": str(len(full))}, stream=httpx.ByteStream(body))

    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    client = http.PoliteClient("test", min_interval_s=0, retries=2)
    client._client = httpx.Client(transport=httpx.MockTransport(handler))
    status, _, _, size = client.download("http://x/C3-223505.zip", tmp_path / "C3-223505.zip")
    assert (status, size, len(calls)) == (200, len(full), 2) and is_zip(tmp_path / "C3-223505.zip")

    truncated = tmp_path / "old.zip"  # a truncated file from an earlier run is not reused from the cache
    truncated.write_bytes(full[:100])
    store = SqliteStore(tmp_path / "rag.sqlite")
    store.manifest_put("http://x/old.zip", truncated, http.sha256_file(truncated), 100, 200, "zip", "ok")
    assert not is_zip(truncated) and _cached(store, "http://x/old.zip", truncated) is None
    store.close()
