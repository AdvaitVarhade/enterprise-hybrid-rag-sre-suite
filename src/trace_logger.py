"""
trace_logger.py — Local trace sink for the RAG pipeline.

Writes one JSON-lines record per request to traces/traces.jsonl.
Each record captures timing, token usage, quality signals, and raw
context so the Streamlit dashboard can reconstruct the full picture.
"""

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

TRACE_DIR = Path(__file__).parent.parent / "traces"
TRACE_FILE = TRACE_DIR / "traces.jsonl"


def _ensure_dir():
    TRACE_DIR.mkdir(exist_ok=True)


def write_trace(
    *,
    query: str,
    answer: str,
    context_chunks: list[dict],          # [{content, score?}]
    retrieval_ms: float,
    rerank_ms: float,
    llm_ms: float,
    input_tokens: int,
    output_tokens: int,
    model: str = "llama3-8b-8192",
    session_id: Optional[str] = None,
    error: Optional[str] = None,
    ragas: Optional[dict] = None,        # {faithfulness, answer_relevancy, …}
):
    """Append one trace record to traces/traces.jsonl."""
    _ensure_dir()

    total_ms = retrieval_ms + rerank_ms + llm_ms

    # Cost estimate — Groq llama3-8b pricing (free tier, approx public pricing)
    # ~$0.05 / 1M input tokens, ~$0.08 / 1M output tokens
    cost_usd = (input_tokens * 0.05 + output_tokens * 0.08) / 1_000_000

    # Citation coverage: did the answer quote any retrieved text?
    citation_covered = any(
        chunk.get("content", "")[:40].strip().lower() in answer.lower()
        for chunk in context_chunks
    ) if context_chunks else False

    # Refusal detection: model said it doesn't know
    refusal_phrases = ["i don't know", "not mentioned", "no information", "cannot find", "not provided"]
    is_refusal = any(p in answer.lower() for p in refusal_phrases)

    record = {
        "trace_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id or "",
        "query": query,
        "answer": answer,
        "context_chunks": context_chunks,
        "timings": {
            "retrieval_ms": round(retrieval_ms, 2),
            "rerank_ms": round(rerank_ms, 2),
            "llm_ms": round(llm_ms, 2),
            "total_ms": round(total_ms, 2),
        },
        "tokens": {
            "input": input_tokens,
            "output": output_tokens,
            "total": input_tokens + output_tokens,
        },
        "cost_usd": round(cost_usd, 8),
        "model": model,
        "quality": {
            "citation_covered": citation_covered,
            "is_refusal": is_refusal,
        },
        "ragas": ragas or {},
        "error": error,
    }

    with open(TRACE_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")

    return record
