"""Run the Week 2 questions with python -m evals.run_eval."""

import argparse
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


def evaluate(question, top_k=5):
    row = {key: question[key] for key in ("id", "question", "expected_sources", "expected_refusal")}
    if question["status"] == "not routed yet":
        return dict(row, status="not routed yet", answer="not routed yet")
    try:
        result = answer(question["question"], top_k=top_k)
    except Exception as error:
        # Avoid storing credentials or service response bodies.
        return dict(row, status="error", error=type(error).__name__)

    hits = result["retrieved_hits"][:top_k]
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


def comparison_metrics(rows):
    """Summarize saved CSV rows, excluding skipped questions and service errors."""
    completed = [r for r in rows if r["status"] == "completed"]
    checked = [r for r in completed if r["all_sources_found"]]
    found = sum(r["all_sources_found"] == "yes" for r in checked)
    unexpected = sum(r["refused"] == "yes" and r["expected_refusal"] == "no" for r in completed)
    citations = sum(r["citation_ok"].lower() == "true" for r in completed)
    seconds = [float(r["seconds"]) for r in completed]
    return {
        "All expected sources retrieved": f"{found}/{len(checked)}",
        "Unexpected refusals": str(unexpected),
        "Citation OK": f"{citations}/{len(completed)}",
        "Average time": f"{mean(seconds):.2f}s" if seconds else "N/A",
    }


def print_comparison(baseline, output, top_k):
    with baseline.open(encoding="utf-8-sig", newline="") as file:
        before = comparison_metrics(csv.DictReader(file))
    with output.open(encoding="utf-8-sig", newline="") as file:
        after = comparison_metrics(csv.DictReader(file))
    print(f"\n{'Metric':<32}{'Top 5':>10}{f'Top {top_k}':>10}")
    for metric in before:
        print(f"{metric:<32}{before[metric]:>10}{after[metric]:>10}")


def run(output=None, *, top_k=5):
    if not 1 <= top_k <= 10_000:
        raise ValueError("top_k must be between 1 and 10,000.")
    if output is None:
        output = FOLDER / f"results_top{top_k}.csv"
    rows = []
    with output.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        for question in read_questions():
            row = evaluate(question, top_k)
            writer.writerow(row)
            file.flush()
            rows.append(row)
            print(row["id"], row["status"], row.get("error", ""), row.get("seconds", ""), flush=True)
    print_summary(rows)
    baseline = output.with_name("results_top5.csv")
    if top_k != 5 and baseline.exists():
        print_comparison(baseline, output, top_k)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--top-k", type=int, default=5, help="Chunks per question (default 5)")
    args = parser.parse_args()
    run(top_k=args.top_k)
