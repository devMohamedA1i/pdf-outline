# doc-pdf-outline

Pure-Python PDF metadata, page-count, and bookmark/outline tree inspector (scan-based, no xref dependency). A Python package for document parsing, diffing, and publishing that runs locally, with a test suite designed to pass completely offline.

## Problem

PDF inspection without heavyweight libraries: scan objects directly for Catalog/Pages/Info/outline dictionaries in simple uncompressed files.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Inspect a PDF:

```bash
doc-pdf-outline demo.pdf --json
```

3. Python API:

```bash
python3 -c "from doc_pdf_outline import inspect_file; print(inspect_file('demo.pdf')['page_count'])"
```

## Architecture

Objects parse by `n 0 obj … endobj` scanning. Page order walks the Pages Kids tree; metadata reads the Info dict (literal and hex strings, UTF-16BE supported); outline entries map /Dest page refs to indices. Compressed object streams are out of scope by design.

## Usage

```python
from doc_pdf_outline import inspect_file

report = inspect_file("demo.pdf")
print(report["metadata"], report["page_count"])
```

CLI flags: positional `pdf` and `--json`.

## License

Apache-2.0. See [LICENSE](LICENSE).
