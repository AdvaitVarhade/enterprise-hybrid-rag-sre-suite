import os
# IMPORT HUGGINGFACE/PYTORCH FIRST to avoid gRPC deadlock on Windows
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

from config import Config

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

def get_retrieval_chain():
    print("  -> Initializing Embeddings (CPU)...")
    embeddings = HuggingFaceEmbeddings(
        model_name=Config.EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"device": "cpu", "batch_size": 32}
    )
    
    print("  -> Initializing Chroma DB...")
    persist_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chroma_db")
    vector_store = Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings
    )
    
    print("  -> Initializing BM25 Retriever...")
    import pickle
    chunks_path = os.path.join(persist_dir, "chunks.pkl")
    if not os.path.exists(chunks_path):
        print("  -> chunks.pkl not found! Automatically running ingestion...")
        from ingestion import ingest_documents
        ingest_documents()

    with open(chunks_path, "rb") as f:
        docs = pickle.load(f)
    from langchain_community.retrievers import BM25Retriever
    bm25_retriever = BM25Retriever.from_documents(docs)
    bm25_retriever.k = 10
    
    print("  -> Initializing Ensemble (Hybrid) Retriever...")
    from langchain_classic.retrievers import EnsembleRetriever
    chroma_retriever = vector_store.as_retriever(search_kwargs={"k": 10})
    ensemble_retriever = EnsembleRetriever(
        retrievers=[bm25_retriever, chroma_retriever],
        weights=[0.5, 0.5]
    )

    print("  -> Initializing Cross-Encoder Re-Ranker...")
    from langchain_community.cross_encoders import HuggingFaceCrossEncoder
    from langchain_classic.retrievers.document_compressors import CrossEncoderReranker
    from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever
    
    cross_encoder_model = HuggingFaceCrossEncoder(
        model_name="cross-encoder/ms-marco-MiniLM-L-6-v2",
        model_kwargs={"device": "cpu"}
    )
    reranker = CrossEncoderReranker(model=cross_encoder_model, top_n=5)
    
    retriever = ContextualCompressionRetriever(
        base_compressor=reranker,
        base_retriever=ensemble_retriever
    )
    
    print("  -> Initializing LLM (via REST to avoid gRPC deadlock)...")
    groq_key = os.environ.get("GROQ_API_KEY") or Config.GROQ_API_KEY or "gsk_placeholder_for_ci_build"
    llm = ChatOpenAI(
        model=Config.LLM_MODEL,
        temperature=0,
        api_key=groq_key,
        base_url="https://api.groq.com/openai/v1",
        max_retries=5
    )
    
    # Define Prompt with Citation Enforcement
    import json
    from langchain_core.prompts import ChatPromptTemplate
    with open(Config.PROMPT_FILE_PATH, "r") as f:
        prompt_config = json.load(f)
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", prompt_config["system_prompt"]),
        ("human", prompt_config["human_prompt"])
    ])
    
    # Create Pure LCEL Chain
    retrieval_chain = (
        {"context": retriever | format_docs, "input": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    
    # Wrap in a custom dictionary return to match the old chain's output format
    def invoke_wrapper(inputs, config=None):
        from langfuse import get_client
        langfuse = get_client()
        query = inputs["input"]
        
        # Start a root observation to group retriever and retrieval_chain
        with langfuse.start_as_current_observation(as_type="span", name="RAG_Query") as root_span:
            # Fetch docs for the context array
            docs = retriever.invoke(query, config=config)
            # Get answer
            answer = retrieval_chain.invoke(query, config=config)
            return {"answer": answer, "context": docs}
        
    class LCELWrapper:
        def invoke(self, inputs, config=None):
            return invoke_wrapper(inputs, config)
            
    return LCELWrapper()
