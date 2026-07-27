import sys
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
sys.stdout.flush()

from sentence_transformers import SentenceTransformer
print("Loading model...")
sys.stdout.flush()
model = SentenceTransformer("all-MiniLM-L6-v2")

print("Encoding string...")
sys.stdout.flush()
try:
    embedding = model.encode("This is a test string to see if inference crashes!")
    print(f"Success! Embedding size: {len(embedding)}")
    sys.stdout.flush()
except Exception as e:
    print(f"Error encoding: {e}")
    sys.stdout.flush()
    sys.exit(1)

print("Done!")
sys.stdout.flush()
