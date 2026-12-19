"""Run the Streamlit screen with a fake answer function."""

from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from pennypincher import ask


@pytest.fixture
def screen(monkeypatch):
    fake = Mock(return_value={
        "answer": "Fees capped [terms.md §3].",
        "sources": ["terms.md §3"],
        "source_details": [{"label": "terms.md §3", "text": "Original fees section"}],
        "elapsed_seconds": 1.25, "citation_ok": False, "warning": "Check citations.",
    })
    monkeypatch.setattr(ask, "answer", fake)
    app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not app.exception
    fake.assert_not_called()
    return app, fake


def test_submit_and_keep_answer(screen):
    app, fake = screen
    assert [tab.label for tab in app.tabs][:3] == ["Variance", "PO status", "Ask PennyPincher"]
    app.text_input(key="ask_question").set_value("Fees?")
    app.tabs[2].button[-1].click().run()
    app.run()
    fake.assert_called_once_with("Fees?")
    tab = app.tabs[2]
    assert tab.warning[0].value == "Check citations."
    assert any("1.25 seconds" in item.value for item in tab.caption)
    assert any("Fees capped" in item.value for item in tab.markdown)
    assert tab.expander[0].label == "terms.md §3"
    assert tab.expander[0].text[0].value == "Original fees section"


def test_examples_and_refusal(screen):
    app, fake = screen
    fake.return_value.update(answer=ask.NOT_FOUND, sources=[], source_details=[],
                             citation_ok=True, warning=None)
    for index, question in enumerate([
        "Is Tidemark allowed to bill €68,400 for June?",
        "Should we pay Northgate's €6,240 invoice from August?",
        "What is Rumpel Stiltskin's hourly rate?",
    ]):
        app.tabs[2].button[index].click().run()
        fake.assert_called_with(question)
        assert app.text_input(key="ask_question").value == question
    assert fake.call_count == 3
    assert not app.tabs[2].expander
    assert any(ask.NOT_FOUND in item.value for item in app.tabs[2].markdown)


def test_blank_question_and_service_error(screen):
    app, fake = screen
    app.tabs[2].button[-1].click().run()
    fake.assert_not_called()
    assert app.tabs[2].warning
    fake.side_effect = RuntimeError("private details")
    app.tabs[2].button[0].click().run()
    assert "private details" not in app.tabs[2].error[0].value
