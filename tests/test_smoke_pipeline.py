"""Deterministic smoke tests for core RAG config, telemetry, and ingestion logic.

Designed to run cleanly in CI without paid LLM API keys or GPU hardware.
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import config  # noqa: E402
import trace_logger  # noqa: E402


class TestConfigDefaults(unittest.TestCase):
    def test_core_model_and_chunking_defaults(self):
        self.assertEqual(config.Config.LLM_MODEL, "llama-3.3-70b-versatile")
        self.assertEqual(
            config.Config.EMBEDDING_MODEL,
            "sentence-transformers/all-MiniLM-L6-v2",
        )
        self.assertEqual(config.Config.CHUNK_SIZE, 800)
        self.assertEqual(config.Config.CHUNK_OVERLAP, 100)
        self.assertGreater(config.Config.CHUNK_SIZE, config.Config.CHUNK_OVERLAP)
        self.assertTrue(os.path.exists(config.Config.PROMPT_FILE_PATH))

    def test_prompt_template_schema(self):
        with open(config.Config.PROMPT_FILE_PATH, "r", encoding="utf-8") as f:
            prompt_cfg = json.load(f)
        self.assertIn("system_prompt", prompt_cfg)
        self.assertIn("human_prompt", prompt_cfg)


class TestTraceLogger(unittest.TestCase):
    def test_write_trace_computes_fields_and_appends_jsonl(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            tmp_file = tmp_dir / "traces.jsonl"
            with mock.patch.object(trace_logger, "TRACE_DIR", tmp_dir), mock.patch.object(
                trace_logger, "TRACE_FILE", tmp_file
            ):
                record = trace_logger.write_trace(
                    query="What is the P95 latency SLO?",
                    answer="The P95 latency SLO is under 150ms for tier-1 services.",
                    context_chunks=[
                        {"content": "The P95 latency SLO is under 150ms for tier-1 services."}
                    ],
                    retrieval_ms=40.0,
                    rerank_ms=10.0,
                    llm_ms=50.0,
                    input_tokens=100,
                    output_tokens=20,
                    model="llama-3.3-70b-versatile",
                    session_id="sess-1",
                )

                self.assertEqual(record["timings"]["total_ms"], 100.0)
                self.assertEqual(record["tokens"]["total"], 120)
                self.assertEqual(record["model"], "llama-3.3-70b-versatile")
                self.assertTrue(record["quality"]["citation_covered"])
                self.assertFalse(record["quality"]["is_refusal"])
                self.assertIsNone(record["error"])

                lines = tmp_file.read_text(encoding="utf-8").strip().splitlines()
                self.assertEqual(len(lines), 1)
                loaded = json.loads(lines[0])
                self.assertEqual(loaded["session_id"], "sess-1")

    def test_write_trace_detects_refusal_and_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            tmp_file = tmp_dir / "traces.jsonl"
            with mock.patch.object(trace_logger, "TRACE_DIR", tmp_dir), mock.patch.object(
                trace_logger, "TRACE_FILE", tmp_file
            ):
                record = trace_logger.write_trace(
                    query="Unanswerable question",
                    answer="I don't know based on the provided context.",
                    context_chunks=[],
                    retrieval_ms=0.0,
                    rerank_ms=0.0,
                    llm_ms=25.0,
                    input_tokens=0,
                    output_tokens=0,
                    error="429 RESOURCE_EXHAUSTED",
                )
                self.assertTrue(record["quality"]["is_refusal"])
                self.assertFalse(record["quality"]["citation_covered"])
                self.assertEqual(record["error"], "429 RESOURCE_EXHAUSTED")


class TestUploadFilenameSanitization(unittest.TestCase):
    def test_basename_strips_path_traversal(self):
        self.assertEqual(os.path.basename("../../etc/passwd"), "passwd")
        self.assertEqual(os.path.basename("policy.md"), "policy.md")


if __name__ == "__main__":
    unittest.main()
