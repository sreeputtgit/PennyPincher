"""Run the live Monday check with uv run python -m pennypincher.check_setup."""

import re
import time
from pathlib import Path

from dotenv import dotenv_values
from llama_index.llms.openrouter import OpenRouter
from pinecone import Pinecone

NAMESPACE = "setup-test"
RECORD_ID = "test-vendor-limit"
TEXT = "Test Vendor has a monthly spending limit of €5,000."
QUESTION = "What is Test Vendor's monthly spending limit?"
MODEL = "google/gemma-4-31b-it"


def check_env():
    keys = dotenv_values(Path(__file__).resolve().parents[1] / ".env")
    for name in ("PINECONE_API_KEY", "OPENROUTER_API_KEY"):
        if not (keys.get(name) or "").strip():
            raise ValueError(f"Missing {name} in .env")
    return keys["PINECONE_API_KEY"], keys["OPENROUTER_API_KEY"]


def check_pinecone(documents):
    documents.upsert(
        namespace=NAMESPACE,
        documents=[{"_id": RECORD_ID, "chunk_text": TEXT}],
    )
    print("✓ Pinecone accepted the test record")

    # A successful write may take a few seconds to appear in search.
    deadline = time.monotonic() + 10
    while (remaining := deadline - time.monotonic()) > 0:
        result = documents.search(
            namespace=NAMESPACE,
            score_by=[{"type": "embed", "field": "chunk_text", "query": QUESTION}],
            top_k=1,
            include_fields=["chunk_text"],
            timeout=remaining,
        )
        for match in result.matches:
            text = match.get("chunk_text")
            if match.id == RECORD_ID and text == TEXT:
                return text
        time.sleep(max(0, min(1, deadline - time.monotonic())))
    raise TimeoutError("Test record did not appear in search within 10 seconds")


def check_openrouter(model, text):
    response = model.complete(f"Answer using only this record: {text}\n{QUESTION}")
    answer = response.text.strip()
    if not re.search(r"(?<!\d)5[, ]?000(?:\.00)?(?!\d|[.,]\d)", answer):
        raise ValueError("OpenRouter did not return the expected amount of €5,000")
    return answer


if __name__ == "__main__":
    stage = "Environment"
    try:
        pinecone_key, router_key = check_env()
        print("✓ Both keys loaded from .env")
        stage = "Pinecone"
        index = Pinecone(api_key=pinecone_key).index("pennypincher")
        record = check_pinecone(index.documents)
        print(f"✓ Retrieved from pennypincher/{NAMESPACE}: {record}")
        stage = "OpenRouter"
        model = OpenRouter(model=MODEL, api_key=router_key, max_tokens=80, temperature=0)
        print(f"Question: {QUESTION}")
        print(f"✓ {MODEL} answered: {check_openrouter(model, record)}")
        print("All setup checks passed!")
    except Exception as error:
        # Service errors may contain credentials. Only show safe diagnostics.
        detail = str(error) if type(error) in (ValueError, TimeoutError) else type(error).__name__
        raise SystemExit(f"{stage} failed: {detail}") from None
