import warnings
warnings.filterwarnings("ignore")
import os
import glob
import pickle
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["CUDA_VISIBLE_DEVICES"] = ""

from langchain_community.document_loaders import TextLoader, PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from config import Config

def get_loader(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.pdf':
        return PyMuPDFLoader(file_path)
    elif ext in ['.txt', '.md']:
        return TextLoader(file_path, encoding='utf-8')
    else:
        raise ValueError(f"Unsupported file extension: {ext}")

def ingest_file(file_path: str):
    """Incrementally ingest a single file into the existing Chroma and BM25 stores."""
    print(f"Loading document: {file_path}")
    loader = get_loader(file_path)
    documents = loader.load()
    
    if not documents:
        print("No content found to ingest.")
        return False
        
    print(f"Splitting {len(documents)} document(s)...")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=Config.CHUNK_SIZE,
        chunk_overlap=Config.CHUNK_OVERLAP
    )
    docs = text_splitter.split_documents(documents)
    print(f"Split into {len(docs)} chunks.")
    
    persist_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")
    os.makedirs(persist_dir, exist_ok=True)
    
    # 1. Update BM25 chunks
    chunks_path = os.path.join(persist_dir, "chunks.pkl")
    existing_chunks = []
    if os.path.exists(chunks_path):
        try:
            with open(chunks_path, "rb") as f:
                existing_chunks = pickle.load(f)
        except EOFError:
            pass
            
    existing_chunks.extend(docs)
    print(f"Saving {len(existing_chunks)} total chunks to {chunks_path} for BM25...")
    with open(chunks_path, "wb") as f:
        pickle.dump(existing_chunks, f)
        
    # 2. Update Chroma DB
    print(f"Initializing embedding model: {Config.EMBEDDING_MODEL} (CPU)...")
    embeddings = HuggingFaceEmbeddings(
        model_name=Config.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"device": "cpu", "batch_size": 32}
    )
    
    print("Adding documents to Chroma...")
    vector_store = Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings
    )
    vector_store.add_documents(docs)
    
    print("Ingestion complete!")
    return True

def ingest_documents():
    """Bulk ingestion for data/ directory."""
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    if not os.path.exists(data_dir):
        os.makedirs(data_dir, exist_ok=True)

    files = []
    files.extend(glob.glob(os.path.join(data_dir, "**/*.md"), recursive=True))
    files.extend(glob.glob(os.path.join(data_dir, "**/*.txt"), recursive=True))
    files.extend(glob.glob(os.path.join(data_dir, "**/*.pdf"), recursive=True))
    
    if not files:
        print(f"No documents found in {data_dir}. Generating sample corpus...")
        from sample_data_generator import generate_sample_corpus
        generate_sample_corpus(data_dir)
        files.extend(glob.glob(os.path.join(data_dir, "**/*.md"), recursive=True))

    for f in files:
        ingest_file(f)

if __name__ == "__main__":
    ingest_documents()
