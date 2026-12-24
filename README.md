# Enterprise Hybrid RAG & SRE Observability Suite

![CI](https://github.com/AdvaitVarhade/enterprise-hybrid-rag-sre-suite/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

A local-first **Hybrid Retrieval-Augmented Generation (RAG)** service combining **ChromaDB** dense vector search, **BM25** lexical search, and **Cross-Encoder** re-ranking behind **FastAPI**, paired with a **Streamlit + Plotly SRE observability dashboard** and a **GitHub Actions CI/CD evaluation gate**.

---

## Architecture

```mermaid
flowchart TD
    User["User Prompt"] --> UI["Next.js Chat UI (:3000)"]
    UI -->|"POST /query"| API["FastAPI Gateway (:8000)"]
    UI -->|"POST /upload"| Ingest["Ingestion Engine (PyMuPDF / TextLoader)"]

    subgraph Retrieval["Two-Stage Hybrid Retrieval (CPU-Hardened)"]
        API --> Dense["ChromaDB Vector Store<br/>all-MiniLM-L6-v2 (k=10)"]
        API --> Sparse["BM25 Keyword Index<br/>chunks.pkl (k=10)"]
        Dense --> Ensemble["EnsembleRetriever<br/>weights=[0.5, 0.5]"]
        Sparse --> Ensemble
        Ensemble --> Reranker["CrossEncoderReranker<br/>ms-marco-MiniLM-L-6-v2 (top_n=5)"]
    end

    Reranker --> LLM["Groq OpenAI-Compatible REST<br/>llama-3.3-70b-versatile"]
    LLM --> API

    Ingest -->|"Incremental add_documents"| Dense
    Ingest -->|"Append & pickle"| Sparse

    subgraph Observability["SRE Telemetry & CI/CD Gates"]
        API -->|"Append JSONL"| Traces["traces/traces.jsonl"]
        Eval["src/evaluate.py<br/>Ragas Harness"] -->|"Append History"| Reports["reports/evaluation_history.jsonl"]
        Traces --> Dash["Streamlit SRE Dashboard (:8501)"]
        Reports --> Dash
        CI["GitHub Actions CI<br/>Smoke Gate + Ragas >= 0.85"] --> Eval
    end
```

---

## Design Decisions & Tradeoffs

| Decision | Choice in Code | Tradeoff & Rationale |
| :--- | :--- | :--- |
| **Hybrid Retrieval** | `EnsembleRetriever` merging `BM25Retriever(k=10)` + `Chroma(k=10)` at `[0.5, 0.5]` (`src/retrieval.py`) | Dense embeddings miss exact error codes, identifiers, and acronyms; BM25 misses synonyms and paraphrases. Combining both raises candidate recall before re-ranking. |
| **Two-Stage Re-Ranking** | `CrossEncoderReranker` (`cross-encoder/ms-marco-MiniLM-L-6-v2`, `top_n=5`) | Cross-encoders score `(query, chunk)` pairs jointly for higher precision than bi-encoders, at higher per-pair latency. Running on 20 merged candidates instead of the full corpus keeps CPU latency bounded. |
| **CPU-Hardened Local Models** | `CUDA_VISIBLE_DEVICES=""` + `TOKENIZERS_PARALLELISM="false"` (`src/api.py`, `src/ingestion.py`) | Avoids Windows PyTorch CUDA context corruption and gRPC deadlocks across FastAPI reloads; trades raw GPU throughput for deterministic stability on laptop/CI hardware. |
| **REST over gRPC for LLM** | `ChatOpenAI(..., base_url="https://api.groq.com/openai/v1")` (`src/retrieval.py`) | Uses Groq's OpenAI-compatible REST endpoint to eliminate gRPC initialization deadlocks on Windows alongside local PyTorch models. |
| **Split CI Gates** | Deterministic smoke job (`unittest` + `py_compile`) on every push/PR; live Ragas eval job via `workflow_dispatch` (`.github/workflows/ci.yml`) | Keeps PR checks fast, reproducible, and green with zero paid API secrets, while preserving the `faithfulness >= 0.85` gate when `GROQ_API_KEY` is configured. |

---

## Evaluation & Verification

This repository separates **deterministic CI checks** from **live LLM evaluation** so no unverified numbers are ever fabricated:

### 1. Deterministic CI Smoke Suite (No API Key Required)
Runs on every push and pull request in GitHub Actions (`.github/workflows/ci.yml`):
```bash
python -m py_compile src/config.py src/api.py src/retrieval.py src/ingestion.py src/evaluate.py src/trace_logger.py dashboard/app.py
python -m unittest discover -s tests -v
```
Validates `Config` defaults (`llama-3.3-70b-versatile`, `all-MiniLM-L6-v2`, `CHUNK_SIZE=800`, `CHUNK_OVERLAP=100`), prompt template JSON schema, `trace_logger.write_trace` JSONL serialization (latency sum, token totals, citation/refusal flags, error capture), and upload filename sanitization.

### 2. Full Live Ragas Eval Harness (Requires `GROQ_API_KEY`)
Evaluates the 2-query golden dataset in `src/evaluate.py` across **Faithfulness**, **Answer Relevancy**, **Context Precision**, and **Context Recall**, enforcing a CI gate at **`faithfulness >= 0.85`**:
```bash
python src/ingestion.py
python src/evaluate.py
```
Recorded baseline committed in `reports/evaluation_results.json` (on the 2-query synthetic corpus in `src/evaluate.py`):
| Metric | Committed Baseline | CI Gate |
| :--- | :--- | :--- |
| `faithfulness` | `1.0000` | `>= 0.85` |
| `answer_relevancy` | `0.8993` | Reported |
| `context_precision` | `1.0000` | Reported |
| `context_recall` | `1.0000` | Reported |

> **Note on sample size:** The built-in golden dataset in `src/evaluate.py` is intentionally minimal (2 technical-policy QA pairs) as a regression smoke harness; expand `load_golden_dataset()` before using these metrics for production ranking decisions.

---

## Quick Start

### 1. Environment Setup
```bash
git clone https://github.com/AdvaitVarhade/enterprise-hybrid-rag-sre-suite.git
cd enterprise-hybrid-rag-sre-suite
cp .env.example .env   # set GROQ_API_KEY (LANGFUSE_* optional)
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

### 3. Run Services
| Service | URL | Command |
| :--- | :--- | :--- |
| **FastAPI Backend** | `http://localhost:8000` | `python src/api.py` |
| **Next.js Chat UI** | `http://localhost:3000` | `cd frontend && npm run dev` |
| **Streamlit SRE Dashboard** | `http://localhost:8501` | `python -m streamlit run dashboard/app.py --server.port 8501` |

*(On Windows, `.\run.bat` launches all three services automatically.)*

### 4. Sample Query Request & Response Schema
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the SLO latency for tier-1 services?", "session_id": "demo-1"}'
```
```json
{
  "answer": "...",
  "context": [
    { "content": "..." }
  ]
}
```

---

## Engineering Limitations & Roadmap

1. **Per-stage latency split is a proxy:** `src/api.py` currently estimates `retrieval_ms`, `rerank_ms`, and `llm_ms` as fixed `40% / 10% / 50%` ratios of wall-clock `total_ms`. Adding explicit `time.perf_counter()` timers inside `retrieval.py` is the next observability upgrade.
2. **Token & cost accounting are estimates:** `input_tokens` and `output_tokens` use whitespace word counts (`len(text.split())`), and `trace_logger.py` applies static pricing constants (`$0.05` / `$0.08` per 1M tokens) rather than reading tokenizer usage metadata from the Groq API response.
3. **BM25 persistence uses `pickle`:** `chunks.pkl` is rebuilt linearly on upload via `pickle.load`/`pickle.dump`, which is fine for small/medium corpora but should move to a proper append-only store (e.g., SQLite FTS5) for concurrent multi-worker deployments.
4. **Expanded evaluation corpus:** Growing `load_golden_dataset()` beyond the current 2 synthetic QA pairs will make the `0.85` faithfulness gate statistically meaningful.

---

## Project Structure

```text
├── .github/workflows/ci.yml   # Split deterministic smoke gate + gated Ragas eval
├── dashboard/app.py           # Streamlit + Plotly SRE observability dashboard
├── frontend/                  # Next.js + TailwindCSS chat interface
├── reports/                   # Evaluation JSON & historical JSONL logs
├── src/
│   ├── api.py                 # FastAPI backend (/query, /upload) & trace hooks
│   ├── config.py              # Environment & model configuration
│   ├── evaluate.py            # Offline Ragas evaluator
│   ├── ingestion.py           # PyMuPDF / TextLoader chunking & dual-index writer
│   ├── retrieval.py           # Chroma + BM25 EnsembleRetriever + Cross-Encoder
│   └── trace_logger.py        # JSONL telemetry writer
├── tests/
│   └── test_smoke_pipeline.py # Deterministic unit tests (zero API key required)
└── requirements.txt
```

## License
MIT License.
