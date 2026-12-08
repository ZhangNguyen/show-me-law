<div align="center">

# LegalRAG

**Ask questions about Vietnamese law. Get answers backed by the exact Article, quoted word for word.**

[![Live demo](https://img.shields.io/badge/demo-live-2e9e5b)](https://show-me-law.khang-nguyenminh2k4.workers.dev)
[![CI](https://github.com/ZhangNguyen/show-me-law/actions/workflows/ci.yml/badge.svg)](https://github.com/ZhangNguyen/show-me-law/actions/workflows/ci.yml)
![Cloudflare Workers](https://img.shields.io/badge/Cloudflare-Workers-f38020?logo=cloudflare&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178c6?logo=typescript&logoColor=white)

[Live demo](https://show-me-law.khang-nguyenminh2k4.workers.dev) · [Evaluation](docs/EVALUATION.md) · [Research log](docs/research/RESULTS_LOG.md)

<img src="docs/img/demo.gif" alt="Demo: a question is answered with verified quotes, each labelled with its document and Article; clicking a quote opens the source document with the passage highlighted" width="100%">

<sub>Ask a question → the answer streams in with verified quotes → click a quote to open the source document with the passage highlighted.</sub>

</div>

> Prototype over 108 Vietnamese legal documents from 2026. Not legal advice. Document validity (in force / repealed) is only partly checked.

## What it is

LegalRAG is a retrieval-augmented question-answering system for Vietnamese legal documents. You ask in plain Vietnamese; it finds the relevant laws, decrees and decisions and writes a short answer backed by quotes. **Every quote is checked word for word against the source** and labelled with its document and Article (Điều) or section, and clicking it opens the original document with the passage highlighted. When the documents do not support an answer, it says so instead of guessing.

## Why it is needed

- **Legal answers are only useful with the exact source.** A lawyer, accountant or citizen needs to know *which* Article of *which* document says something, not a paraphrase.
- **General chatbots invent citations.** LLMs readily produce plausible but wrong Article numbers, or cite a document that has since been amended or replaced. In law, a confident wrong citation is worse than no answer.
- **Keyword search on legal portals returns documents, not answers.** A question that touches several documents still leaves the reader to dig through hundreds of Articles.
- **Plain RAG is not enough.** Chunking legal text by character count cuts across Articles, so the model sees fragments without knowing which Article they belong to. In our tests plain RAG reached citation F1 0.90 at the document level but only 0.62 at the document + Article level, against 0.95 for LegalRAG.

LegalRAG treats the structure of legal text (documents, Articles, and the links between them) as data, and lets code, not the model, decide what counts as a valid citation.

## Key results

On 65 self-written questions with reference answers (61 answerable, 4 outside the corpus):

| Metric | Result |
|---|---|
| Citation accuracy, document + Article (P / R / F1) | **0.93 / 0.97 / 0.95** |
| Correct document cited | 61/61 |
| Answer correct and complete (graded by hand against the reference) | 59/61, 0 wrong |
| Out-of-corpus questions correctly declined | 4/4 |
| Time to full answer, deployed (p50) | **2.6 s** (slowest 7.3 s) |
| Time to first words on screen, deployed (p50) | 2.0 s |

Latency: p50 2.6 s is from 10 questions on the current deployment (2026-12-05). The first-words figure and an earlier full-answer figure (p50 3.3 s / p95 5.1 s) come from a 40-question run, in which 3 of 40 were cut off by the free plan's CPU limit (see [limitations](#known-limitations)). Full evaluation: [`docs/EVALUATION.md`](docs/EVALUATION.md).

## Compared with a plain RAG baseline

Same 65 questions, same generator model (`openai/gpt-6-luna`), same embedding model (bge-m3).
The baseline uses fixed 1000-character chunks (200 overlap), dense top-12 retrieval and a single LLM call, with no keyword search, no document structure and no refusal gate.

| Metric | Plain RAG | LegalRAG |
|---|---|---|
| Citation P / R / F1, document + Article | 0.61 / 0.63 / 0.62 | **0.93 / 0.97 / 0.95** |
| Citation P / R / F1, document only | 0.90 / 0.90 / 0.90 | **1.00 / 1.00 / 1.00** |
| Per-question F1 wins (doc + Article) | 2 | **25** (34 ties) |
| Answer correct and complete (blind LLM judge) | 51/61 | **60/61** |
| Made-up answers on out-of-corpus questions | 2/4 | **0/4** |

In 6 questions the baseline LLM returned plain text instead of the requested JSON and lost its citations. Excluding the 4 of those that have reference answers, the gap remains: F1 0.67 vs 0.96.
The judge row uses a blind LLM judge for both systems, so it differs slightly from the hand-graded 59/61 above.
Report: [`docs/research/14_baseline_plain_rag.md`](docs/research/14_baseline_plain_rag.md).

## Architecture

<p align="center">
  <img src="docs/img/architecture.svg" alt="LegalRAG architecture: six-stage query path on one Cloudflare Worker (hybrid retrieval, build context with the document tree and cross-reference graph, refusal gate, generate with a parallel Jev classifier, verify quotes, validity notes from a relations graph), backed by Workers AI, Vectorize, D1 and OpenRouter, and fed by an offline Python ingest pipeline" width="100%">
</p>

1. **Hybrid retrieval.** The question is searched two ways at once: by meaning (bge-m3 embeddings in Vectorize) and by exact words (SQLite FTS5 full-text search). The two rankings are merged with Reciprocal Rank Fusion (RRF). A question that names a document number goes straight to that document.
2. **Build context.** Search hits are expanded to whole Articles using the document tree. Legal Articles often say "as provided in Article X", so for each long document up to 3 Articles linked through the cross-reference graph are added as well (short documents go in whole).
3. **Refusal gate.** Fixed rules, with no LLM call, decline the question when the retrieved documents cannot support an answer.
4. **Generate, with a classifier in parallel.** `openai/gpt-6-luna` writes the answer and lists the quotes it relies on. About 200 ms later, **Jev**, a small classification model on OpenRouter, is asked one yes/no question: *does answering need a document that was not retrieved?* If its score is ≥ 0.6, the first draft is held back and a second, wider search starts at once. If Jev fails or takes over 3 s, it is ignored.
5. **Verify quotes.** Code keeps only quotes that appear word for word in the context, and labels each one with its document and Article from the document tree, never from the model. If no quote survives, the second search runs (unless Jev already started it); a draft that was already streaming is replaced.
6. **Validity notes.** For documents named in the question or cited in the answer, the relations graph is checked for other documents that repeal, replace or amend them. Matches are shown with the original wording.

**The document tree** is the backbone. At ingest, each `.docx` is split into its Articles, and every searchable passage keeps a pointer to its document and Article. Search finds passages; the tree turns them into whole Articles for context and tells the verifier which Article a quote belongs to.

**The two graphs** are plain edge tables in D1, extracted at ingest time: a cross-reference graph (Article → Article it cites, within a document) and a relations graph (document → document it repeals, replaces or amends). No separate graph database is needed.

## Engineering decisions

- **Code, not the model, owns citations.** The model only proposes quotes; anything not found verbatim is dropped, and the label comes from the document tree. This is what removes made-up citations.
- **A document tree, not just path-tagged chunks.** Passages are still tagged with their document and Article for search and for the prompt, but tags alone do not let you fetch the whole Article, follow a cross-reference, or check which Article a quote really came from. The tree does all three.
- **Follow the law's own links.** Legal text is full of internal references and amendments. Storing them as graph edges lets retrieval pull in the Article a provision depends on, and lets the answer warn when a cited document has been changed.
- **Speculative second search.** Jev predicts a retrieval miss while the first answer is still being written (AUC 0.857 vs 0.708 for the previous signal), so the wider search starts early instead of after the draft fails. On two blind held-out sets of 100 questions, the answers were identical to the run without Jev, and estimated p95 latency fell from 5.91 to 5.02 s and from 6.70 to 5.15 s (offline latency model, not measured on the deployment).
- **Hybrid search tuned for Vietnamese.** Vietnamese words span several syllables, so the FTS5 index stores syllable pairs as well as single syllables. On 553 questions, first-pass searches with enough context rose from 472 to 482, close to a Python BM25 reference (485).
- **Rule-based refusal gate.** Refusing costs no LLM call and is deterministic, which makes it easy to test.
- **Serverless on Cloudflare.** Workers, D1, Vectorize and Workers AI: no separate vector database or GPU server. Abuse limits: daily LLM spend cap, 30 questions per IP per day, Turnstile.
- **Research before code.** Methods were chosen through structured comparisons and pre-registered blind tests: 14 reports in [`docs/research/`](docs/research/) (in Vietnamese) and a full log in [`RESULTS_LOG.md`](docs/research/RESULTS_LOG.md).

## Tech stack

| Part | Used |
|---|---|
| Backend | Cloudflare Workers, TypeScript |
| Data | D1 (SQLite, FTS5), Vectorize |
| Models | bge-m3 (Workers AI); GPT-6 Luna and Jev (OpenRouter) |
| Frontend | Plain HTML/CSS/JS, answers streamed with server-sent events |
| Ingest | Python, run locally |

## Known limitations

- **Evaluation is small and partly in-sample.** The 40 dev questions were used to tune the system; the 25-question set is easier (one source per question). No confidence intervals.
- **Answers were graded by Claude** (hand grading and a blind LLM judge), with no human reviewer.
- **On the free Workers plan, 3 of 40 questions hit the CPU limit.** Counting those as zero, citation F1 is 0.90. Stable operation needs Workers Paid.
- **Validity is only partly handled.** Warnings rely on repeal/replace/amend notes written inside the 108 documents, so the system never claims a document is still in force. The extraction rules are right 55/60 times on an agent-labelled sample.
- **Citations stop at Article level.** Clause numbers are inferred from where the quote sits; points (điểm a, b, …) are not modelled, and cross-references resolve to the Article.
- A verbatim quote does not guarantee correct reasoning. Not tested beyond 108 documents.
