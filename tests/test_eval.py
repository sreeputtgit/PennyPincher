"""Offline checks for the Week 2 evaluation."""

import csv
from unittest.mock import Mock

from evals import run_eval as evaluation
from pennypincher.ask import _add_posting_dates
from pennypincher.documents import load_documents


def fake_result(hits, text="€68,400"):
    return dict(answer=text, sources=[], citation_ok=True, warning=None,
                retrieved_hits=hits, elapsed_seconds=2.5)


def test_all_expected_sources_exist():
    questions = evaluation.read_questions()
    assert [q["id"] for q in questions] == list(map(str, range(1, 16)))
    hits = [{"source": d["source_file"], "text": d["chunk_text"], "tags": d}
            for d in load_documents()]
    _add_posting_dates(hits)
    for question in questions[:12]:
        for check in question["checks"].split("; "):
            assert any(evaluation.matches(check, hit) for hit in hits), check


def test_only_first_five_count_even_when_no_sources_cited(monkeypatch):
    question = evaluation.read_questions()[1]
    contract = {"source": "SOW_Tidemark_Integration_Services.md", "tags": {"section": "3"}}
    wrong = {**contract, "tags": {"section": "2"}}
    invoice = {"tags": {"source_type": "actual", "reference": "007-2026061"},
               "source": "Actuals_FY2026.xlsx"}
    hits = [contract] + [wrong] * 4 + [invoice]
    monkeypatch.setattr(evaluation, "answer", lambda q: fake_result(hits))
    row = evaluation.evaluate(question)
    assert row["retrieval_hit"] == "yes" and row["all_sources_found"] == "no"
    assert "Invoice 007-2026061: no" in row["source_checks"]
    hits.pop(0)
    assert evaluation.evaluate(question)["source_checks"].startswith("Tidemark §3: no")


def test_kestrel_checks_require_distinct_dates():
    checks = evaluation.read_questions()[3]["checks"].split("; ")
    hit = {"tags": {"source_type": "actual", "reference": "002-2026071",
                    "posting_date": "2026-07-14"}}
    assert evaluation.matches(checks[1], hit)
    assert not evaluation.matches(checks[2], hit)


def test_csv_summary_skip_and_failure(monkeypatch, tmp_path, capsys):
    questions = evaluation.read_questions()
    fake = Mock(side_effect=[TimeoutError("private"), fake_result([], evaluation.NOT_FOUND)]
                + [fake_result([]) for _ in range(10)]
                + [fake_result([], evaluation.NOT_FOUND)] * 2)
    monkeypatch.setattr(evaluation, "answer", fake)
    path = tmp_path / "results.csv"
    evaluation.run(path)
    with path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 15 and all(row["faithful"] == "" for row in rows)
    assert [call.args[0] for call in fake.call_args_list] == [
        q["question"] for q in questions if q["id"] != "13"]
    assert rows[0]["error"] == "TimeoutError" and rows[0]["refused"] == ""
    assert rows[2]["answer"] == "€68,400"
    assert rows[12]["status"] == "not routed yet" and not rows[12]["seconds"]
    assert rows[13]["refused"] == "yes" and not rows[13]["retrieval_hit"]
    summary = capsys.readouterr().out
    assert "Retrieval hits 0/11" in summary
    assert "Refusals 3 (correct 2/2, unexpected 1)" in summary
    assert "Citation OK 13/13" in summary
    assert "Average time 2.50 seconds" in summary
