# PennyPincher

I'm learning to build with AI coding tools. PennyPincher is my course project:
a FinOps app that compares forecast to actuals and tracks POs, built week by week.

## Where we are: week 2 only
We're adding the Ask PennyPincher chat described in docs/week2_brief.md:
retrieval over my contracts, invoice lines and POs, with cited answers.
Please don't add anything from later weeks yet (agents, nudges, MCP, Ollama
chat models, Langfuse, PII masking). Pinecone does the embedding inside the index.

## How I'd like us to work
- Tell me your plan for each step and wait for my OK before coding.
- One small step at a time, and explain what you did in plain words.
- Explain each new RAG idea in plain words the first time we use it.
- Retrieval and answering code goes in pennypincher/, screen layout in app.py.
- Add tests as we go and run `uv run pytest` before saying a step is done.
  Tests must not call OpenRouter or Pinecone.
- Check with me before adding libraries, deleting files or pushing to GitHub.
- Please don't edit anything in data/sample/ or data/contracts/.
- API keys live in .env only, never in code or commits.

## Background reading
- docs/week2_brief.md: what we're building this week and how I'll check it
- docs/DATA_DICTIONARY.md: what every column means
- docs/plan.md: my full 6-week plan, for context only
