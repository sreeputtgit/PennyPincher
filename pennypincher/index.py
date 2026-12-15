"""Build a local JSONL file for inspection before indexing in Pinecone."""

import argparse
import json
from collections import Counter
from pathlib import Path

from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.utils import get_tokenizer

from .documents import Document, load_documents

OUTPUT_FILE = Path(__file__).resolve().parents[1] / "output" / "chunks.jsonl"
DEFAULT_CHUNK_SIZE = 512


def _split_section(text: str, chunk_size: int) -> list[str]:
    """Reserve space for the same searchable header on every piece."""
    tokenize = get_tokenizer()
    if len(tokenize(text)) <= chunk_size:
        return [text]

    header, body = text.split("\n", 1)
    prefix = header + "\n"
    body_limit = chunk_size - len(tokenize(prefix))
    if body_limit < 1:
        raise ValueError(f"Chunk size leaves no room after header {header!r}")

    splitter = SentenceSplitter(chunk_size=body_limit, chunk_overlap=0)
    pieces = [prefix + part for part in splitter.split_text(body)]
    if any(len(tokenize(piece)) > chunk_size for piece in pieces):
        raise ValueError(f"Split exceeded the token limit for {header!r}")
    return pieces


def build_chunks(
    documents: list[Document], chunk_size: int = DEFAULT_CHUNK_SIZE
) -> list[Document]:
    """Use source locations for repeatable IDs, including duplicate invoices."""
    chunks = []
    seen = set()
    for doc in documents:
        kind = doc["source_type"]
        text = doc["chunk_text"]
        if kind in ("contract", "policy"):
            key = f"{doc['source_file']}-{doc['section']}"
            pieces = _split_section(text, chunk_size)
        elif kind == "actual":
            key = f"{doc['source_file']}-row-{doc['excel_row']}"
            pieces = [text]
        elif kind == "po":
            key = doc["po_number"]
            pieces = [text]
        else:
            raise ValueError(f"Unknown source type {kind!r}")

        for number, piece in enumerate(pieces, start=1):
            chunk_id = f"{kind}-{key}-{number}"
            if chunk_id in seen:
                raise ValueError(f"Duplicate chunk ID {chunk_id}")
            seen.add(chunk_id)
            chunks.append({**doc, "_id": chunk_id, "chunk_text": piece})
    return chunks


def save_chunks(chunks: list[Document], path: Path = OUTPUT_FILE) -> None:
    """Write one JSON object per line, retaining readable euro signs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as output:
        for chunk in chunks:
            output.write(json.dumps(chunk, ensure_ascii=False, allow_nan=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE,
                        help="Contract and policy token limit including headers (default 512)")
    args = parser.parse_args()
    chunks = build_chunks(load_documents(), args.chunk_size)
    save_chunks(chunks)
    print(f"Saved {len(chunks):,} chunks to output/chunks.jsonl")
    print(f"Contract and policy limit of {args.chunk_size} tokens including headers")
    counts = Counter(chunk["source_type"] for chunk in chunks)
    for kind, count in counts.items():
        print(f"  {kind:<10} {count:>5,}")
    for kind in counts:
        example = next(c for c in chunks if c["source_type"] == kind and c.get("section") != "Overview")
        print(f"\n{example['_id']}\n{example['chunk_text']}")


if __name__ == "__main__":
    main()
