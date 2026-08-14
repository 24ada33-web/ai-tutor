import requests
OLLAMA_URL = "http://127.0.0.1:11434"

try:
    print("Sending test chat request to Ollama...")
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": "llama3:latest",
            "messages": [
                {"role": "user", "content": "hello"}
            ],
            "stream": False
        },
        timeout=15
    )
    print(f"Status code: {response.status_code}")
    print(f"Response: {response.text[:300]}")
except Exception as e:
    print(f"Error connecting to Ollama chat API: {e}")
