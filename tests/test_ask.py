"""Exercise retrieval offline with a fake index and SDK-shaped matches."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from pinecone.models.documents.document import Document

from pennypincher import ask


def match(key, score=0.9):
    return Document({
        "_id": key, "_score": score, "chunk_text": f"Terms {key}",
        "source_file": "terms.md", "section": "3", "remaining_eur": 0,
    })


@pytest.fixture
def index(monkeypatch):
    fake = Mock()
    monkeypatch.setattr(ask, "get_index", lambda: fake)
    return fake


def test_hybrid_fuses_by_rank_and_keeps_tags(index):
    index.documents.search.side_effect = [
        SimpleNamespace(matches=[match(key) for key in "abcdef"]),
        SimpleNamespace(matches=[match("x", 90), match("b", 20)]),
    ]
    hits = ask.search("fees")
    assert len(hits) == 5
    assert len({hit["id"] for hit in hits}) == 5
    assert hits[0] == {
        "id": "b", "text": "Terms b", "source": "terms.md",
        "score": pytest.approx(2 / 3), "tags": {"section": "3", "remaining_eur": 0},
    }
    calls = [call.kwargs for call in index.documents.search.call_args_list]
    assert [call["score_by"] for call in calls] == [
        [{"type": "embed", "field": "chunk_text", "query": "fees"}],
        [{"type": "text", "fields": ["chunk_text"], "query": "fees"}],
    ]
    for call in calls:
        assert call["namespace"] == "week2-documents"
        assert call["top_k"] == 10
        assert {"chunk_text", "source_file", "section", "reference"} <= set(call["include_fields"])


@pytest.mark.parametrize("mode,kind", [("meaning", "embed"), ("keyword", "text")])
def test_single_mode_preserves_native_score(index, mode, kind):
    index.documents.search.return_value.matches = [match("a", 0.42)]
    assert ask.search("fees", top_k=1, mode=mode)[0]["score"] == 0.42
    index.documents.search.assert_called_once()
    request = index.documents.search.call_args.kwargs
    assert request["score_by"][0]["type"] == kind
    assert request["top_k"] == 1


def test_top_meaning_hit_survives_lower_ranked_invoice_overlap(index):
    index.documents.search.side_effect = [
        SimpleNamespace(matches=[match(key) for key in ["cap", "a", "b", "c", "d", "e"]]),
        SimpleNamespace(matches=[match(key) for key in "cabde"]),
    ]
    assert "cap" in [hit["id"] for hit in ask.search("monthly billing")]


def test_custom_limit_and_empty_results(index):
    index.documents.search.return_value.matches = [match("a"), match("b")]
    assert len(ask.search("fees", top_k=1)) == 1
    index.documents.search.return_value.matches = []
    assert ask.search("fees") == []


@pytest.mark.parametrize("mode", ask.MODES)
def test_command(index, monkeypatch, capsys, mode):
    index.documents.search.return_value.matches = [match("a")]
    monkeypatch.setattr("sys.argv", ["ask", "--mode", mode, "fees"])
    ask.main()
    output = capsys.readouterr().out
    assert f"Mode: {mode}" in output
    assert "Terms a" in output and "terms.md" in output


@pytest.fixture
def answering(monkeypatch):
    fake_search = Mock(return_value=[
        {"source": "terms.md", "tags": {"section": "3"}, "text": "Cap €50,000."},
        {"source": "Actuals_FY2026.xlsx", "text": "June services",
         "tags": {"excel_row": 566.0, "document_no": 5105600846.0, "reference": "007-2026061"}},
    ])
    model = Mock()
    monkeypatch.setattr(ask, "search", fake_search)
    monkeypatch.setattr(ask, "get_model", lambda: model)
    return fake_search, model


def test_answer_prompt_and_sources(answering):
    search, model = answering
    text = "June fee [007-2026061, 2026-07-14]. Cap €50,000 [terms.md §3] [terms.md §3]."
    model.complete.return_value.text = text
    result = ask.answer("Allowed?")
    search.assert_called_once_with("Allowed?", top_k=5, mode="hybrid")
    prompt = model.complete.call_args.args[0]
    for part in ("Allowed?", "[terms.md §3]", "[007-2026061, 2026-07-14]",
                 "Cap €50,000.", "June services", ask.NOT_FOUND, "ONLY"):
        assert part in prompt
    assert result.pop("retrieved_hits") == search.return_value
    assert result.pop("elapsed_seconds") >= 0
    assert result.pop("source_details") == [
        {"label": "007-2026061, 2026-07-14", "text": "June services"},
        {"label": "terms.md §3", "text": "Cap €50,000."},
    ]
    assert result == {"answer": text, "sources": ["007-2026061, 2026-07-14", "terms.md §3"],
                      "citation_ok": True, "warning": None}


def test_kestrel_postings_stay_distinct(answering):
    search, model = answering
    search.return_value = [
        {"source": "Actuals_FY2026.xlsx", "text": "Kestrel", "tags": {
            "reference": "002-2026071", "document_no": number, "excel_row": row}}
        for row, number in [(562, 5105600704), (568, 5105600707)]
    ]
    labels = ["002-2026071, 2026-07-14", "002-2026071, 2026-07-17"]
    model.complete.return_value.text = f"Twice [{labels[0]}] [{labels[1]}]."
    result = ask.answer("Duplicate?")
    assert result["sources"] == labels
    assert result["citation_ok"]


@pytest.mark.parametrize("text,sources", [
    ("No evidence.", []),
    ("Wrong section [terms.md §4].", []),
    ("Cap [terms.md §3]. Another claim.", ["terms.md §3"]),
    ("Paid [terms.md §3] [007-2026061, 2026-07-15].", ["terms.md §3"]),
])
def test_citation_failures_preserve_answer(answering, text, sources):
    _, model = answering
    model.complete.return_value.text = text
    result = ask.answer("Fees?")
    assert result["answer"] == text
    assert result["sources"] == sources
    assert [detail["label"] for detail in result["source_details"]] == sources
    assert result["citation_ok"] is False
    assert result["warning"]


def test_refusal_with_and_without_hits(answering, monkeypatch):
    monkeypatch.setattr(ask, "time", SimpleNamespace(perf_counter=Mock(side_effect=[1, 3, 4, 6])))
    search, model = answering
    model.complete.return_value.text = ask.NOT_FOUND
    expected = {"answer": "I couldn't find this in my documents.", "sources": [],
                "source_details": [], "elapsed_seconds": 2,
                "citation_ok": True, "warning": None}
    assert ask.answer("AWS?") == {**expected, "retrieved_hits": search.return_value}
    search.return_value = []
    assert ask.answer("AWS?") == {**expected, "retrieved_hits": search.return_value}
    model.complete.assert_called_once()


def test_answer_command_shows_warning(answering, monkeypatch, capsys):
    search, model = answering
    model.complete.return_value.text = "No citation here."
    monkeypatch.setattr("sys.argv", ["ask", "--answer", "--mode", "keyword", "Fees?"])
    ask.main()
    search.assert_called_once_with("Fees?", top_k=5, mode="keyword")
    output = capsys.readouterr().out
    assert "No citation here." in output and "citation_ok: false" in output and "Warning:" in output


def test_answer_forwards_custom_top_k(answering):
    search, model = answering
    model.complete.return_value.text = ask.NOT_FOUND
    ask.answer("Fees?", top_k=8)
    search.assert_called_once_with("Fees?", top_k=8, mode="hybrid")
