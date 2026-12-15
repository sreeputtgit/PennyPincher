"""Build local chunks, or upload the inspected JSONL with --upload."""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from dotenv import dotenv_values
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.utils import get_tokenizer
from pinecone import Pinecone

from .documents import Document, load_documents

OUTPUT_FILE = Path(__file__).resolve().parents[1] / "output" / "chunks.jsonl"
DEFAULT_CHUNK_SIZE = 512
INDEX_NAME = "pennypincher"
NAMESPACE = "week2-documents"
BATCH_SIZE = 96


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


def upsert_chunks(documents, chunks: list[Document]) -> None:
    """Send plain text and tags. Pinecone embeds chunk_text in the index."""
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start:start + BATCH_SIZE]
        result = documents.upsert(namespace=NAMESPACE, documents=batch)
        if result.upserted_count != len(batch):
            raise RuntimeError(f"Incomplete upload starting at record {start + 1}")
        print(f"Accepted {start + len(batch):,} of {len(chunks):,}", flush=True)


def verify_chunks(documents, chunks: list[Document]) -> None:
    """Read back every expected ID and compare its text and tags."""
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start:start + BATCH_SIZE]
        ids = [chunk["_id"] for chunk in batch]
        for attempt in range(6):
            stored = documents.fetch(namespace=NAMESPACE, ids=ids).documents
            if all(
                chunk["_id"] in stored and all(
                    stored[chunk["_id"]].get(key) == value
                    for key, value in chunk.items() if key != "_id"
                )
                for chunk in batch
            ):
                break
            if attempt == 5:
                raise TimeoutError(f"Verification failed starting at record {start + 1}")
            # Recently written documents can take a moment to become visible.
            time.sleep(2)


def upload_file(chunk_size: int) -> None:
    with OUTPUT_FILE.open(encoding="utf-8") as source:
        chunks = [json.loads(line) for line in source]
    if not chunks or chunks != build_chunks(load_documents(), chunk_size):
        raise SystemExit("Export differs from the current sources or size. Rebuild and inspect it first.")
    key = dotenv_values(OUTPUT_FILE.parents[1] / ".env").get("PINECONE_API_KEY")
    if not key or not key.strip():
        raise SystemExit("Missing PINECONE_API_KEY in .env")
    print(f"Uploading to {INDEX_NAME}/{NAMESPACE}")
    try:
        documents = Pinecone(api_key=key).index(INDEX_NAME).documents
        upsert_chunks(documents, chunks)
        verify_chunks(documents, chunks)
    except Exception as error:
        # Avoid printing service responses that could include credentials.
        detail = str(error) if type(error) in (RuntimeError, TimeoutError) else type(error).__name__
        raise SystemExit(f"Pinecone upload or verification failed ({detail})") from None
    print(f"Verified text and tags for {len(chunks):,} chunks in {INDEX_NAME}/{NAMESPACE}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upload", action="store_true", help="Upload and verify the existing export")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE,
                        help="Contract and policy token limit including headers (default 512)")
    args = parser.parse_args()
    if args.upload:
        upload_file(args.chunk_size)
        return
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
