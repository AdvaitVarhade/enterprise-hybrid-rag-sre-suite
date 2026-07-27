import sys

print("Importing langchain_classic...")
sys.stdout.flush()
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
print("langchain_classic imported successfully!")
sys.stdout.flush()

print("Importing langchain_huggingface...")
sys.stdout.flush()
from langchain_huggingface import HuggingFaceEmbeddings
print("langchain_huggingface imported successfully!")
sys.stdout.flush()

print("Importing langchain_chroma...")
sys.stdout.flush()
from langchain_chroma import Chroma
print("langchain_chroma imported successfully!")
sys.stdout.flush()

print("Done!")
sys.stdout.flush()
