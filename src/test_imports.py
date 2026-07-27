import sys

print("Importing langchain_chroma...")
sys.stdout.flush()
from langchain_chroma import Chroma

print("Importing langchain_huggingface...")
sys.stdout.flush()
from langchain_huggingface import HuggingFaceEmbeddings

print("Importing langchain_google_genai...")
sys.stdout.flush()
from langchain_google_genai import ChatGoogleGenerativeAI

print("Importing langchain_core...")
sys.stdout.flush()
from langchain_core.prompts import PromptTemplate

print("Importing langchain_classic...")
sys.stdout.flush()
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain

print("Done!")
sys.stdout.flush()
