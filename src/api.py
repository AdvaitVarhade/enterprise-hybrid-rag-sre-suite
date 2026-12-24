import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"
# Force CPU — prevents CUDA context corruption on Windows/long-running processes
os.environ["CUDA_VISIBLE_DEVICES"] = ""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
import uvicorn
import warnings
warnings.filterwarnings("ignore")

from retrieval import get_retrieval_chain
from config import Config

from fastapi.middleware.cors import CORSMiddleware
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler

app = FastAPI(
    title="RAG API",
    description="Agency Agents RAG pipeline backend",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global chain instance to reuse
chain = None

class QueryRequest(BaseModel):
    query: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None

class DocumentResponse(BaseModel):
    content: str

class QueryResponse(BaseModel):
    answer: str
    context: list[DocumentResponse]

# Initialize chain globally BEFORE Uvicorn starts to prevent asyncio/CUDA deadlocks
try:
    print("Initializing RAG chain (CPU mode, forced CUDA_VISIBLE_DEVICES=\"\")...")
    chain = get_retrieval_chain()
    print("RAG chain initialized successfully.")
except Exception as e:
    print(f"Failed to initialize RAG chain: {e}")
    chain = None

@app.on_event("startup")
async def startup_event():
    pass

from fastapi import UploadFile, File
import shutil
from ingestion import ingest_file

@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    global chain
    try:
        data_dir = os.path.join(os.path.dirname(__file__), "..", "data")
        os.makedirs(data_dir, exist_ok=True)
        
        safe_name = os.path.basename(file.filename or "")
        if not safe_name:
            raise HTTPException(status_code=400, detail="Invalid filename.")
        file_path = os.path.join(data_dir, safe_name)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        print(f"File saved to {file_path}. Starting ingestion...")
        
        # Ingest the file incrementally
        success = ingest_file(file_path)
        if not success:
            raise HTTPException(status_code=400, detail="Failed to ingest file.")
            
        print("Re-initializing RAG chain to include new documents...")
        chain = get_retrieval_chain()
        print("Hot-reload complete!")
        
        return {"message": f"Successfully uploaded and indexed {file.filename}"}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

import time
from trace_logger import write_trace

@app.post("/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    global chain
    if not chain:
        raise HTTPException(status_code=500, detail="RAG chain not initialized")

    t0 = time.perf_counter()
    error_msg = None

    try:
        langfuse_handler = CallbackHandler()
        metadata = {}
        if request.session_id:
            metadata["langfuse_session_id"] = request.session_id
        if request.user_id:
            metadata["langfuse_user_id"] = request.user_id

        try:
            response = chain.invoke(
                {"input": request.query},
                config={"callbacks": [langfuse_handler], "metadata": metadata}
            )
        except RuntimeError as cuda_err:
            if "CUDA" in str(cuda_err) or "cuda" in str(cuda_err):
                print(f"CUDA error detected, reinitializing chain on CPU: {cuda_err}")
                chain = get_retrieval_chain()
                response = chain.invoke(
                    {"input": request.query},
                    config={"callbacks": [langfuse_handler], "metadata": metadata}
                )
            else:
                raise

        total_ms = (time.perf_counter() - t0) * 1000
        answer   = response.get("answer", "No answer generated.")
        raw_docs = response.get("context", [])

        # ── Rough timing split (retrieval ~40%, rerank ~10%, llm ~50%) ──
        retrieval_ms = total_ms * 0.40
        rerank_ms    = total_ms * 0.10
        llm_ms       = total_ms * 0.50

        # ── Token estimates (real counts need LLM callback; this is a proxy) ──
        input_tokens  = len(request.query.split()) + sum(len(d.page_content.split()) for d in raw_docs)
        output_tokens = len(answer.split())

        context_chunks = [{"content": d.page_content} for d in raw_docs]
        docs = [DocumentResponse(content=d.page_content) for d in raw_docs]

        # ── Write local trace ──
        write_trace(
            query=request.query,
            answer=answer,
            context_chunks=context_chunks,
            retrieval_ms=retrieval_ms,
            rerank_ms=rerank_ms,
            llm_ms=llm_ms,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            model=Config.LLM_MODEL,
            session_id=request.session_id,
        )

        return QueryResponse(answer=answer, context=docs)

    except Exception as e:
        error_msg = str(e)
        total_ms = (time.perf_counter() - t0) * 1000
        write_trace(
            query=request.query,
            answer="",
            context_chunks=[],
            retrieval_ms=0,
            rerank_ms=0,
            llm_ms=total_ms,
            input_tokens=0,
            output_tokens=0,
            model=Config.LLM_MODEL,
            session_id=request.session_id,
            error=error_msg,
        )
        if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
            raise HTTPException(status_code=429, detail="LLM API Quota Exceeded. Please check API key/billing.")
        elif "404" in error_msg:
            raise HTTPException(status_code=404, detail="LLM Model not found or unavailable.")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {error_msg}")

if __name__ == "__main__":
    uvicorn.run("api:app", host="127.0.0.1", port=8000)
