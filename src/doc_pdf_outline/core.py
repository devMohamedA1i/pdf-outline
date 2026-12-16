"""Minimal pure-Python PDF metadata, page-count, and outline inspector.

Parses uncompressed object dictionaries by scanning (no xref dependency):
Catalog/Pages trees for page counts, Info dict for metadata, and the
Outlines chain for bookmarks with page destinations.
"""

from __future__ import annotations

import contextlib
import re
from pathlib import Path

OBJECT_RE = re.compile(rb"(\d+)\s+(\d+)\s+obj(.*?)endobj", re.S)
STRING_RE = re.compile(rb"\((?:\\.|[^()\\])*\)|<([0-9A-Fa-f\s]+)>")


def _decode_pdf_string(raw):
    raw = bytes(raw).strip()
    if raw.startswith(b"(") and raw.endswith(b")"):
        inner = raw[1:-1]
        inner = re.sub(rb"\\(.)", rb"\1", inner)
        try:
            return inner.decode("utf-8")
        except UnicodeDecodeError:
            return inner.decode("latin-1")
    if raw.startswith(b"<") and raw.endswith(b">"):
        hex_text = re.sub(rb"\s+", b"", raw[1:-1])
        if len(hex_text) % 2:
            hex_text += b"0"
        try:
            data = bytes.fromhex(hex_text.decode("ascii"))
        except ValueError:
            return ""
        if data.startswith(b"\xfe\xff"):
            return data[2:].decode("utf-16-be", errors="replace")
        return data.decode("latin-1")
    return raw.decode("latin-1", errors="replace")


def _objects(data):
    objects = {}
    for match in OBJECT_RE.finditer(bytes(data)):
        number = int(match.group(1))
        body = match.group(3)
        objects[number] = body
    return objects


def _dict_value(body, key):
    match = re.search(rb"/" + re.escape(key.encode()) + rb"\s+(\S+)", body)
    return match.group(1) if match else None


def _ref_number(token):
    try:
        return int(token)
    except (TypeError, ValueError):
        return None


def _page_order(objects):
    pages_ref = None
    for body in objects.values():
        if re.search(rb"/Type\s*/Catalog\b", body):
            ref = re.search(rb"/Pages\s+(\d+)\s+\d+\s+R", body)
            if ref:
                pages_ref = int(ref.group(1))
            break
    ordered = []
    visited = set()

    def walk(ref_number):
        if ref_number in visited or ref_number not in objects:
            return
        visited.add(ref_number)
        body = objects[ref_number]
        kids = _dict_value(body, "Kids")
        if kids:
            # Kids is an array like [3 0 R 4 0 R]
            array_match = re.search(rb"/Kids\s*\[(.*?)\]", body, re.S)
            if array_match:
                for kid in re.findall(rb"(\d+)\s+\d+\s+R", array_match.group(1)):
                    walk(int(kid))
                return
        if re.search(rb"/Type\s*/Page\b", body) or b"/Contents" in body:
            ordered.append(ref_number)

    if pages_ref is not None:
        walk(pages_ref)
    if not ordered:
        ordered = sorted(
            int(ref) for ref, body in objects.items() if re.search(rb"/Type\s*/Page(?!s)\b", body)
        )
    return ordered


def inspect_pdf(data):
    raw = bytes(data)
    objects = _objects(raw)
    metadata = {}
    for body in objects.values():
        if b"/Title" in body and (
            b"/Producer" in body or b"/Creator" in body or b"/CreationDate" in body
        ):
            for key in (
                "Title",
                "Author",
                "Creator",
                "Producer",
                "CreationDate",
                "ModDate",
                "Subject",
                "Keywords",
            ):
                m = re.search(rb"/" + key.encode() + rb"\s+(\((?:\\.|[^()\\])*\))", body)
                if m:
                    metadata[key.lower()] = _decode_pdf_string(m.group(1))
                    continue
                m = re.search(rb"/" + key.encode() + rb"\s+(<[^>]*>)", body)
                if m:
                    metadata[key.lower()] = _decode_pdf_string(m.group(1))
                    continue
                token = _dict_value(body, key)
                if token is not None:
                    metadata[key.lower()] = _decode_pdf_string(token)
            break
    pages = _page_order(objects)
    page_count = len(pages)
    for body in objects.values():
        if re.search(rb"/Type\s*/Pages\b", body):
            count = _dict_value(body, "Count")
            if count:
                with contextlib.suppress(ValueError):
                    page_count = int(count)
            break
    outline = []
    page_index = {ref: i for i, ref in enumerate(pages)}
    for number in sorted(objects):
        body = objects[number]
        match = re.search(rb"/Title\s+(\((?:\\.|[^()\\])*\))", body)
        if not match:
            continue
        dest_match = re.search(rb"/Dest\s*\[?\s*(\d+)\s+\d+\s+R", body)
        if not dest_match and not re.search(rb"/A\s*<<", body):
            continue
        page_number = None
        if dest_match:
            ref = int(dest_match.group(1))
            page_number = page_index.get(ref)
        outline.append(
            {"title": _decode_pdf_string(match.group(1)), "page": page_number, "object": number}
        )
    return {
        "metadata": metadata,
        "page_count": page_count,
        "pages": [{"object": ref, "index": i} for i, ref in enumerate(pages)],
        "outline": outline,
        "objects": len(objects),
        "version": _header_version(raw),
    }


def _header_version(raw):
    match = re.match(rb"%PDF-(\d+\.\d+)", bytes(raw))
    return match.group(1).decode("ascii") if match else None


def inspect_file(path):
    return inspect_pdf(Path(path).read_bytes())
