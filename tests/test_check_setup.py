from unittest.mock import Mock

import pytest
from pinecone import Document

from pennypincher import check_setup as setup


def test_missing_key(monkeypatch):
    monkeypatch.setattr(setup, "dotenv_values", lambda path: {"PINECONE_API_KEY": "fake"})
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        setup.check_env()


def test_search_retries_without_repeating_write(monkeypatch):
    monkeypatch.setattr(setup, "time", Mock(monotonic=Mock(return_value=0)))
    record = {"_id": setup.RECORD_ID, "chunk_text": setup.TEXT}
    documents = Mock()
    documents.search.side_effect = [Mock(matches=[]), Mock(matches=[Document(record)])]
    assert setup.check_pinecone(documents) == setup.TEXT
    documents.upsert.assert_called_once_with(namespace="setup-test", documents=[record])
    assert documents.search.call_count == 2
    assert documents.search.call_args.kwargs["include_fields"] == ["chunk_text"]


def test_search_stops_after_ten_seconds(monkeypatch):
    clock = Mock()
    clock.monotonic.side_effect = [0, 0, 9.5, 10]
    monkeypatch.setattr(setup, "time", clock)
    documents = Mock()
    documents.search.return_value.matches = [Document({"_id": "other", "chunk_text": setup.TEXT})]
    with pytest.raises(TimeoutError, match="10 seconds"):
        setup.check_pinecone(documents)
    clock.sleep.assert_called_once_with(0.5)


def test_question_uses_retrieved_text():
    model = Mock()
    model.complete.return_value.text = "€5,000 per month"
    assert setup.check_openrouter(model, "Example record") == "€5,000 per month"
    prompt = model.complete.call_args.args[0]
    assert "Example record" in prompt and setup.QUESTION in prompt


@pytest.mark.parametrize("answer", ["€50,000", "€5000.99", "Unknown"])
def test_unexpected_amount_fails(answer):
    model = Mock()
    model.complete.return_value.text = answer
    with pytest.raises(ValueError, match="expected amount"):
        setup.check_openrouter(model, setup.TEXT)
