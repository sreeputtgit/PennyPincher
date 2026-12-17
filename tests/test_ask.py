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
