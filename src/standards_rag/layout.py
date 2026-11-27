"""The 3GPP procedure layout: a tree of procedure layers read from a Markdown outline.

Format (see input/3gpp-procedure-layout.md): one node per line, nesting by indentation, an optional
leading "- ". Lines starting with "#" (headings) or ">" (notes) and blank lines are ignored.
A trailing "[selective]" marks a layer that is not part of every procedure; it applies to the layers
under it too. Explanations state whether such layers apply to the procedure being explained.

    system procedure
      - non access stratum procedure
        - mobility management procedure
          - registration

Each node gets an id: its name in lower case with non-alphanumerics replaced by "-", e.g.
"GTPU tunnel setup" -> "gtpu-tunnel-setup". Specs refer to nodes by name or id (case-insensitive).

The same name may appear under different parents ("event exposure" under both mobility management and
control path). Such layers get their parent's name in the id ("control-path-event-exposure") and are
referred to by a path: "control path > event exposure" ("-->" also works as the separator).
Indentation must use spaces: a tab's width is ambiguous and would silently change the nesting.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

SELECTIVE_RE = re.compile(r"\s*\[selective\]\s*$", re.I)
PATH_SEP_RE = re.compile(r"\s*(?:-->|->|>)\s*")


@dataclass
class LayoutNode:
    id: str
    name: str
    parent: str | None
    depth: int  # root = 0
    order: int  # position in the file, used to keep the layout order
    children: list[str] = field(default_factory=list)
    hints: str = ""  # extra retrieval terms (from spec_structure.yaml layer_hints)
    selective: bool = False  # marked [selective] in the layout file (see Layout.is_selective)

    @property
    def is_leaf(self) -> bool:
        return not self.children


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


class Layout:
    def __init__(self, nodes: list[LayoutNode]):
        self.nodes = {n.id: n for n in nodes}
        self._order = [n.id for n in sorted(nodes, key=lambda n: n.order)]

    def __iter__(self):
        return (self.nodes[i] for i in self._order)

    def __len__(self) -> int:
        return len(self._order)

    def resolve(self, ref: str) -> LayoutNode:
        """Find a layer by id, by name, or by a path ending such as "control path > event exposure"."""
        parts = [slug(p) for p in PATH_SEP_RE.split(ref) if slug(p)]
        if len(parts) == 1 and parts[0] in self.nodes:
            return self.nodes[parts[0]]
        matches = [n for n in self if self._path_slugs(n.id)[-len(parts):] == parts] if parts else []
        if len(matches) == 1:
            return matches[0]
        if matches:
            options = "; ".join(f'"{self.path(n.id)}"' for n in matches)
            raise KeyError(f"procedure layer {ref!r} is ambiguous; write it with its parent, "
                           f"e.g. \"<parent> > {matches[0].name}\". Matches: {options}")
        valid = ", ".join(f'"{self.ref(n.id)}"' for n in self)
        raise KeyError(f"unknown procedure layer {ref!r}; valid layers: {valid}")

    def _path_slugs(self, node_id: str) -> list[str]:
        return [slug(self.nodes[i].name) for i in reversed([node_id, *self.ancestors(node_id)])]

    def ref(self, node_id: str) -> str:
        """The shortest unambiguous way to name a layer: its name, or "parent > name" for repeated names."""
        node = self.nodes[node_id]
        if sum(1 for n in self if slug(n.name) == slug(node.name)) == 1 or node.parent is None:
            return node.name
        return f"{self.nodes[node.parent].name} > {node.name}"

    def ancestors(self, node_id: str) -> list[str]:
        """Ids from the node's parent up to the root."""
        out, cur = [], self.nodes[node_id].parent
        while cur:
            out.append(cur)
            cur = self.nodes[cur].parent
        return out

    def path(self, node_id: str) -> str:
        """"Non access stratum procedure > ... > Registration" (root left out)."""
        ids = [node_id] + self.ancestors(node_id)
        names = [self.nodes[i].name for i in reversed(ids) if self.nodes[i].parent is not None]
        return " > ".join(names) or self.nodes[node_id].name

    def is_selective(self, node_id: str) -> bool:
        """True if the layer or any layer above it is marked [selective]."""
        return any(self.nodes[i].selective for i in [node_id, *self.ancestors(node_id)])

    def leaves(self) -> list[LayoutNode]:
        return [n for n in self if n.is_leaf]

    def subtree(self, node_id: str) -> set[str]:
        out, stack = set(), [node_id]
        while stack:
            cur = stack.pop()
            out.add(cur)
            stack.extend(self.nodes[cur].children)
        return out

    def numbering(self) -> dict[str, str]:
        """Section numbers in layout order: "1", "1.2", "2.2.1.1"; the root is unnumbered."""
        numbers: dict[str, str] = {}
        for node in self:
            if node.parent is None:
                for i, child in enumerate(node.children, 1):
                    numbers[child] = str(i)
            elif node.id in numbers:
                for i, child in enumerate(node.children, 1):
                    numbers[child] = f"{numbers[node.id]}.{i}"
        return numbers


def parse_layout(text: str) -> Layout:
    # First pass: names, nesting and markers; ids are assigned once repeated names are known.
    entries: list[dict] = []
    stack: list[tuple[int, int]] = []  # (indent, entry index)
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith(("#", ">")):
            continue
        leading = line[: len(line) - len(line.lstrip())]
        if "\t" in leading:
            raise ValueError(f"procedure layout line {lineno}: indent with spaces, not tabs: {line.strip()!r}")
        indent = len(leading)
        name = re.sub(r"^[-*+]\s+", "", line.strip()).strip()
        selective = bool(SELECTIVE_RE.search(name))
        name = SELECTIVE_RE.sub("", name)
        if not slug(name):
            continue
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1] if stack else None
        if parent is not None and any(entries[c]["slug"] == slug(name) for c in entries[parent]["children"]):
            raise ValueError(f"procedure layout line {lineno}: duplicate layer name {name!r} under "
                             f"{entries[parent]['name']!r}")
        entries.append({"name": name, "slug": slug(name), "parent": parent, "depth": len(stack),
                        "selective": selective, "children": []})
        if parent is not None:
            entries[parent]["children"].append(len(entries) - 1)
        stack.append((indent, len(entries) - 1))
    if not entries:
        raise ValueError("procedure layout is empty")

    counts: dict[str, int] = {}
    for e in entries:
        counts[e["slug"]] = counts.get(e["slug"], 0) + 1
    ids = []
    for e in entries:
        repeated = counts[e["slug"]] > 1 and e["parent"] is not None
        ids.append(f"{entries[e['parent']]['slug']}-{e['slug']}" if repeated else e["slug"])
    if len(set(ids)) != len(ids):
        dup = next(i for i in ids if ids.count(i) > 1)
        raise ValueError(f"procedure layout: layer id {dup!r} is not unique; rename one of the layers")
    nodes = [LayoutNode(ids[i], e["name"], ids[e["parent"]] if e["parent"] is not None else None, e["depth"], i,
                        children=[ids[c] for c in e["children"]], selective=e["selective"])
             for i, e in enumerate(entries)]
    return Layout(nodes)


def load_layout(path: Path) -> Layout:
    return parse_layout(Path(path).read_text())
