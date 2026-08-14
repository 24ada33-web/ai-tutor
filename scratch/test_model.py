import requests
OLLAMA_URL = "http://127.0.0.1:11434"

def get_ollama_model() -> str:
    try:
        res = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        if res.status_code == 200:
            models = [m.get("name") for m in res.json().get("models", [])]
            print(f"Local Ollama models: {models}")
            if not models:
                return "llama3"
            for name in ["llama3:latest", "llama3", "llama3:8b", "gemma3:1b", "gemma2:2b", "gemma2", "mistral"]:
                if name in models:
                    return name
            for m in models:
                if "llama" in m.lower():
                    return m
            return models[0]
    except Exception as e:
        print(f"Connection Exception: {e}")
    return "llama3"

print(f"Selected model: {get_ollama_model()}")
