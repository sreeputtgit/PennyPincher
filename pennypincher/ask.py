"""Search PennyPincher documents and print the original passages."""

import argparse
from collections import Counter
from pathlib import Path

from dotenv import dotenv_values
from pinecone import Pinecone

from .index import INDEX_NAME, NAMESPACE

MODES = ("hybrid", "meaning", "keyword")
# With short lists, keep a first-place hit competitive with two lower ranks.
RRF_OFFSET = 1
# Pinecone search only returns fields we request, plus the ID and score.
FIELDS = [
    "chunk_text", "source_file", "source_type", "document_name", "section",
    "section_title", "vendor", "po_number", "cost_center", "month", "amount_eur",
    "excel_row", "document_no", "reference", "doc_type", "gl_account", "owner",
    "snapshot_date", "start_date", "end_date", "invoiced_eur", "remaining_eur",
]


def get_index():
    key = dotenv_values(Path(__file__).resolve().parents[1] / ".env").get("PINECONE_API_KEY")
    if not key or not key.strip():
        raise ValueError("Missing PINECONE_API_KEY in .env")
    return Pinecone(api_key=key).index(INDEX_NAME)


def _ranked_hits(index, question, mode, limit):
    if mode == "meaning":
        clause = {"type": "embed", "field": "chunk_text", "query": question}
    else:
        clause = {"type": "text", "fields": ["chunk_text"], "query": question}

    result = index.documents.search(
        namespace=NAMESPACE, score_by=[clause], top_k=limit, include_fields=FIELDS
    )
    hits = []
    for match in result.matches:
        fields = match.to_dict()
        hits.append({
            "id": match.id,
            "text": fields["chunk_text"],
            "score": match.score,
            "source": fields["source_file"],
            "tags": {
                name: fields[name] for name in FIELDS
                if name not in ("chunk_text", "source_file") and fields.get(name) is not None
            },
        })
    return hits


def merge_hits(meaning, keyword, top_k):
    """Reciprocal rank fusion gives each list equal weight regardless of score scale."""
    scores = Counter()
    hits = {}
    for ranking in (meaning, keyword):
        for rank, hit in enumerate(ranking, start=1):
            key = hit["id"]
            hits[key] = hit
            scores[key] += 1 / (RRF_OFFSET + rank)
    return [{**hits[key], "score": score} for key, score in scores.most_common(top_k)]


def hybrid_search(index, question, top_k):
    limit = min(2 * top_k, 10_000)
    meaning = _ranked_hits(index, question, "meaning", limit)
    keyword = _ranked_hits(index, question, "keyword", limit)
    return merge_hits(meaning, keyword, top_k)


def search(question: str, top_k: int = 5, *, mode: str = "hybrid") -> list[dict]:
    """Return fused scores for hybrid and Pinecone scores for single searches."""
    question = question.strip()
    if not question:
        raise ValueError("Enter a question.")
    if mode not in MODES:
        raise ValueError(f"Unknown search mode {mode!r}")
    if not 1 <= top_k <= 10_000:
        raise ValueError("top_k must be between 1 and 10,000.")
    index = get_index()
    if mode == "hybrid":
        return hybrid_search(index, question, top_k)
    return _ranked_hits(index, question, mode, top_k)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--mode", choices=MODES, default="hybrid")
    args = parser.parse_args()
    if not args.question.strip():
        parser.error("Enter a question.")
    try:
        hits = search(args.question, mode=args.mode)
    except Exception as error:
        # Service responses can contain credentials.
        raise SystemExit(f"Search failed ({type(error).__name__}). Check .env and Pinecone connectivity.") from None

    print(f"Question: {args.question}\nMode: {args.mode}")
    if not hits:
        print("No matching chunks.")
    for rank, hit in enumerate(hits, start=1):
        print(f"\n--- Hit {rank} of {len(hits)} ---")
        print(f"Score: {hit['score']:.6f}\nSource: {hit['source']}")
        print(" | ".join(f"{name}: {value}" for name, value in hit["tags"].items()))
        print(f"\n{hit['text']}")


if __name__ == "__main__":
    main()
