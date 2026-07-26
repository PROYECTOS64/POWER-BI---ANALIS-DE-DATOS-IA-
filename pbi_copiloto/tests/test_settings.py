import os
import sys
import yaml
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def load_settings():
    settings_path = PROJECT_ROOT / "config" / "settings.yaml"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}

def test_settings_alignment():
    settings = load_settings()
    
    print("=== Settings Smoke Test ===")
    
    # 1. Check llm router cascade
    print("\n1. Testing LLM Router Cascade:")
    cascade = settings.get("llm", {}).get("cascade", [])
    if cascade:
        for c in cascade:
            provider = c.get("provider", "unknown")
            model = c.get("model", "unknown")
            credit_limit = c.get("credit_limit_usd", "N/A")
            print(f" - Provider: {provider}, Model: {model}, Credit Limit: {credit_limit}")
    else:
        print(" - ERROR: No cascade configuration found.")
        
    # 2. Check knowledge/chromadb paths
    print("\n2. Testing Knowledge / ChromaDB Paths:")
    chroma_db_path = settings.get("paths", {}).get("chroma_db", None)
    if chroma_db_path:
        print(f" - ChromaDB Path: {chroma_db_path}")
    else:
        print(" - ERROR: paths.chroma_db not found.")
        
    # 3. Check classifier intent settings
    print("\n3. Testing Classifier Intent Settings:")
    intent_settings = settings.get("intent", {})
    if intent_settings:
        rag_threshold = intent_settings.get("rag_confidence_threshold", "N/A")
        print(f" - RAG Confidence Threshold: {rag_threshold}")
        keywords = intent_settings.get("out_of_scope_keywords", {})
        if isinstance(keywords, dict):
            print(f" - Out of Scope Keywords loaded correctly as dictionary: {list(keywords.keys())}")
        else:
            print(" - ERROR: out_of_scope_keywords should be a dictionary.")
    else:
        print(" - ERROR: intent configuration not found.")
        
    print("\n=== Smoke Test Complete ===")
    
if __name__ == "__main__":
    test_settings_alignment()
