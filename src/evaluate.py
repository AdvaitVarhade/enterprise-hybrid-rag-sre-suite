import os
os.environ["TOKENIZERS_PARALLELISM"] = "false"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
import sys
from unittest.mock import MagicMock
sys.modules['langchain_community.chat_models.vertexai'] = MagicMock()

import json
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall,
)
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings

from retrieval import get_retrieval_chain

def load_golden_dataset():
    # A tiny mock golden dataset based on the generated technical corpus
    return [
        {
            "question": "What is the SLO latency for tier-1 services?",
            "ground_truth": "The SLO for latency is P95 < 150ms for tier-1 services."
        },
        {
            "question": "How should database failover be configured?",
            "ground_truth": "Database failover must be automated with a Recovery Time Objective (RTO) of less than 2 minutes and a Recovery Point Objective (RPO) of zero data loss for synchronous replicas."
        }
    ]

def evaluate_pipeline():
    print("Initializing RAG chain for evaluation...")
    chain = get_retrieval_chain()
    
    golden_data = load_golden_dataset()
    
    questions = []
    answers = []
    contexts = []
    ground_truths = []
    
    print(f"Generating answers for {len(golden_data)} golden queries...")
    for item in golden_data:
        question = item["question"]
        print(f"  Query: {question}")
        
        # Invoke chain
        response = chain.invoke({"input": question})
        
        answer = response["answer"]
        context_docs = [doc.page_content for doc in response["context"]]
        
        questions.append(question)
        answers.append(answer)
        contexts.append(context_docs)
        ground_truths.append(item["ground_truth"])
    
    data = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths
    }
    
    dataset = Dataset.from_dict(data)
    
    print("Running RAGAS evaluation...")
    
    # Use cheaper model for evaluation if desired, but we stick with the standard
    eval_api_key = os.environ.get("GROQ_API_KEY") or getattr(Config, "GROQ_API_KEY", None) or "gsk_placeholder_for_ci_build"
    eval_llm = ChatOpenAI(model="llama-3.3-70b-versatile", base_url="https://api.groq.com/openai/v1", api_key=eval_api_key)
    eval_embeddings = HuggingFaceEmbeddings(
        model_name="all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"device": "cpu", "batch_size": 32}
    )
    
    result = evaluate(
        dataset,
        metrics=[
            faithfulness,
            answer_relevancy,
            context_precision,
            context_recall,
        ],
        llm=eval_llm,
        embeddings=eval_embeddings,
    )
    
    print("Evaluation Results:")
    print(result)
    
    # Output to a file for CI/CD
    os.makedirs("reports", exist_ok=True)
    with open("reports/evaluation_results.json", "w") as f:
        # Convert EvaluationResult object to dictionary
        scores_dict = {}
        for metric_name in ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]:
            try:
                scores_dict[metric_name] = float(result[metric_name])
            except Exception as e:
                print(f"Warning extracting {metric_name}: {e}")
                scores_dict[metric_name] = 0.0
            
        json.dump(scores_dict, f, indent=4)
        
    # Append to history for the dashboard trend chart
    from datetime import datetime
    import pytz
    scores_dict["timestamp"] = datetime.now(pytz.utc).isoformat()
    with open("reports/evaluation_history.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(scores_dict) + "\n")

if __name__ == "__main__":
    evaluate_pipeline()
