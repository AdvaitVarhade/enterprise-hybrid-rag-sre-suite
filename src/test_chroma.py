import sys
import os
import warnings
warnings.filterwarnings("ignore")

print("Importing langchain_huggingface...")
sys.stdout.flush()
from langchain_huggingface import HuggingFaceEmbeddings

print("Importing langchain_chroma...")
sys.stdout.flush()
from langchain_chroma import Chroma

print("Initializing embeddings...")
sys.stdout.flush()
embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

print("Initializing Chroma...")
sys.stdout.flush()
persist_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")
vector_store = Chroma(
    persist_directory=persist_dir,
    embedding_function=embeddings
)

print("Retrieving from Chroma...")
sys.stdout.flush()
try:
    retriever = vector_store.as_retriever(search_kwargs={"k": 5})
    docs = retriever.invoke("What is the SLO for latency for tier-1 services?")
    print(f"Success! Retrieved {len(docs)} docs.")
    sys.stdout.flush()
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)

print("Done!")
sys.stdout.flush()
