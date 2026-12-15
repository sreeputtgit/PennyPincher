"""Local chunking and export checks. No Pinecone or OpenRouter calls."""

import json
from collections import defaultdict
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from llama_index.core.utils import get_tokenizer

from pennypincher.documents import load_contracts, load_documents
from pennypincher.index import build_chunks, save_chunks, upsert_chunks, verify_chunks


def test_small_chunks_preserve_headers_sections_and_tags():
    sections = load_contracts()
    chunks = build_chunks(sections, chunk_size=128)
    assert len(chunks) > len(sections)
    assert len({c["_id"] for c in chunks}) == len(chunks)

    tokenize = get_tokenizer()
    grouped = defaultdict(list)
    for chunk in chunks:
        assert len(tokenize(chunk["chunk_text"])) <= 128
        grouped[chunk["source_file"], chunk["section"]].append(chunk)

    for section in sections:
        header, body = section["chunk_text"].split("\n", 1)
        parts = grouped[section["source_file"], section["section"]]
        bodies = []
        for part in parts:
            assert part["chunk_text"].startswith(header + "\n")
            assert all(part[key] == value for key, value in section.items() if key != "chunk_text")
            bodies.append(part["chunk_text"].split("\n", 1)[1])
        assert " ".join(bodies).split() == body.split()


def test_ids_repeat_and_workbook_rows_stay_whole():
    documents = load_documents()
    chunks = build_chunks(documents)
    assert len(chunks) == len(documents)
    assert chunks == build_chunks(documents)
    assert len({c["_id"] for c in chunks}) == len(chunks)
    rows = [d for d in documents if d["source_type"] in ("actual", "po")]
    for row, chunk in zip(rows, build_chunks(rows, chunk_size=1), strict=True):
        assert chunk == {**row, "_id": chunk["_id"]}


def test_duplicate_ids_are_rejected():
    section = load_contracts()[0]
    with pytest.raises(ValueError, match="Duplicate chunk ID"):
        build_chunks([section, section])


def test_header_must_leave_space_for_text():
    with pytest.raises(ValueError, match="no room"):
        build_chunks(load_contracts(), chunk_size=1)


def test_jsonl_round_trip_and_rebuild(tmp_path):
    path = tmp_path / "output" / "chunks.jsonl"
    chunks = build_chunks(load_contracts())
    save_chunks(chunks, path)
    save_chunks(chunks, path)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == chunks
    assert any("€" in line for line in lines)


def test_upload_caps_batches_and_preserves_records():
    chunks = [{"_id": str(i), "chunk_text": "invoice", "amount_eur": i} for i in range(1136)]
    documents = Mock()
    documents.upsert.side_effect = lambda **kw: SimpleNamespace(upserted_count=len(kw["documents"]))
    upsert_chunks(documents, chunks)
    calls = documents.upsert.call_args_list
    assert all(call.kwargs["namespace"] == "week2-documents" for call in calls)
    batches = [call.kwargs["documents"] for call in calls]
    assert [len(batch) for batch in batches] == [96] * 11 + [80]
    assert [doc for batch in batches for doc in batch] == chunks


def test_partial_upload_stops():
    documents = Mock()
    documents.upsert.return_value.upserted_count = 0
    with pytest.raises(RuntimeError, match="Incomplete upload"):
        upsert_chunks(documents, [{"_id": "a", "chunk_text": "test"}])


def test_verify_retries_missing_records_and_checks_tags(monkeypatch):
    monkeypatch.setattr("pennypincher.index.time.sleep", lambda seconds: None)
    documents = Mock()
    chunk = {"_id": "a", "chunk_text": "test", "vendor": "Example"}
    documents.fetch.side_effect = [
        SimpleNamespace(documents={}),
        SimpleNamespace(documents={"a": chunk}),
    ]
    verify_chunks(documents, [chunk])
    documents.fetch.assert_called_with(namespace="week2-documents", ids=["a"])
    documents.fetch.side_effect = None
    documents.fetch.return_value.documents = {"a": {**chunk, "vendor": "Wrong"}}
    with pytest.raises(TimeoutError, match="Verification failed"):
        verify_chunks(documents, [chunk])
