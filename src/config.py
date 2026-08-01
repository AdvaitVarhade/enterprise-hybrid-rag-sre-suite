import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    # LLM Settings
    @classmethod
    def get_groq_api_key(cls):
        return os.getenv("GROQ_API_KEY") or "gsk_placeholder_for_ci_build"
        
    LLM_MODEL = "llama-3.3-70b-versatile"
    
    # Embedding Settings
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Vector Store Settings
    CHROMA_PERSIST_DIRECTORY = "./chroma_db"
    
    # Chunking Settings
    CHUNK_SIZE = 800
    CHUNK_OVERLAP = 100
    
    # Tracing (Langfuse)
    LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY")
    LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY")
    LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    
    # Prompt Settings
    PROMPT_FILE_PATH = os.path.join(os.path.dirname(__file__), "prompts", "v1.json")
