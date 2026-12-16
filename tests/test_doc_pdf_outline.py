import json

from doc_pdf_outline import inspect_pdf
from doc_pdf_outline.cli import main

PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\n"
    b"4 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\n"
    b"5 0 obj\n<< /Title (Demo Document) /Author (Ada) /Producer (Test) >>\nendobj\n"
    b"6 0 obj\n<< /Title (Chapter One) /Dest [3 0 R /XYZ 0 792 0] >>\nendobj\n"
    b"trailer\n<< /Root 1 0 R /Info 5 0 R >>\n%%EOF\n"
)


def test_inspect_pdf():
    report = inspect_pdf(PDF)
    assert report["page_count"] == 2
    assert report["metadata"]["title"] == "Demo Document"
    assert report["outline"][0]["title"] == "Chapter One"
    assert report["outline"][0]["page"] == 0
    assert report["version"] == "1.4"


def test_cli(tmp_path, capsys):
    pdf = tmp_path / "demo.pdf"
    pdf.write_bytes(PDF)
    assert main([str(pdf), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["page_count"] == 2
