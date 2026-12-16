"""CLI for doc-pdf-outline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import inspect_file


def build_parser():
    p = argparse.ArgumentParser(
        prog="doc-pdf-outline", description="Inspect PDF metadata, pages, and outlines."
    )
    p.add_argument("pdf", type=Path)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        report = inspect_file(args.pdf)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            metadata = report["metadata"]
            print(f"title={metadata.get('title', '')} pages={report['page_count']}")
            for entry in report["outline"]:
                print(f"  p{entry['page']}: {entry['title']}")
        return 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
