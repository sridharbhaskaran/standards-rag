"""3GPP meeting documents: folder discovery, TDoc lists, TDoc selection and meeting reports.

Layout of the 3GPP FTP server (https://www.3gpp.org/ftp/):

    tsg_ran | tsg_sa | tsg_ct /                     one folder per TSG
        WG<n>_<name>/  or  TSG_<RAN|SA|CT>/          working groups and the plenary
            <prefix>_<meeting>[_<place>...]/          e.g. TSGS2_177_Prague_2026-10, TSGR2_135bis, CT4_137_Prague-2026-10
                Docs/TDoc_List_Meeting_<group>#<n>.xlsx   one row per TDoc: agenda item, WIs, status, ...
                Docs/<TDoc>.zip                            the contributions
                Report/<...>Report<...>_v<n>.zip           the meeting report (decisions per agenda item)

Folder names differ between groups, so nothing is hard-coded: the group folder is found by its prefix
("WG2_", "TSG_SA") and the meeting folder by its meeting token, the part after the first "_".
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from fnmatch import fnmatchcase
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

from .config import MeetingSelection
from .crawl import FetchError
from .http import PoliteClient

log = logging.getLogger("standards_rag.meetings")

TSG_FOLDERS = {"RAN": "tsg_ran", "SA": "tsg_sa", "CT": "tsg_ct"}
TDOC_LIST_RE = re.compile(r"^TDoc_?List.*\.xlsx$", re.I)
TDOC_LIST_MEETING_RE = re.compile(r"Meeting_(.+?)\.xlsx$", re.I)
REPORT_RE = re.compile(r"report", re.I)
REPORT_VERSION_RE = re.compile(r"v(\d+)", re.I)
WI_SPLIT_RE = re.compile(r"[,;\s]+")
# TDoc numbers: S2-2401234, C4-241234, R2-2405932, SP-240123, ...
TDOC_REF_RE = re.compile(r"\b[SCR][1-6P]-\d{6,7}\b")
CR_TYPES = {"cr", "pcr", "draftcr"}  # TDoc types whose cited discussion papers are fetched
DISCUSSION_TYPE = "discussion"
# Inbox folders where documents created during the meeting can sit before they are moved to Docs.
EXTRA_DOC_FOLDERS = ("INBOX", "Inbox", "INBOX/Revisions", "Inbox/Revisions", "Docs/Revisions")

# TDoc list column -> tdocs table column
TDOC_COLUMNS = {
    "TDoc": "tdoc", "Title": "title", "Source": "source", "Type": "type", "For": "for_",
    "Abstract": "abstract", "Agenda item": "agenda_item", "Agenda item description": "agenda_description",
    "TDoc Status": "status", "Release": "release", "Spec": "spec", "Version": "spec_version",
    "Related WIs": "related_wis", "CR": "cr", "CR revision": "cr_revision", "CR category": "cr_category",
    "Is revision of": "revision_of", "Revised to": "revised_to",
}


@dataclass
class Entry:
    name: str  # decoded, e.g. "TDoc_List_Meeting_SA2#177.xlsx"
    url: str

    @property
    def is_dir(self) -> bool:
        return "." not in self.name


def list_dir(client: PoliteClient, url: str) -> list[Entry]:
    """Entries directly inside an FTP-over-HTTP folder listing."""
    url = url.rstrip("/") + "/"
    resp = client.get(url)
    if resp.status_code != 200:
        raise FetchError(f"folder {url} returned HTTP {resp.status_code}")
    base = unquote(urlparse(url).path)
    entries: dict[str, Entry] = {}
    for href in re.findall(r'href="([^"]+)"', resp.text):
        absolute = urljoin(url, href)
        path = unquote(urlparse(absolute).path)
        if not path.startswith(base):
            continue
        rest = path[len(base):].strip("/")
        if rest and "/" not in rest and rest not in entries:
            entries[rest] = Entry(rest, absolute)
    return list(entries.values())


def meeting_token(folder: str) -> str:
    """'TSGS2_177_Prague_2026-10' -> '177'; 'TSGR2_135bis' -> '135bis'; 'TSGCT4_98e_meeting' -> '98e'."""
    parts = folder.split("_")
    return parts[1] if len(parts) > 1 else ""


def find_group_folder(client: PoliteClient, base_url: str, sel: MeetingSelection) -> Entry:
    tsg_url = urljoin(base_url.rstrip("/") + "/", TSG_FOLDERS[sel.tsg] + "/")
    folders = [e for e in list_dir(client, tsg_url) if e.is_dir]
    wanted = f"TSG_{sel.tsg}" if sel.group == "TSG" else f"{sel.group}_"
    match = [e for e in folders if (e.name.upper() == wanted if sel.group == "TSG" else e.name.upper().startswith(wanted))]
    if len(match) != 1:
        names = ", ".join(e.name for e in folders)
        raise FetchError(f"{sel.label}: no unique folder for {wanted!r} in {tsg_url} (folders: {names})")
    return match[0]


def find_meeting_folder(client: PoliteClient, group: Entry, meeting: str) -> Entry:
    """By meeting token ("177", "135bis") or, when a token is shared by two folders, by exact folder name."""
    folders = [e for e in list_dir(client, group.url) if e.is_dir]
    exact = [e for e in folders if e.name.lower() == meeting.lower()]
    if exact:
        return exact[0]
    match = [e for e in folders if meeting_token(e.name).lower() == meeting.lower()]
    if len(match) == 1:
        return match[0]
    if not match:
        tokens = [meeting_token(e.name) for e in folders]
        near = [t for t in tokens if t[:2] == meeting[:2]][-12:] or tokens[-12:]
        raise FetchError(f"{group.name}: no meeting folder for meeting {meeting!r}; "
                         f"meetings with similar numbers: {', '.join(near)}")
    raise FetchError(f"{group.name}: meeting {meeting!r} is ambiguous: {', '.join(e.name for e in match)}; "
                     f"give the folder name instead")


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def read_tdoc_list(path: Path) -> list[dict]:
    """Rows of a TDoc list spreadsheet, with the columns renamed as in TDOC_COLUMNS."""
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["TDoc_List"] if "TDoc_List" in wb.sheetnames else wb[wb.sheetnames[0]]
    rows = ws.iter_rows(values_only=True)
    header = [_cell(h) for h in next(rows, ())]
    if "TDoc" not in header:
        raise ValueError(f"{path.name}: no 'TDoc' column in the first sheet")
    index = {col: header.index(name) for name, col in TDOC_COLUMNS.items() if name in header}
    out, empty = [], 0
    for row in rows:  # the sheet is padded to a million empty rows: stop after a run of them
        tdoc = _cell(row[index["tdoc"]]) if index["tdoc"] < len(row) else ""
        if not tdoc:
            empty += 1
            if empty > 200:
                break
            continue
        empty = 0
        out.append({col: _cell(row[i]) if i < len(row) else "" for col, i in index.items()})
    wb.close()
    return out


def meeting_label(tdoc_list_name: str, sel: MeetingSelection, meeting: str) -> str:
    """'TDoc_List_Meeting_SA2#177.xlsx' -> 'SA2#177'."""
    m = TDOC_LIST_MEETING_RE.search(tdoc_list_name)
    if m:
        return m.group(1)
    group = sel.tsg if sel.group == "TSG" else f"{sel.tsg}{sel.group[2:]}"
    return f"{group}#{meeting}"


def work_items(row: dict) -> list[str]:
    return [w for w in WI_SPLIT_RE.split(row.get("related_wis", "")) if w]


def agenda_matches(item: str, patterns: list[str]) -> bool:
    """'20.6.5' matches '20.6.5' and '20.6' (sub-items included), not '20.60'."""
    item = item.strip().lower()
    return any(item == p.lower() or item.startswith(p.lower().rstrip(".") + ".") for p in patterns)


def wi_matches(codes: list[str], patterns: list[str]) -> bool:
    return any(fnmatchcase(c.lower(), p.lower()) for c in codes for p in patterns)


def select_tdocs(rows: list[dict], sel: MeetingSelection) -> list[dict]:
    """TDocs whose status (and type) is wanted and that match a work item or agenda item.

    With neither work_items nor agenda_items, every TDoc with a wanted status is selected.
    """
    out = []
    for r in rows:
        if r.get("status", "").lower() not in sel.statuses:
            continue
        if sel.types and r.get("type", "").lower() not in sel.types:
            continue
        if sel.work_items or sel.agenda_items:
            if not (wi_matches(work_items(r), sel.work_items) or agenda_matches(r.get("agenda_item", ""), sel.agenda_items)):
                continue
        out.append(r)
    return out


def is_cr(row: dict) -> bool:
    return row.get("type", "").replace(" ", "").lower() in CR_TYPES


def referenced_tdocs(texts, own: str) -> list[str]:
    """TDoc numbers mentioned in a document (cover page, reason for change, ...), except its own."""
    found: dict[str, None] = {}
    for text in texts:
        for m in TDOC_REF_RE.finditer(text):
            if m.group() != own:
                found.setdefault(m.group())
    return list(found)


def pick_report(entries: list[Entry]) -> Entry | None:
    """The report zip with the highest version number ('..._v006_rm.zip' beats '..._v005.zip')."""
    reports = [e for e in entries if not e.is_dir and e.name.lower().endswith(".zip") and REPORT_RE.search(e.name)]
    if not reports:
        return None

    def key(e: Entry):
        versions = [int(v) for v in REPORT_VERSION_RE.findall(e.name)]
        return (max(versions) if versions else -1, e.name)

    return max(reports, key=key)


def tdoc_label(row: dict, meeting_id: str, cited_by: list[str] | None = None) -> str:
    """Chunk prefix for a TDoc: what it is, where it was handled and what was decided."""
    parts = [meeting_id]
    if row.get("agenda_item"):
        parts.append(f"agenda item {row['agenda_item']}")
    wis = work_items(row)
    if wis:
        parts.append(f"WI {', '.join(wis)}")
    if row.get("cr") and row.get("spec"):
        parts.append(f"CR {row['cr']} to TS {row['spec']}")
    elif row.get("spec"):
        parts.append(f"for TS {row['spec']}")
    if row.get("release"):
        parts.append(row["release"])
    parts.append(f"status: {row.get('status') or 'unknown'}")
    if cited_by:
        parts.append(f"cited by {', '.join(cited_by)}")
    kind = row.get("type") or "TDoc"
    title = row.get("title", "").replace("\n", " ")
    return f'TDoc {row["tdoc"]} ({kind}; {"; ".join(parts)}) "{title}"'


def keep_report_section(clause: str, title: str, text: str, sel: MeetingSelection, tdocs: set[str]) -> bool:
    """Report sections are agenda items: keep those that match the selection or discuss a selected TDoc."""
    if not (sel.work_items or sel.agenda_items):
        return True
    if agenda_matches(clause, sel.agenda_items):
        return True
    words = set(re.findall(r"[\w#.-]+", f"{title} {text}"))
    if any(wi_matches([w.strip("().,")], sel.work_items) for w in words):
        return True
    return any(t in text for t in tdocs)


class DocFinder:
    """Finds a TDoc zip in Docs/ or, failing that, in the meeting's inbox folders (listed once, lazily)."""

    def __init__(self, client: PoliteClient, meeting: Entry, docs: list[Entry]):
        self.client = client
        self.meeting = meeting
        self.index = {e.name.lower(): e for e in docs if not e.is_dir}
        self.pending = list(EXTRA_DOC_FOLDERS)

    def find(self, tdoc: str) -> Entry | None:
        name = f"{tdoc}.zip".lower()
        while name not in self.index and self.pending:
            folder = self.pending.pop(0)
            try:
                for e in list_dir(self.client, urljoin(self.meeting.url.rstrip("/") + "/", folder + "/")):
                    self.index.setdefault(e.name.lower(), e)
            except FetchError:
                continue  # the folder does not exist in this meeting
        return self.index.get(name)
