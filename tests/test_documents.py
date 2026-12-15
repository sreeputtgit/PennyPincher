"""Offline checks against the bundled course data."""

import json
from collections import Counter

import pytest

from pennypincher.documents import load_documents


@pytest.fixture(scope="module")
def documents():
    return load_documents()


def test_source_counts_and_known_values(documents):
    assert Counter(d["source_type"] for d in documents) == {
        "contract": 46, "policy": 6, "actual": 1044, "po": 40,
    }
    json.dumps(documents, allow_nan=False)
    for doc in documents:
        assert all(value is not None and str(value).strip() for value in doc.values())
        if "po_number" in doc:
            assert isinstance(doc["po_number"], str)
            assert doc["po_number"].isdigit()


def test_markdown_headers_and_overviews(documents):
    sections = [d for d in documents if "section" in d]
    assert len({d["source_file"] for d in sections if d["section"] == "Overview"}) == 9
    for doc in sections:
        header, body = doc["chunk_text"].split("\n", 1)
        assert header.startswith(doc["document_name"])
        assert header.endswith(doc["section_title"])
        assert body.strip()
        assert "Mock document" not in doc["chunk_text"]
        if doc["source_type"] == "policy":
            assert "vendor" not in doc and "cost_center" not in doc
        else:
            assert doc["vendor"] in header


def test_tidemark_terms_and_annex(documents):
    sections = {d["section"]: d for d in documents if d["source_file"].startswith("SOW_Tidemark")}
    terms = sections["3"]
    assert terms["chunk_text"].startswith(
        "Statement of Work: Integration Services Build | Tidemark Engineering | 3. Fees and monthly cap\n"
    )
    assert terms["po_number"] == "4500010023"
    assert terms["cost_center"] == "CC43010"
    assert "Annex A: Rates (summary)" in sections
    assert "SOW-ORV-2026-023" in sections["Overview"]["chunk_text"]


def test_missing_po_and_explicit_po_in_line(documents):
    lines = {d["reference"]: d for d in documents if "reference" in d}
    assert "po_number" not in lines["ER881922"]
    assert lines["007-2026021"]["po_number"] == "4500010023"
    assert "prof services Feb PO4500010023" in lines["007-2026021"]["chunk_text"]


def test_duplicate_invoice_keeps_both_postings(documents):
    lines = [d for d in documents if d.get("reference") == "002-2026071"]
    assert len(lines) == 2
    assert lines[0]["excel_row"] != lines[1]["excel_row"]
    assert all(d["amount_eur"] == 30402.59 and d["month"] == "2026-07" for d in lines)


def test_latest_po_snapshot(documents):
    orders = {d["po_number"]: d for d in documents if d["source_type"] == "po"}
    assert len(orders) == 40
    order = orders["4500010005"]
    assert order["snapshot_date"] == "2026-12-31"
    assert order["remaining_eur"] == -4813.14
    assert "Tweedle Dum" in order["chunk_text"]
