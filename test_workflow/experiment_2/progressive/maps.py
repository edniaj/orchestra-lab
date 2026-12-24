"""Build local Markdown indexes from catalog text, without importing the projects."""

import ast
import configparser
import re
from collections import defaultdict
from typing import NamedTuple
from xml.etree import ElementTree


_PATH = re.compile(r"(?:[a-zA-Z0-9_-]+/)+\.?[a-zA-Z0-9_-][a-zA-Z0-9_.-]*")
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*")
# Leave room for the path and navigation. A character bound keeps page breaks
# reproducible without a model-specific tokenizer.
_BODY = 720


def _names(values):
    """Show a bounded sample in declaration order, keeping identifiers whole."""
    names = list(dict.fromkeys(v for v in values if v and _NAME.fullmatch(v)))
    sample = []
    for name in names[:3]:
        if len(", ".join(sample + [name])) > 58:
            break
        sample.append(name)
    if not sample:
        return ""
    rest = len(names) - len(sample)
    return "`" + ", ".join(sample) + "`" + (f" +{rest}" if rest else "")


def _class_name(node):
    # Tryton declares its registry names as string literals on the class.
    for item in node.body:
        if (isinstance(item, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "__name__" for t in item.targets)
                and isinstance(item.value, ast.Constant)
                and isinstance(item.value.value, str)
                and _NAME.fullmatch(item.value.value)):
            return item.value.value
    return node.name


def _python(text):
    try:
        body = ast.parse(text).body
    except (SyntaxError, ValueError, RecursionError):
        return "Python"
    public = []
    bindings = []
    for node in body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if not node.name.startswith("_"):
                public.append(_class_name(node) if isinstance(node, ast.ClassDef) else node.name)
        elif isinstance(node, ast.Assign):
            bindings.extend(t.id for t in node.targets
                            if isinstance(t, ast.Name) and not t.id.startswith("_"))
        elif isinstance(node, ast.ImportFrom):
            bindings.extend(a.asname or a.name for a in node.names
                            if not (a.asname or a.name).startswith("_"))
    return _names(public) or _names(bindings) or ("Python" if body else "empty")


def _xml(text):
    if "<!DOCTYPE" in text:
        return "XML"
    try:
        root = ElementTree.fromstring(text)
    except (ElementTree.ParseError, ValueError):
        return "XML"
    if root.tag == "tryton":
        return "records " + _names(r.get("model") for r in root.iter("record"))
    if root.tag in {"form", "tree", "graph", "calendar", "board", "data"}:
        return root.tag + " " + _names(f.get("name") for f in root.iter("field"))
    return "XML"


def _description(name, text):
    if name.endswith(".py"):
        return _python(text)
    if name.endswith(".xml"):
        return _xml(text).strip()
    if name == "tryton.cfg":
        config = configparser.ConfigParser(interpolation=None)
        try:
            config.read_string(text)
        except configparser.Error:
            return "manifest"
        deps = _names(config.get("tryton", "depends", fallback="").split())
        return "depends on " + deps if deps else "manifest"
    if name.endswith(".rst"):
        title = re.match(r"(?:=+\s+)?([A-Za-z0-9][ A-Za-z0-9()._/-]{1,70})\r?\n[=-]{3,}", text)
        return title[1] if title else "reStructuredText"
    return ""


class _Row(NamedTuple):
    first: str
    last: str
    line: str


def _size(rows):
    return sum(len(row.line) for row in rows)


def _chunks(rows):
    group = []
    size = 0
    for row in rows:
        if group and size + len(row.line) > _BODY:
            yield group
            group = []
            size = 0
        group.append(row)
        size += len(row.line)
    if group:
        yield group


def _directory(folder, children, files):
    pages = {}

    def write(name, rows, nav):
        path = f"{folder}/{name}"
        if len(path) >= 170:
            raise ValueError(f"Guide path too long: {path}")
        pages[path] = f"# `{folder}/`\n{nav}\n" + "".join(r.line for r in rows)

    # Compact one list at a time so small sets of subfolders stay visible
    # alongside a large set of files. Ranges can themselves span several pages.
    while _size(children) + _size(files) > _BODY:
        rows = max((children, files), key=_size)
        ranges = []
        for group in _chunks(rows):
            if len(group) == 1:
                ranges.extend(group)
                continue
            name = f"DIRECTORY-{len(pages) + 1}.md"
            write(name, group, "[Index](DIRECTORY.md)\n")
            first, last = group[0].first, group[-1].last
            ranges.append(_Row(first, last, f"- [`{first}` … `{last}`]({name})\n"))
        if len(ranges) == len(rows):
            raise ValueError(f"Entries too long to paginate in {folder}")
        rows[:] = ranges
    nav = "[Up](../DIRECTORY.md)\n" if "/" in folder else ""
    write("DIRECTORY.md", children + files, nav)
    return pages


def generate(sources: dict[str, str]) -> dict[str, str]:
    """Return catalog-relative guides only. The caller links the root packages."""
    children = defaultdict(set)
    files = defaultdict(list)
    for path in sorted(sources):
        if "/" not in path:
            continue
        if not _PATH.fullmatch(path):
            raise ValueError(f"Invalid catalog path: {path}")
        folder, name = path.rsplit("/", 1)
        description = _description(name, sources[path])
        line = f"- [`{name}`]({name})" + (f" — {description}" if description else "")
        files[folder].append(_Row(name, name, line + "\n"))
        while "/" in folder:
            folder, child = folder.rsplit("/", 1)
            children[folder].add(child)

    guides = {}
    for folder in sorted(children.keys() | files.keys()):
        links = [_Row(f"{d}/", f"{d}/", f"- [`{d}/`]({d}/DIRECTORY.md)\n")
                 for d in sorted(children[folder])]
        guides.update(_directory(folder, links, files[folder]))
    if guides.keys() & sources.keys():
        raise ValueError("Guide would shadow a catalog entry")
    return guides
