# Comprehensive Project Blueprint: Production-Grade Observable & Evaluated RAG System

This document outlines the detailed architecture, phase-by-phase implementation plan, tech stack, and evaluation guidelines for building an enterprise-ready **Retrieval-Augmented Generation (RAG) System with Real-Time Observability and Continuous Integration (CI) Evaluation Gating**.

---

## 1. Executive Summary & Core Objectives

The goal of this project is to bridge the gap between a simple proof-of-concept RAG demo and a production-grade AI engineering system. Standard RAG implementations often suffer from hallucination, poor precision, untracked latencies, and silent degradation.

By combining foundational RAG architecture with advanced retrieval techniques, comprehensive tracing, operational metrics, and automated CI quality gates, this project demonstrates full-lifecycle AI software engineering.

### Key Deliverables
* **Production Retrieval Pipeline:** Hybrid search (BM25 + Vector) with Cross-Encoder re-ranking and strict citation enforcement.
* **Observability & Tracing Infrastructure:** End-to-end request tracing, P50/P95 latency monitoring, cost-per-request tracking, and operational dashboards.
* **Automated Offline Evaluation & CI/CD Gating:** Golden dataset curation, Ragas-based faithfulness evaluation, and automated build failure triggers on PR submission.

---

## 2. Target Technology Stack

| Component | Selected Technologies | Primary Purpose |
| :--- | :--- | :--- |
| **Orchestration** | LangChain / LangGraph | Managing retrieval, re-ranking, and prompt execution graphs |
| **Vector Store** | ChromaDB / Qdrant | Storing document embeddings and performing semantic similarity search |
| **Lexical Search** | BM25 (Rank-BM25 / Elasticsearch) | Keyword-level sparse retrieval |
| **Re-Ranker** | Cohere Reranker / Sentence-Transformers (`ms-marco-MiniLM-L-6-v2`) | Rescoring retrieved context pairs |
| **LLM Provider** | OpenAI API / Fireworks AI / Anthropic | Text generation and grounded reasoning |
| **Evaluation Framework** | Ragas | Measuring faithfulness, answer relevance, and context precision |
| **Observability & Tracing** | LangFuse (Self-Hosted via Docker) / LangSmith | Open-source tracing, latency breakdown, and cost tracking |
| **CI/CD Pipeline** | GitHub Actions | Automated evaluation gating on PR submission |

---

## 3. Implementation Plan by Phases

```
+-----------------------------------------------------------------------------------+
| PHASE 1: Baseline RAG & Tracing Foundation                                        |
|  - Document Ingestion & Chunking (500-800 tokens, 100 overlap)                    |
|  - Embeddings & Vector Store Setup (ChromaDB / Qdrant)                            |
|  - Basic Retrieval & Citation Pipeline                                            |
|  - Open-Source Tracing Setup (LangFuse)                                           |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| PHASE 2: Production Precision & Architectural Guardrails                          |
|  - Hybrid Retrieval (BM25 + Dense Semantic Search)                                |
|  - Cross-Encoder Re-Ranking                                                       |
|  - Strict Citation Enforcement & Refusal Guardrails                               |
|  - Prompt Versioning & Config-based Architecture                                  |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| PHASE 3: Observability, SRE Metrics & Live Dashboards                             |
|  - P50 / P95 Latency Percentile Tracking                                          |
|  - Cost per Request & Token Usage Accounting                                      |
|  - Citation Coverage & Failure Rate Monitoring                                    |
|  - Anomaly Root-Cause Analysis Dashboard                                          |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
| PHASE 4: Offline Evaluation & Continuous Integration Gating                       |
|  - Curating Golden Dataset (50-200 verified QA Pairs)                              |
|  - Automated Ragas Offline Evaluation Script                                       |
|  - GitHub Actions CI Integration                                                  |
|  - Quality Threshold Gate (Automatic Build Failure on Regression)                 |
+-----------------------------------------------------------------------------------+
```

---

### Phase 1: Baseline RAG & Tracing Foundation

#### 1. Document Ingestion & Chunking Strategy
* **Corpus Selection:** Select a domain-specific corpus (e.g., technical documentation, legal contracts, medical guidelines, or research papers).
* **Chunking Parameters:**
  * **Chunk Size:** 500 – 800 tokens.
  * **Chunk Overlap:** ~100 tokens.
  * **Rationale:** Overlap prevents cutting crucial context or entities at the chunk boundary.

#### 2. Vector Store & Indexing
* Generate embeddings using a standardized model (e.g., `text-embedding-3-small` or `bge-large-en-v1.5`).
* Persist vectors and metadata (document name, page number, paragraph ID) into **ChromaDB** or **Qdrant**.

#### 3. Core Retrieval Pipeline
* Implement a standard top-$k$ semantic retrieval pipeline ($k = 10$).
* Format prompt templates to pass retrieved context along with user questions.
* Instruct the LLM to output explicit paragraph-level citations in the generated response.

#### 4. Baseline Request Tracing Setup
* Integrate **LangFuse** (self-hosted via Docker or Cloud).
* Wrap retrieval chains to log:
  * Input user query.
  * Retrieved document chunks with vector similarity scores.
  * Final prompt sent to the LLM.
  * Output generation and exact prompt/completion token counts.

---

### Phase 2: Production Precision & Architectural Guardrails

#### 1. Hybrid Search Architecture
* Implement dual retrieval logic:
  * **Dense Search:** Vector store similarity search for semantic intent.
  * **Sparse Search:** BM25 algorithm for keyword matching (e.g., exact part numbers, rare jargon, names).
* Combine dense and sparse results using Reciprocal Rank Fusion (RRF).

#### 2. Cross-Encoder Re-Ranking
* Pass the top 20 candidate chunks from hybrid retrieval through a Cross-Encoder model (`sentence-transformers/ms-marco-MiniLM-L-6-v2` or Cohere Rerank API).
* Re-rank and select the top 3–5 highest-scoring chunks to populate the final context window.

#### 3. Citation Enforcement & Strict Grounding
* Update the system prompt with strict refusal instructions:
  * *Rules:* "If the provided context does not contain sufficient factual evidence to answer the question, explicitly respond with: 'I cannot answer this based on the retrieved information.'"
  * *Constraint:* Prohibit external knowledge leakage or ungrounded assumptions.

#### 4. Prompt Engineering as Code
* Externalize all system prompts, retrieval parameters, and temperature configurations into versioned configuration files (`prompts/v1.json` or `config.yaml`).
* Track prompt changes in Git alongside code commits.

---

### Phase 3: Observability, SRE Metrics & Live Dashboards

#### 1. SRE-Grade Performance Monitoring
Instead of tracking simple average latency (which masks outlier bottlenecks), track percentile distribution metrics:
* **P50 Latency:** Median response time.
* **P95 Latency:** Worst-case latency experienced by 95% of users.
* Break down overall response time into pipeline components:
  * Dense/Sparse Retrieval Time
  * Re-Ranking Time
  * LLM Time-to-First-Token (TTFT) and Total Generation Time

#### 2. Financial & Usage Tracking
* Compute cost per request dynamically based on token pricing (input vs. output tokens).
* Track daily aggregate spend and flag high-cost queries.

#### 3. System Quality Metrics
* **Citation Coverage:** Percentage of generated claims tied to explicit context citations.
* **System Failure Rate:** Frequency of unhandled execution errors, timeout failures, or hallucination guardrail triggers.

#### 4. Observability Dashboard & Root-Cause Analysis
* Configure dashboard widgets in LangFuse/LangSmith for real-time visualization.
* Enable rapid root-cause diagnosis for performance or quality regressions (e.g., identifying whether a dropped answer quality was caused by retrieval failure or LLM reasoning degradation).

---

### Phase 4: Offline Evaluation & Continuous Integration Gating

#### 1. Golden Evaluation Dataset
* Curate a human-verified test dataset containing **50 to 200 question-answer pairs**.
* Structure each entry with:
  * `question`: The input prompt.
  * `ground_truth`: The manually verified correct answer.
  * `expected_citations`: Metadata identifiers of required source documents.

#### 2. Automated Offline Evaluation Script
* Build an evaluation runner using **Ragas**.
* **Key Metrics Evaluated:**
  * **Faithfulness:** Verifies that claims made in the answer are derived *strictly* from the retrieved chunks.
  * **Answer Relevance:** Evaluates how well the generated answer addresses the prompt.
  * **Context Precision & Recall:** Assesses whether the retrieval step fetched all and only relevant chunks.

#### 3. GitHub Actions CI/CD Pipeline
* Configure `.github/workflows/eval.yml` to trigger on every Pull Request (PR) against `main`.
* **Workflow Steps:**
  1. Spin up the test environment and dependencies.
  2. Execute the offline evaluation script against the Golden Dataset.
  3. Extract average faithfulness and accuracy scores.
  4. Compare scores against pre-defined quality thresholds (e.g., `Faithfulness >= 0.85`).
  5. **Gate Execution:** If quality metrics drop below the defined threshold, fail the CI build and block PR merging.

---

## 4. Verification Checklist & Success Criteria

| Phase | Milestone / Verification Item | Status |
| :---: | :--- | :---: |
| **Phase 1** | Document ingestion splits corpus into 500-800 token chunks with 100 token overlap. | [ ] |
| **Phase 1** | ChromaDB/Qdrant vector store returns relevant context for test queries. | [ ] |
| **Phase 1** | Open-source tracing (LangFuse) captures end-to-end request inputs/outputs. | [ ] |
| **Phase 2** | Hybrid search (BM25 + Vector) returns precise lexical and semantic results. | [ ] |
| **Phase 2** | Cross-Encoder re-ranks candidate chunks, raising precision for top-5 chunks. | [ ] |
| **Phase 2** | System explicitly declines to answer when context is missing (refusal guardrail). | [ ] |
| **Phase 2** | Prompts stored in version-controlled configuration files in Git. | [ ] |
| **Phase 3** | P50 and P95 latency percentiles measured and plotted on a dashboard. | [ ] |
| **Phase 3** | Cost per request and token count automatically logged for every query. | [ ] |
| **Phase 3** | Citation coverage percentage and system error rates tracked over time. | [ ] |
| **Phase 4** | Golden dataset curated with 50-200 manually verified QA pairs. | [ ] |
| **Phase 4** | Offline script computes Ragas Faithfulness, Context Precision, and Relevance scores. | [ ] |
| **Phase 4** | GitHub Actions workflow automatically triggers evaluation on PR submission. | [ ] |
| **Phase 4** | CI build fails and blocks PR merge if Faithfulness drops below threshold. | [ ] |
