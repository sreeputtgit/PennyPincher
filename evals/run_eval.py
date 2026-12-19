"""Run the Week 2 questions with python -m evals.run_eval."""

import csv
from pathlib import Path
from statistics import mean

from pennypincher.ask import NOT_FOUND, answer

FOLDER = Path(__file__).resolve().parent
FIELDS = [
    "id", "question", "status", "answer", "sources_cited", "citation_ok", "warning",
    "expected_sources", "source_checks", "retrieval_hit", "all_sources_found",
    "expected_refusal", "refused", "seconds", "faithful", "error",
]


def read_questions():
    with (FOLDER / "questions.csv").open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def matches(check, hit):
    """Match one expected source against one retrieved chunk."""
    tags = hit["tags"]
    kind = tags.get("source_type")
    if " §" in check:
        name, section = check.split(" §")
        return name in Path(hit["source"]).stem.split("_") and tags.get("section") == section
    if check.startswith("PO "):
        return kind == "po" and tags.get("po_number") == check[3:]
    if kind != "actual":
        return False
    if check.startswith("Invoice "):
        reference, _, date = check[8:].partition(", ")
        return tags.get("reference") == reference and (not date or tags.get("posting_date") == date)

    # One relevant line satisfies a group. Explicit pairs use separate checks.
    text = hit["text"].upper()
    if check == "Quayside RE-ACCR":
        return "RE-ACCR" in text and "4500010021" in text
    if check == "CC42010 late reclass":
        return "LATE RECLASS MAR26" in text and tags.get("cost_center") == "CC42010"
    if check == "Brightwell May accrual":
        return "ACCR" in text and "4500010017" in text and "MAY" in text
    if check == "Vaultline February accrual":
        return "ACCR" in text and "4500010028" in text and "FEB" in text
    if check == "Bigbad Wolf invoices":
        return tags.get("doc_type") == "RE" and "BIGBAD" in text and "WOLF" in text
    if check == "Rumpel Stiltskin invoices":
        return tags.get("doc_type") == "RE" and "STILTSKIN" in text
    raise ValueError(f"Unknown source check {check}")


def yes_no(value):
    return "yes" if value else "no"


def evaluate(question):
    row = {key: question[key] for key in ("id", "question", "expected_sources", "expected_refusal")}
    if question["status"] == "not routed yet":
        return dict(row, status="not routed yet", answer="not routed yet")
    try:
        result = answer(question["question"])
    except Exception as error:
        # Avoid storing credentials or service response bodies.
        return dict(row, status="error", error=type(error).__name__)

    hits = result["retrieved_hits"][:5]
    checks = {
        check: any(matches(check, hit) for hit in hits)
        for check in question["checks"].split("; ") if check
    }
    if checks:
        row.update(
            source_checks="; ".join(f"{key}: {yes_no(found)}" for key, found in checks.items()),
            retrieval_hit=yes_no(any(checks.values())),
            all_sources_found=yes_no(all(checks.values())),
        )
    return dict(
        row, status="completed", answer=result["answer"],
        sources_cited="; ".join(result["sources"]), citation_ok=result["citation_ok"],
        warning=result["warning"], refused=yes_no(result["answer"] == NOT_FOUND),
        seconds=round(result["elapsed_seconds"], 3),
    )


def print_summary(rows):
    completed = [r for r in rows if r["status"] == "completed"]
    retrieval = [r for r in completed if "retrieval_hit" in r]
    expected = [r for r in completed if r["expected_refusal"] == "yes"]
    refusals = sum(r["refused"] == "yes" for r in completed)
    correct = sum(r["refused"] == "yes" for r in expected)
    print(f"\nCompleted {len(completed)}/{len(rows)} questions")
    print("Not routed yet", sum(r["status"] == "not routed yet" for r in rows))
    print("Errors", sum(r["status"] == "error" for r in rows))
    print(f"Retrieval hits {sum(r['retrieval_hit'] == 'yes' for r in retrieval)}/{len(retrieval)}")
    print(f"All sources found {sum(r['all_sources_found'] == 'yes' for r in retrieval)}/{len(retrieval)}")
    print(f"Refusals {refusals} (correct {correct}/{len(expected)}, unexpected {refusals - correct})")
    print(f"Citation OK {sum(r['citation_ok'] for r in completed)}/{len(completed)}")
    if completed:
        print(f"Average time {mean(r['seconds'] for r in completed):.2f} seconds")


def run(output=FOLDER / "results.csv"):
    rows = []
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for question in read_questions():
            row = evaluate(question)
            writer.writerow(row)
            file.flush()
            rows.append(row)
            print(row["id"], row["status"], row.get("error", ""), row.get("seconds", ""), flush=True)
    print_summary(rows)


if __name__ == "__main__":
    run()
