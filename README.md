# 🚀 Enterprise Hybrid RAG & Production SRE Observability Suite

An end-to-end, local-first **Hybrid Retrieval-Augmented Generation (RAG)** platform equipped with a ChatGPT/Claude/Gemini-style web interface, incremental document ingestion, and a production-grade **SRE Monitoring & Observability Dashboard** built with Streamlit & Plotly.

---

## 🌟 Key Features

### 🧠 Core Hybrid RAG Pipeline
- **Hybrid Retrieval**: Combines **ChromaDB** (Dense Vector Embeddings) with **BM25** (Sparse Keyword Search) via `EnsembleRetriever` for maximum retrieval recall.
- **Cross-Encoder Re-Ranking**: Uses `ms-marco-MiniLM-L-6-v2` re-ranker to accurately score and prioritize candidate passages.
- **Dynamic Ingestion & Hot Reload**: Users can upload new documents (`.md`, `.pdf`, `.txt`) directly via the web interface. The system updates the vector index on the fly without server restarts.
- **CPU-Hardened Execution**: Forced CPU execution for local embedding models & re-rankers, guaranteeing 100% stability against Windows PyTorch CUDA driver crashes.

### 🎨 Modern Web Interface (`Next.js` + `TailwindCSS`)
- **ChatGPT / Claude / Gemini UX**: Clean dark-mode app shell with fixed viewport navigation and zero unwanted scrollbars.
- **Interactive Citations**: Staggered slide-in citation source chips with instant hover/click context preview.
- **Floating Input Container**: Centered bottom prompt bar supporting `Shift+Enter` multi-line input.

### 📊 Production SRE Observability Dashboard (`Streamlit` + `Plotly`)
- **⚡ Latency Percentiles**: Real-time tracking of P50 & P95 latencies over time, alongside stacked waterfall charts breaking down time spent across **Dense/Sparse Retrieval**, **Cross-Encoder Re-Ranking**, and **LLM Generation**.
- **💰 Cost & Token Accounting**: Dollar cost estimates and input/output token tracking per request.
- **🎯 Quality Guardrails**: Offline **Ragas** metrics evaluation (Faithfulness, Answer Relevancy, Context Precision, Context Recall) with historical trend graphs benchmarked against a `0.85` CI/CD quality gate.
- **🔥 Reliability Tracking**: Real-time error rate tracking vs. a `5.0%` SLO target.
- **🔍 Deep-Dive Trace Inspector**: Interactive table allowing engineers to inspect individual queries, latency waterfalls, token counts, and raw retrieved chunks.

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User Prompt]) --> UI[Next.js Chat UI]
    UI -->|POST /query| API[FastAPI Server]
    
    subgraph RAG Pipeline
        API --> Dense[ChromaDB Vector Store]
        API --> Sparse[BM25 Keyword Index]
        Dense --> Ensemble[Ensemble Retriever]
        Sparse --> Ensemble
        Ensemble --> Reranker[Cross-Encoder Re-Ranker]
        Reranker --> LLM[LLM Generator via Groq / Llama3]
    end

    subgraph Dynamic Ingestion
        UI -->|POST /upload| API
        API --> Ingest[Ingestion Engine]
        Ingest --> ChromaDB
        Ingest --> BM25
    end

    subgraph Observability Engine
        API -->|Append Trace JSONL| LogFile[traces/traces.jsonl]
        Eval[src/evaluate.py Ragas Eval] -->|Append History JSONL| EvalFile[reports/evaluation_history.jsonl]
        LogFile --> Dashboard[Streamlit SRE Dashboard]
        EvalFile --> Dashboard
    end
```

---

## 📦 Project Structure

```
├── dashboard/
│   └── app.py              # Streamlit SRE & Observability Dashboard
├── frontend/               # Next.js Chat Web Application
│   ├── src/
│   │   ├── app/            # Main Page & Styles
│   │   └── components/     # UI Components (Citations, Input, Sidebar)
│   └── package.json
├── src/
│   ├── api.py              # FastAPI Web Backend & Trace Logging Hooks
│   ├── retrieval.py        # Hybrid Retriever & Re-ranker Chain
│   ├── ingestion.py        # Document Loader & Chunking Pipeline
│   ├── evaluate.py         # Offline Ragas Metric Evaluator
│   └── trace_logger.py     # High-performance JSONL Telemetry Logger
├── reports/                # Ragas Evaluation Reports & Historical Logs
├── traces/                 # Request Traces Storage
├── run.bat                 # One-Click Windows Launcher Script
├── start_all.bat           # Alias Launcher Script
└── README.md
```

---

## ⚡ Quick Start

### 1. Prerequisites
- **Python 3.10+**
- **Node.js 18+** & `npm`

### 2. Environment Setup
Clone the repository and copy the `.env.example` template:
```bash
cp .env.example .env
```
Open `.env` and configure your API keys:
```ini
GROQ_API_KEY="your_groq_api_key"
GOOGLE_API_KEY="your_google_api_key"  # Optional
```

### 3. Install Dependencies

**Python Backend & Dashboard:**
```bash
pip install -r requirements.txt
```

**Next.js Frontend:**
```bash
cd frontend
npm install
cd ..
```

---

## 🚀 Running the Application

### Option 1: One-Click Launcher (Windows)
Double-click `run.bat` or run:
```cmd
.\run.bat
```
This launches the FastAPI Backend, Next.js UI, and Streamlit Dashboard in separate terminal windows automatically.

### Option 2: Manual Start
Run each service in separate terminals:

1. **Start Backend Server**:
   ```bash
   python src/api.py
   ```
2. **Start Chat UI**:
   ```bash
   cd frontend && npm run dev
   ```
3. **Start SRE Dashboard**:
   ```bash
   python -m streamlit run dashboard/app.py --server.port 8501
   ```

---

## 🔗 Port Mappings

| Service | URL | Description |
| :--- | :--- | :--- |
| **Chat Web UI** | `http://localhost:3000` | User Chat Interface |
| **FastAPI Backend** | `http://localhost:8000` | RAG API & Telemetry Endpoint |
| **SRE Dashboard** | `http://localhost:8501` | Observability & Telemetry Metrics |

---

## 🎯 Running Ragas Evaluations

To run offline quality evaluations against test datasets and update the SRE Quality Dashboard:
```bash
python src/evaluate.py
```

---

## 📜 License
MIT License. Free for open source and enterprise use.
