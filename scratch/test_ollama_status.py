import requests
import json

try:
    print("Testing connection to http://127.0.0.1:11434...")
    res = requests.get("http://127.0.0.1:11434", timeout=5)
    print(f"Status Code: {res.status_code}")
    print(f"Response: {res.text}")
    
    print("\nFetching available tags (models)...")
    tags_res = requests.get("http://127.0.0.1:11434/api/tags", timeout=5)
    print("Tags found:")
    print(json.dumps(tags_res.json(), indent=2))
except Exception as e:
    print(f"\nConnection failed: {e}")
