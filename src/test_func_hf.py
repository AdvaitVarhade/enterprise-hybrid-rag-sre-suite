import sys
from langchain_huggingface import HuggingFaceEmbeddings

def test_func():
    print("Inside function: Initializing embeddings...")
    sys.stdout.flush()
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    print("Inside function: Done!")
    sys.stdout.flush()

if __name__ == "__main__":
    print("Main: calling func")
    sys.stdout.flush()
    test_func()
