"""Command line interface for the dirtree scanner."""

from __future__ import annotations

import argparse
import sys

from .store import connect, largest, recent, record
from .tree import DEFAULT_IGNORES, normalise_patterns, render, scan


def build_parser():
    parser = argparse.ArgumentParser(prog="dirtree", description="Print a pruned directory tree.")
    parser.add_argument("path", nargs="?", default=".")
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--ignore", action="append", default=[], metavar="PATTERN")
    parser.add_argument("--min-size", type=int, default=0, help="hide files smaller than this many bytes")
    parser.add_argument("--no-default-ignores", action="store_true")
    parser.add_argument("--db", default=".dirtree.sqlite3")
    parser.add_argument("--no-save", action="store_true")
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--largest", type=int, default=0)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.depth < 0:
        parser.error("--depth must be zero or greater")
    patterns = normalise_patterns(args.ignore)
    if not args.no_default_ignores:
        patterns = normalise_patterns(DEFAULT_IGNORES + patterns)
    conn = connect(args.db)
    if args.history:
        for row in recent(conn):
            print(f"{row['id']:>3}  {row['scanned_at']}  {row['file_count']:>5} files  {row['root']}")
        return 0
    if args.largest:
        for row in largest(conn, args.largest):
            print(f"{row['size']:>10}  {row['name']}")
        return 0
    try:
        result = scan(args.path, depth=args.depth, ignore=patterns, min_size=args.min_size)
    except NotADirectoryError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(render(result))
    if not args.no_save:
        record(conn, result, args.depth)
    return 0
