"""Pruned directory scanning used by the dirtree CLI."""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_IGNORES = (".git", "node_modules", "__pycache__", ".venv")


@dataclass
class Entry:
    name: str
    size: int
    is_dir: bool
    depth: int
    children: list = field(default_factory=list)
    pruned: bool = False

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


@dataclass
class ScanResult:
    root: str
    entries: list
    file_count: int
    total_bytes: int
    skipped: list


def normalise_patterns(patterns):
    cleaned = []
    for pattern in patterns:
        for part in str(pattern).split(","):
            part = part.strip()
            if part:
                cleaned.append(part)
    return tuple(cleaned)


def is_ignored(name, patterns):
    return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)


def scan(root, depth=3, ignore=(), min_size=0, max_children=200):
    base = Path(root).resolve()
    if not base.is_dir():
        raise NotADirectoryError(f"not a directory: {base}")
    patterns = tuple(ignore)
    skipped = []
    counter = {"files": 0, "bytes": 0}

    def visit(path, level):
        try:
            items = sorted(path.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except PermissionError:
            skipped.append(str(path))
            return []
        entries = []
        for item in items:
            if is_ignored(item.name, patterns):
                skipped.append(str(item))
                continue
            is_dir = item.is_dir()
            if is_dir:
                size = 0
            else:
                try:
                    size = item.stat().st_size
                except OSError:
                    size = 0
                counter["files"] += 1
                counter["bytes"] += size
                if size < min_size:
                    continue
            entry = Entry(name=item.name, size=size, is_dir=is_dir, depth=level)
            if is_dir:
                if level + 1 > depth or len(entries) >= max_children:
                    entry.pruned = True
                else:
                    entry.children = visit(item, level + 1)
            entries.append(entry)
        return entries

    entries = visit(base, 1)
    return ScanResult(
        root=str(base),
        entries=entries,
        file_count=counter["files"],
        total_bytes=counter["bytes"],
        skipped=skipped,
    )


def human_size(size):
    units = ("B", "K", "M", "G", "T")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            if unit == "B":
                return f"{int(value)}B"
            return f"{value:.1f}{unit}"
        value /= 1024


def render(result, show_size=True):
    lines = [result.root]

    def walk(entries, prefix):
        for index, entry in enumerate(entries):
            last = index == len(entries) - 1
            connector = "`-- " if last else "|-- "
            suffix = ""
            if show_size and not entry.is_dir:
                suffix = f"  {human_size(entry.size)}"
            if entry.pruned:
                suffix += "  [pruned]"
            lines.append(f"{prefix}{connector}{entry.name}{suffix}")
            if entry.children:
                walk(entry.children, prefix + ("    " if last else "|   "))

    walk(result.entries, "")
    return "\n".join(lines)
