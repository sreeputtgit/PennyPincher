# PennyPincher

PennyPincher is a FinOps learning project built with Streamlit and pandas using
fictional FY2026 data. Week 1 compares forecasts with actual spending and tracks
purchase orders (POs). Week 2 adds **Ask PennyPincher** to investigate a
discrepancy using contracts, the month-end close policy and finance records.

For example, ask **“Is Tidemark allowed to bill €68,400 for June?”** The useful
evidence comes from two places. Section 3 of the contract sets a €50,000 monthly
cap, and the invoice for June services was posted on 14 July. Expand the cited
sources under the answer to check both records.

## Run the dashboard

With Python 3.11 or later and `uv` installed, run these commands from the
project folder.

```bash
uv sync
uv run streamlit run app.py
```

The two dashboard tabs work with the bundled files without API keys.

- **Variance** shows year-to-date insights, a chart by cost cluster and monthly
  detail. Filter by platform, month range, cost cluster and variance threshold.
  The table rounds to whole euros. Its CSV download keeps the source precision.
- **PO status** shows month-end balances, invoiced amounts, percentages used
  and remaining, last invoice dates and PO status. Negative balances are flagged.
- **Ask PennyPincher** accepts a question or one of three examples. It shows
  the answer, elapsed time, citation warnings and expandable source passages.
  Complete the setup below before asking a question.

**Replace sample files** accepts all four dashboard inputs together. The chat
searches the indexed sample data independently of uploads and dashboard filters.

## Set up Ask PennyPincher

1. Create a Pinecone document index named `pennypincher`. Configure its
   `chunk_text` string field for English full-text search and built-in
   `llama-text-embed-v2` embeddings with 1,024 dimensions and cosine similarity.
2. Add the following entries to a local `.env` file in the project root.
   Replace the placeholders with your own keys. Keep this file out of Git.

   ```dotenv
   PINECONE_API_KEY=<your Pinecone key>
   OPENROUTER_API_KEY=<your OpenRouter key>
   ```

3. Build the local export and inspect `output/chunks.jsonl`, which contains
   one searchable passage per line.

   ```bash
   uv run python -m pennypincher.index
   ```

4. Upload the export to the `week2-documents` namespace and verify the stored
   text and tags. Repeating the upload updates matching IDs. It leaves obsolete
   IDs in place.

   ```bash
   uv run python -m pennypincher.index --upload
   ```

The upload sends the sample records to Pinecone. Generating an answer sends
the question and retrieved passages to OpenRouter. Live calls can incur charges.

## How the chat works

Retrieval-augmented generation (RAG) means finding relevant passages first,
then giving them to a model as evidence for its answer.

```text
Markdown and Excel → Python loaders → LlamaIndex splits long sections
                                       ↓
                                  Pinecone index
                                       ↓
Question → meaning and keyword searches → merge rankings → top 5 passages
                                                                ↓
                           Answer and source passages ← OpenRouter
```

A **chunk** is one searchable piece of evidence. The default export contains
**1,136 chunks**. Contract and policy sections have a 512-token limit, including
a header with the document name, vendor when available and section title.

| Input | How it is used | Indexed chunks |
|---|---|---:|
| `data/contracts/*.md` | Eight vendor documents and the close policy, split into overviews and sections | 52 |
| `data/sample/Actuals_FY2026.xlsx` | One chunk per invoice or journal line from the Actuals sheet | 1,044 |
| `data/sample/PO_Report_FY2026.xlsx` | Latest snapshot per PO for chat, monthly snapshots for the dashboard | 40 |
| `data/sample/Forecast_FY2026.xlsx` | Forecast sheet for the dashboard | — |
| `data/sample/actuals_gl_accounts.csv` | GL account mapping for the dashboard | — |

The variance calculation subtracts forecast from actuals and excludes actual
rows in the Reclass and Accrual GL groups. Those journal lines remain searchable
in chat. See the [calculation guide](docs/calculations.md) for the details.

Pinecone creates embeddings, numerical representations of meaning, inside the
index. Keyword search also looks for matching words and identifiers. Hybrid
search combines the two rankings using reciprocal rank fusion, which rewards
high positions in either list. The default passes five distinct chunks to
`google/gemma-4-31b-it` through OpenRouter at temperature 0.1.

Citations identify the contract section or the invoice reference and posting
date, for example `[SOW_Tidemark_Integration_Services.md §3]` and
`[007-2026061, 2026-07-14]`. The app checks dates against the local Actuals
workbook so it can distinguish duplicate postings. Keep the workbook in sync
with the index.

Missing or unknown citations trigger a warning and leave the answer visible.
When the evidence is insufficient, the model is instructed to reply exactly
“I couldn't find this in my documents.”

### Try it in the terminal

The first command prints the retrieved passages. Add `--answer` to generate
a cited answer. Use `--mode hybrid` (the default), `meaning` or `keyword` to
compare retrieval methods.

```bash
uv run python -m pennypincher.ask "Is Tidemark allowed to bill €68,400 for June?"
uv run python -m pennypincher.ask --answer "Should we pay Northgate's €6,240 invoice from August?"
uv run python -m pennypincher.ask --mode keyword "002-2026071"
uv run python -m pennypincher.ask --mode meaning "Which fees are capped each month?"
```

## Week 2 evaluation

The [15 questions](evals/questions.csv) cover 12 document questions, two
questions that should be refused and one numerical question. Question 13 is
marked **not routed yet**. Chat does not yet call the dashboard calculations
for forecast-versus-actual questions.

### Manual review of the top-5 answers

| Measure | Result |
|---|---:|
| Faithful to the retrieved evidence | 9/14 (64.3%) |
| Fully correct against the reference answers | 7/14 (50.0%) |

An answer can reflect the evidence it received and still miss part of the
correct answer. For example, checking whether Kestrel was billed twice requires
both July postings. Seeing only one posting cannot rule out a duplicate.

### What changed when retrieval increased from five to eight chunks?

| Automated measure | [Top 5](evals/results.csv) | [Top 8](evals/results_top8.csv) |
|---|---:|---:|
| All expected sources retrieved | 4/12 | 4/12 |
| Unexpected refusals | 2 | 1 |
| Citation checks passed | 13/14 | 13/14 |
| Average response time | 1.99 s | 2.30 s |

For a group such as Rumpel's invoices, one matching line satisfies the group
check. Explicit pairs such as Kestrel's two postings are checked individually.
The automated citation check flags missing or unrecognized labels. A human
reviewer still needs to verify whether each source supports the claim.

**The app keeps five chunks by default.** Eight took 0.31 seconds longer on
average and found all expected sources just as often. Tinker Tailor's question
received an answer instead of a refusal, but the correction invoice was still
missing. That made the lower refusal count hard to interpret as an improvement.

### Repeat the experiment

These commands make live requests for 14 questions each. **Save a separate
copy of any manual reviews first.** Each run overwrites its own
`evals/results_top{k}.csv` and leaves the `faithful` column blank for review.

```bash
uv run python -m evals.run_eval --top-k 5
uv run python -m evals.run_eval --top-k 8
```

The second run prints a comparison against `evals/results_top5.csv`. Keep that
file in UTF-8 CSV format when editing it in a spreadsheet.

## Run the offline tests

```bash
uv run pytest
```

The tests use local samples and fake service responses. They cover calculations,
chunking, retrieval, citation checks, the chat interface and evaluation scoring.

## Project notes

- [Week 1 brief](docs/week1_brief.md)
- [Week 2 brief and reference answers](docs/week2_brief.md)
- [Project plan and design iterations](docs/plan.md)
- [Architecture diagram](docs/architecture.md)
- [Calculation guide](docs/calculations.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)
