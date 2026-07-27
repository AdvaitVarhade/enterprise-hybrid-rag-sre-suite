import torch
torch.cuda.init() # FORCE CUDA INIT ON MAIN THREAD BEFORE LANGCHAIN SPAWNS THREADS
import sentence_transformers
import warnings
warnings.filterwarnings("ignore")
import os
from retrieval import get_retrieval_chain
from config import Config

def run_query(query: str, chain, callbacks):
    print(f"Running query: '{query}'")
    
    try:
        print("Invoking chain...")
        response = chain.invoke(
            {"input": query},
            config={"callbacks": callbacks}
        )
        print("\n=== Answer ===")
        print(response.get('answer', 'No answer generated.'))
        print("==============\n")
        
        # Display Context Retrieved
        print("=== Context Retrieved ===")
        for i, doc in enumerate(response.get('context', [])):
            print(f"Chunk {i+1}: {doc.page_content[:150]}...")
        print("=========================\n")
        
    except Exception as e:
        print(f"Error during retrieval: {e}")
        # Log to docs/ERROR_LOG.md if file exists or create it
        log_error(str(e))

def log_error(error_msg: str):
    error_log_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "docs", "ERROR_LOG.md")
    os.makedirs(os.path.dirname(error_log_path), exist_ok=True)
    with open(error_log_path, "a", encoding="utf-8") as f:
        f.write(f"\n- **Error**: {error_msg}\n")
    print(f"Error logged to {error_log_path}")

if __name__ == "__main__":
    import time
    queries = [
        "What is the SLO for latency for tier-1 services?",
        "What should the P95 latency be for tier-2 services?",
        "How many availability zones should services be deployed across?"
    ]
    
    callbacks = []
    print("Initializing retrieval chain once...")
    chain = get_retrieval_chain()
    
    for q in queries:
        run_query(q, chain, callbacks)
        print("Waiting 10 seconds to avoid rate limits...")
        time.sleep(10)
