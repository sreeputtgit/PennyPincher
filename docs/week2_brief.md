# PennyPincher: week 2 build brief

Dec 13, 2026 · @sree putturi

This is my plan for the week 2 project, written for Codex in VS Code. Week 2 adds a chat to PennyPincher that answers questions from my contracts, invoice lines and POs, and shows where each answer came from.

## What I'm building this week

**My one-liner:** PennyPincher helps me, as a FinOps analyst at month-end close, answer "why does this PO or invoice look wrong?" from my vendor contracts, finance policy, invoice lines and PO records, in a chat tab of the app, with 90% faithfulness and answers in under 10 seconds.

Week 1 shows *where* the numbers don't match. Week 2 adds an **Ask PennyPincher** tab that explains *why*, using the documents behind the numbers. Every answer cites the files or invoice lines it used.

The chat handles two kinds of question:

| Kind | Example | How it answers |
| --- | --- | --- |
| Text question | "Should we pay Northgate's August invoice?" | Searches my documents, then answers only from the pieces it found, with citations |
| Number question | "What was CC41010's forecast vs actuals in July?" | Uses the week 1 pandas functions, then the AI writes the answer in a sentence |
| Number question | "Line up Tidemark's PO 4500010023 forecast and actuals by month for 2026." | The week 1 pandas functions add up the forecast rows for that PO by month and the invoice lines by posting month. Then the AI writes it up: €300,000 forecast (€50,000 a month, Feb to Jul) against €340,569.65 invoiced. Tidemark bills in arrears, so each month's work posts the following month, and the €68,400 and €72,150 lines in Jul and Aug are over the plan. |
| Number and text question | "Did we reclass more than forecast in April?" | pandas compares April's reclass lines (GL 690100, 690200, 690300) with April's forecast project share. Then a document search explains the gap: yes, €822,839 against €605,591. The extra €217,248 is March's reclass for Commerce (CC42010), posted late as "LATE RECLASS MAR26", and the close policy (section 3) explains it. August matched the forecast exactly, at €475,788.50. |

If the documents don't cover a question, it says "I couldn't find this in my documents" instead of guessing. I care more about that than about a clever answer.

**What I'm saving for later weeks:**

- The month-end agent that flags problems and drafts nudges to PO owners (week 3)
- Running on a local model (week 4)
- Full evals and tracing with Langfuse (week 5). This week I only need a simple 15-question test.
- PII masking and approval steps (week 6)

## How I'd like us to work together

Same rules as week 1, plus two for this week.

1. Before you write code for a step, tell me your plan in a few lines (which files, which functions, which tests) and wait for my OK.
2. Go one small step at a time, small enough that I can read the change and follow it.
3. **Explain each new RAG idea in plain words the first time we use it** (chunk, embedding, vector store, top-k, retriever). I found the lectures hard to follow, so I learn best by seeing it in my own code.
4. Keep the document loading, search and answering code in `pennypincher/`, separate from the Streamlit screen code in `app.py`.
5. Add tests as we go, and run them before telling me a step is done.
6. Check with me before adding a library, deleting files, or pushing anything to GitHub.
7. Don't change anything in `data/sample/` or `data/contracts/`.
8. **Keep API keys out of the code.** Read them from a `.env` file that is listed in `.gitignore`.

## Tools and folder setup

| Job | Tool | Why |
| --- | --- | --- |
| Chat model | OpenRouter (`llama-index-llms-openrouter`), key in `OPENROUTER_API_KEY` | I already have access. Free models (names ending in `:free`) allow 50 requests a day, or 1,000 a day once $10 of credits has been bought. |
| Embeddings | `Pinecone's built-in` llama-text-embed-v2 (1024 dimensions, cosine), set on the index, `so my code sends plain text` | Pinecone's setup screen defaults to built-in embedding, and the Starter plan includes 10M embedding tokens a month. No big local install, and no second key. OpenRouter embeddings need paid credits. |
| RAG pipeline | LlamaIndex | It's the framework in my 6-week plan, and the handout allows any framework |
| Vector store | Pinecone Starter, index pennypincher: field chunk\_text with built-in dense embedding (cosine) and English full-text search. Python SDK 10 or later, documents API (index.documents.upsert and index.documents.search). | Also in my plan, and I already have an account. Full-text search gives me keyword plus meaning (hybrid) search for exact names and invoice numbers. Check the Pinecone full-text search guide for the exact search syntax. |
| App, data, tests | Streamlit, pandas, pytest, uv | Same as week 1 |

We'll pick the exact OpenRouter chat model together on day 1. LlamaIndex stays for splitting the contracts and calling OpenRouter; Pinecone's own SDK does the storing and searching. If Pinecone setup gets in the way, a local vector store is an acceptable fallback, but I'd like to try Pinecone first.

New files I have in mind. Tell me if you'd suggest something better.

```text
data/contracts/            # my 9 mock contracts and the close policy, don't edit
pennypincher/
  documents.py             # turn contracts, invoice lines and POs into documents with metadata
  index.py                 # chunk, embed and store in Pinecone; load the index again
  ask.py                   # route the question, retrieve, answer with citations
evals/
  questions.csv            # my 15 test questions and expected sources
  run_eval.py              # runs them and writes a results table
tests/
  test_documents.py
  test_ask.py              # uses a fake retriever, so no API calls in tests
docs/
  week2_brief.md           # this page
.env                       # OPENROUTER_API_KEY, PINECONE_API_KEY (never committed)
```

## My documents

The chat searches three sources. Each piece keeps metadata (source file, section, PO number, cost center, month) so answers can cite it.

| Source | Count | What one piece is | Chunking |
| --- | --- | --- | --- |
| Contracts and policy in `data/contracts/` | 9 Markdown files, about 3,200 words | One section of a contract (split on `##` headings) | Split by section, then by size if a section is long. I'll compare two sizes. |
| Invoice and journal lines from `Actuals_FY2026.xlsx` | 1,044 lines | One line: its CoDoc\_Line\_Text, plus vendor, reference, PO, period and amount as metadata | No splitting: each line is already short |
| PO records from `PO_Report_FY2026.xlsx` | 40 POs | One PO at its latest snapshot: description, vendor, owner, dates, amount, invoiced and remaining | No splitting |

The contract files are:

- SOWs: Quayside (D2C web replatform), Tidemark (integration services), Northgate (dashboard sprint), Kestrel (ML model development), Brightwell (data lake build)
- Order forms: Chartwell BI, Vaultline Data Platform
- Meridian contingent labour framework agreement
- Orvane month-end close policy

**Things to watch for in the invoice lines:** vendor names are spelled differently ("BRIGHTWELL ANALYTICS"), contractor names come in several formats ("STILTSKIN, RUMPEL APR-26", "CW R. Stiltskin 01/2026"), and about 10% of lines have a blank PO\_Number with the PO only in the text. Please read PO\_Number as text, as in week 1. Plain meaning-based search can miss exact names and numbers, which is why the index has full-text keyword search switched on too.

## RAG framework

The handout asks for 1 to 2 sentences per field. This is my first draft, and I'll update it once we've picked models and seen the test results.

| Field | My answer |
| --- | --- |
| Use case | A FinOps analyst asks why a PO, invoice or monthly variance looks wrong during month-end close, in the Ask PennyPincher tab of my Streamlit app. |
| Corpus | 9 mock contracts and a close policy (Markdown, English), 1,044 SAP-style invoice and journal lines, and 40 PO records. I own all of it as mock data; the contracts are the source of truth for terms. |
| Ingestion and cleaning | Python loaders read the Markdown files and the Excel workbooks. I drop the mock-document banner, keep the text, and store vendor, PO, cost center, month and amount as metadata. |
| Ingestion and freshness | A rebuild command re-indexes everything on demand. At work this would run after each monthly PO report refresh. |
| Chunking and embedding | Contracts split by section heading, with a size limit; I'll compare two limits. Invoice lines and POs stay whole. Pinecone's built-in llama-text-embed-v2 for all three sources, because it comes with the index and needs no extra setup. |
| Retrieve | Pinecone, dense (meaning-based) search, top-k of 5, with a metadata filter by source when the question clearly points at one. Hybrid: meaning search plus Pinecone's full-text keyword search, for exact names and invoice numbers. |
| Answer | An OpenRouter chat model, low temperature, told to answer only from the retrieved pieces, cite each one, and say "I couldn't find this in my documents" when they don't cover it. |
| Success measure | 90% faithfulness (answers only use what was retrieved), the right source in the top 5 for at least 12 of 15 questions, both unanswerable questions refused, and under 10 seconds per answer. |

## How I'll know it works

I checked these answers against my data ahead of time. Please put them in `evals/questions.csv`. For each one, `run_eval.py` should record whether the expected source was in the top 5 retrieved pieces, the answer, and the citations. I'll mark faithfulness by hand (yes or no) for this week.

| # | Question | Right answer | Expected sources |
| --- | --- | --- | --- |
| 1 | Why does Quayside's PO 4500010021 still have €85K left? | The September invoice never arrived, so it was accrued in September and re-accrued at every close through December | Quayside SOW section 4; RE-ACCR lines; close policy section 2 |
| 2 | Is Tidemark allowed to bill €68,400 for June? | No. The SOW caps billing at €50,000 a month, and no change request was approved | Tidemark SOW section 3; invoice 007-2026061 |
| 3 | Should we pay Northgate's €6,240 invoice from August? | No. The fixed price includes expenses, and no invoices are accepted after the 30 June end date | Northgate SOW sections 3 and 4; invoice 003-2026081 |
| 4 | Was any Kestrel invoice posted twice? | Yes. 002-2026071 (€30,402.59) posted twice in July with different text | Kestrel SOW section 4; the two July lines |
| 5 | Is Bigbad Wolf in the forecast? | No. Meridian contractor on PO 4500010016, billing since September with no forecast rows, which the framework requires | Meridian framework sections 1 and 2; Bigbad Wolf invoice lines |
| 6 | Is Tweedle Dum's PO running out? | Yes. PO 4500010005 is €170K; €11.8K was left at 30 November and it was over by December | PO record 4500010005; close policy section 4 |
| 7 | Was Brightwell's May accrual reversed? | No. There's no reversal in June, so May is counted twice | Brightwell accrual lines; close policy section 2 |
| 8 | Why is Commerce's run cost high in March and low in April? | The March reclass was posted late, on 30 April, as LATE RECLASS MAR26 | LATE RECLASS lines on CC42010; close policy section 3 |
| 9 | Why does Chartwell show €12,000 in April and nothing in May? | It's billed quarterly in advance against a €4,000 monthly forecast. That's a timing difference, not overspend | Chartwell order form sections 2 and 3 |
| 10 | Why is there a €400K accrual for Vaultline in February? | The annual licence is forecast in February and invoiced in March, so it's accrued and reversed. That's expected | Vaultline order form section 2; Vaultline accrual lines |
| 11 | Tinker Tailor has two Meridian lines in January. Is that a duplicate? | No. The second line (MR2601-8551A) is a timesheet correction, which the framework allows | Meridian framework section 3; the two January lines |
| 12 | Which invoices are for Rumpel Stiltskin? | 12 StaffBridge lines on PO 4500010001, €163,863.63 in total, with the name in several formats | Rumpel Stiltskin invoice lines; PO record 4500010001 |
| 13 | What was CC41010's forecast vs actuals in July 2026? | €325,300.00 forecast vs €356,256.32 actuals (gross, from the week 1 functions) | The week 1 variance functions, not document search |
| 14 | What is Rumpel Stiltskin's hourly rate? | Not in my documents. It should say so, not guess | None: should refuse |
| 15 | How much did we spend on AWS in 2026? | Not in my documents. It should say so | None: should refuse |

**Chunking comparison:** run the same 15 questions with two contract chunk size limits (for example small and large) and compare how often the expected contract section lands in the top 5. That table goes in my write-up.

## The order I'd like to build in

It's due Sunday 20 Dec. Each step should end with something I can run and screenshot for my write-up.

1. **Mon 14 Dec, setup:** I create an OpenRouter API key and a Pinecone index (built-in embedding and full-text search), and put both keys in `.env`. You add the libraries (after my OK), and a tiny script that writes one test record to Pinecone, searches for it, and asks the OpenRouter chat model one question, so we know all three parts work. We pick the chat model together.
2. **Tue 15 Dec, documents in:** `documents.py` turns the contracts, invoice lines and POs into documents with metadata, with tests. `index.py` chunks, embeds and stores them in Pinecone. I check the Pinecone console shows the vectors.
3. **Wed 16 Dec, the chat:** `ask.py` retrieves the top 5 pieces and answers with citations and the "I couldn't find this" rule. Number questions go to the week 1 functions. Then the Ask PennyPincher tab in `app.py` shows the answer with its sources underneath.
4. **Thu 17 Dec, test:** run the 15 questions, record the results, and run the chunk size comparison.
5. **Fri 18 Dec, fix:** look at each failure, decide if it's a search miss or an answer problem, and fix the worst ones. Rerun the questions that failed.
6. **Sat 19 Dec, hand-in:** README update, screenshots, Google Doc write-up, demo video, then GitHub (check with me before pushing).

If we fall behind, the hybrid keyword search and the chunk size comparison are the first things to cut, in that order.

## What I need to hand in

Due Sunday 20 Dec 2026, from the official week 2 handout.

- [ ] Google Doc write-up: project overview, datasets used, prompts, iterations I tried, and what I learned. It includes the RAG framework table and the 15-question results.
- [ ] Demo video, 5 minutes or less: what I built, how I used Codex, and a live run of a few questions
- [ ] Code on GitHub, shared in the course form

## AGENTS.md

I'll replace the week 1 text in `AGENTS.md` with this, so Codex sees it at the start of every session.

```markdown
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
```
