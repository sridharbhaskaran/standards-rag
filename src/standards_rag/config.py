"""Load and validate the input YAML files (spec list and spec structure)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path

import yaml

from .layout import Layout, load_layout
from .versions import SPEC_RE, VERSION_RE, encode_version

CLAUSE_PREFIX_RE = re.compile(r"^(?:[A-Z]{1,2}|\d+[a-z]?)(?:\.\d+[a-zA-Z]?)*$")


@dataclass
class ProcedureMapping:
    """A procedure layer covered by a spec, optionally limited to some clauses (and their sub-clauses)."""

    layer: str  # layout node id
    clauses: list[str] = field(default_factory=list)  # empty = the whole spec


@dataclass
class SpecRequest:
    series: str
    spec: str
    version: str
    stage: int | None = None  # optional override of the series default
    wg: str | None = None
    procedures: list[ProcedureMapping] = field(default_factory=list)
    covers: list[str] = field(default_factory=list)  # free-text: the procedures/topics the spec defines


@dataclass
class RfcSettings:
    enabled: bool = True
    base_url: str = "https://www.rfc-editor.org/info/rfc"
    exclude: list[int] = field(default_factory=list)
    max_rfcs: int | None = None


@dataclass
class CrawlerSettings:
    user_agent: str = "standards-rag/0.1 (internal research crawler)"
    min_interval_s: float = 1.0
    timeout_s: float = 120.0
    retries: int = 3


TSGS = ("RAN", "SA", "CT")
GROUP_RE = re.compile(r"^(?:WG\d+|TSG)$")
DEFAULT_TDOC_STATUSES = ["approved", "agreed", "endorsed"]


@dataclass
class MeetingSelection:
    """Which meetings of one working group (or plenary) to crawl, and which TDocs of them to index."""

    tsg: str  # RAN | SA | CT
    group: str  # WG1..WG6, or TSG for the plenary
    meetings: list[str]  # meeting ids as in the folder name: "177", "135bis", "98e"
    work_items: list[str] = field(default_factory=list)  # "Related WIs" codes; * wildcards allowed
    agenda_items: list[str] = field(default_factory=list)  # agenda item numbers; sub-items included
    statuses: list[str] = field(default_factory=lambda: list(DEFAULT_TDOC_STATUSES))
    types: list[str] = field(default_factory=list)  # TDoc types (CR, pCR, LS in, ...); empty = all
    report: bool = True  # also index the meeting report (sections for the selected items)
    layers: list[str] = field(default_factory=list)  # procedure layout node ids these documents inform
    max_tdocs: int = 300

    @property
    def label(self) -> str:
        return f"{self.tsg} {self.group}"


@dataclass
class MeetingSettings:
    base_url: str = "https://www.3gpp.org/ftp/"
    discussion_papers: bool = True  # also fetch discussion papers cited by the selected CRs
    selections: list[MeetingSelection] = field(default_factory=list)


@dataclass
class SpecList:
    base_url: str
    specs: list[SpecRequest]
    rfc: RfcSettings
    crawler: CrawlerSettings
    layout: Layout | None = None
    layout_path: Path | None = None
    meetings: MeetingSettings = field(default_factory=MeetingSettings)


def _parse_procedures(path: Path, spec: str, raw, layout: Layout | None) -> list[ProcedureMapping]:
    """Accept a list of layer names, or of {layer: name, clauses: [...]} entries."""
    if not raw:
        return []
    if layout is None:
        raise ValueError(f"{path}: spec {spec} lists procedures but 'procedure_layout' is not set")
    mappings: list[ProcedureMapping] = []
    for entry in raw:
        if isinstance(entry, str):
            entry = {"layer": entry}
        if not isinstance(entry, dict) or "layer" not in entry:
            raise ValueError(f"{path}: spec {spec}: each procedures entry needs a 'layer'")
        try:
            node = layout.resolve(str(entry["layer"]))
        except KeyError as exc:
            raise ValueError(f"{path}: spec {spec}: {exc.args[0]}") from None
        clauses = [str(c).strip() for c in entry.get("clauses") or []]
        for clause in clauses:
            if not CLAUSE_PREFIX_RE.match(clause):
                raise ValueError(f"{path}: spec {spec}: bad clause {clause!r} (expected e.g. 4.3.2 or A.1)")
        mappings.append(ProcedureMapping(node.id, clauses))
    return mappings


def _parse_rules(path: Path, raw, layout: Layout | None) -> list[tuple[list[str], list[str], list[ProcedureMapping]]]:
    """procedure_rules: [{specs: ["38.4*"], exclude: ["38.47*"], layers: [...]}] -> (patterns, excludes, mappings)."""
    rules = []
    for i, rule in enumerate(raw or [], 1):
        if not isinstance(rule, dict) or not rule.get("specs") or not rule.get("layers"):
            raise ValueError(f"{path}: procedure_rules entry {i} needs 'specs' (patterns) and 'layers'")
        patterns = [str(p).strip() for p in rule["specs"]]
        excludes = _str_list(path, f"procedure_rules entry {i}", "exclude", rule.get("exclude"))
        rules.append((patterns, excludes,
                      _parse_procedures(path, f"pattern {', '.join(patterns)}", rule["layers"], layout)))
    return rules


def _str_list(path: Path, where: str, key: str, value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, (str, int, float)):
        value = [value]
    if not isinstance(value, list):
        raise ValueError(f"{path}: {where}: '{key}' must be a list")
    return [str(v).strip() for v in value if str(v).strip()]


def _parse_meetings(path: Path, raw, layout: Layout | None) -> MeetingSettings:
    if not raw:
        return MeetingSettings()
    base_url = str(raw.get("base_url") or MeetingSettings.base_url)
    wi_sets: dict[str, list[str]] = {}
    for name, codes in (raw.get("work_item_sets") or {}).items():
        wi_sets[str(name)] = _str_list(path, f"meetings.work_item_sets.{name}", "codes", codes)
    default_statuses = [s.lower() for s in _str_list(path, "meetings", "statuses", raw.get("statuses"))] \
        or list(DEFAULT_TDOC_STATUSES)
    default_max = int(raw.get("max_tdocs", 300))
    selections = []
    for i, sel in enumerate(raw.get("selections") or [], 1):
        where = f"meetings.selections[{i}]"
        if not isinstance(sel, dict):
            raise ValueError(f"{path}: {where} must be a mapping")
        tsg = str(sel.get("tsg", "")).strip().upper()
        if tsg not in TSGS:
            raise ValueError(f"{path}: {where}: 'tsg' must be one of {', '.join(TSGS)}, got {sel.get('tsg')!r}")
        group = str(sel.get("group", "")).strip().upper()
        if not GROUP_RE.match(group):
            raise ValueError(f"{path}: {where}: 'group' must be WG1, WG2, ... or TSG (plenary), got {sel.get('group')!r}")
        meetings = _str_list(path, where, "meetings", sel.get("meetings"))
        if not meetings:
            raise ValueError(f"{path}: {where}: list at least one meeting number in 'meetings'")
        layers = []
        for name in _str_list(path, where, "layers", sel.get("layers")):
            if layout is None:
                raise ValueError(f"{path}: {where}: 'layers' needs 'procedure_layout' to be set")
            try:
                layers.append(layout.resolve(name).id)
            except KeyError as exc:
                raise ValueError(f"{path}: {where}: {exc.args[0]}") from None
        statuses = [s.lower() for s in _str_list(path, where, "statuses", sel.get("statuses"))]
        work_item_codes = _str_list(path, where, "work_items", sel.get("work_items"))
        for set_name in _str_list(path, where, "work_item_sets", sel.get("work_item_sets")):
            if set_name not in wi_sets:
                raise ValueError(f"{path}: {where}: unknown work_item_sets entry {set_name!r}; "
                                 f"defined sets: {', '.join(wi_sets) or 'none'}")
            work_item_codes += [c for c in wi_sets[set_name] if c not in work_item_codes]
        selections.append(MeetingSelection(
            tsg=tsg, group=group, meetings=meetings,
            work_items=work_item_codes,
            agenda_items=_str_list(path, where, "agenda_items", sel.get("agenda_items")),
            statuses=statuses or list(default_statuses),
            types=[t.lower() for t in _str_list(path, where, "types", sel.get("types"))],
            report=bool(sel.get("report", True)),
            layers=layers,
            max_tdocs=int(sel.get("max_tdocs", default_max)),
        ))
    return MeetingSettings(base_url=base_url, selections=selections,
                           discussion_papers=bool(raw.get("discussion_papers", True)))


def _merge(own: list[ProcedureMapping], extra: list[ProcedureMapping]) -> list[ProcedureMapping]:
    out = list(own)
    for m in extra:
        if all((m.layer, m.clauses) != (o.layer, o.clauses) for o in out):
            out.append(m)
    return out


def load_spec_list(path: Path) -> SpecList:
    raw = yaml.safe_load(Path(path).read_text()) or {}
    base_url = raw.get("base_url")
    if not base_url:
        raise ValueError(f"{path}: 'base_url' is required")

    layout, layout_path = None, None
    if raw.get("procedure_layout"):
        layout_path = (Path(path).parent / raw["procedure_layout"]).resolve()
        if not layout_path.exists():
            raise ValueError(f"{path}: procedure_layout file {layout_path} not found")
        layout = load_layout(layout_path)
    rules = _parse_rules(path, raw.get("procedure_rules"), layout)

    specs: list[SpecRequest] = []
    for group in raw.get("series") or []:
        series = str(group.get("number", "")).strip()
        if not series:
            raise ValueError(f"{path}: every series entry needs a 'number'")
        for item in group.get("specs") or []:
            spec = str(item.get("spec", "")).strip()
            version = str(item.get("version", "")).strip()
            if not SPEC_RE.match(spec):
                raise ValueError(f"{path}: bad spec number {spec!r} (expected e.g. 23.502)")
            if not spec.startswith(series + "."):
                raise ValueError(f"{path}: spec {spec} is listed under series {series}")
            if not VERSION_RE.match(version):
                raise ValueError(f"{path}: spec {spec} needs a version like 18.12.0, got {version!r}")
            try:
                encode_version(version)
            except ValueError as exc:
                raise ValueError(f"{path}: spec {spec}: {exc}") from None
            procedures = _parse_procedures(path, spec, item.get("procedures"), layout)
            for patterns, excludes, mappings in rules:  # series-wide rules, e.g. every 38.4xx spec
                if any(fnmatchcase(spec, p) for p in patterns) and not any(fnmatchcase(spec, x) for x in excludes):
                    procedures = _merge(procedures, mappings)
            covers = _str_list(path, f"spec {spec}", "covers", item.get("covers"))
            specs.append(SpecRequest(series, spec, version, item.get("stage"), item.get("wg"), procedures, covers))
    if not specs:
        raise ValueError(f"{path}: no specs listed")

    rfc_raw = raw.get("rfc") or {}
    rfc = RfcSettings(
        enabled=bool(rfc_raw.get("enabled", True)),
        base_url=rfc_raw.get("base_url", RfcSettings.base_url),
        exclude=[int(n) for n in rfc_raw.get("exclude") or []],
        max_rfcs=rfc_raw.get("max_rfcs"),
    )
    crawler = CrawlerSettings(**(raw.get("crawler") or {}))
    return SpecList(base_url=base_url, specs=specs, rfc=rfc, crawler=crawler,
                    layout=layout, layout_path=layout_path,
                    meetings=_parse_meetings(path, raw.get("meetings"), layout))


def load_structure(path: Path) -> dict:
    raw = yaml.safe_load(Path(path).read_text()) or {}
    for key in ("tsg_structure", "series_map", "interface_map"):
        if key not in raw:
            raise ValueError(f"{path}: '{key}' is required")
    raw["series_map"] = {str(k): v or {} for k, v in raw["series_map"].items()}
    raw["spec_overrides"] = {str(k): v or {} for k, v in (raw.get("spec_overrides") or {}).items()}
    return raw
