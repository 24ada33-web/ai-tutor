import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.append(r"C:\Users\MUGUNTHAN M\.gemini\antigravity-ide\scratch\ai-tutor\backend")

import requests
import sqlite3

OLLAMA_URL = "http://127.0.0.1:11434"

def get_ollama_model() -> str:
    try:
        res = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        if res.status_code == 200:
            models = [m.get("name") for m in res.json().get("models", [])]
            for name in ["llama3:latest", "llama3", "llama3:8b", "gemma3:1b", "gemma2:2b", "gemma2", "mistral"]:
                if name in models:
                    return name
            return models[0]
    except Exception:
        pass
    return "llama3"

# Connect directly to database
db_path = r"C:\Users\MUGUNTHAN M\.gemini\antigravity-ide\scratch\ai-tutor\backend\tutor.db"
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get latest session
cursor.execute("SELECT id, title FROM sessions ORDER BY id DESC LIMIT 1")
sess = cursor.fetchone()
if not sess:
    print("No sessions found in database.")
    sys.exit()

session_id = sess["id"]
print(f"Debugging latest session_id: {session_id} ('{sess['title']}')")

# Get history
cursor.execute("SELECT sender, content FROM chat_messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
history = [dict(r) for r in cursor.fetchall()]
print(f"Chat History count: {len(history)}")

history_chat = []
# Exclude the very last student message that we are going to submit now
for h in history[-6:-1]:
    role = "user" if h["sender"] == "student" else "assistant"
    history_chat.append({"role": role, "content": h["content"]})

system_instruction = (
    "You are EduVerse AI, an advanced tutoring assistant. "
    "Teach the student using the 'Direct Explanation' pedagogical approach."
)

formatted_context = "\n[STUDY NOTES CONTEXT]\nNo document selected.\n[END CONTEXT]\n"
user_content = f"{formatted_context}\nStudent Query: hi"
messages = [{"role": "system", "content": system_instruction}] + history_chat + [{"role": "user", "content": user_content}]

model_to_use = get_ollama_model()
print(f"Sending chat request to Ollama using model '{model_to_use}'...")
print(f"Payload messages: {messages}")

try:
    response = requests.post(
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": model_to_use,
            "messages": messages,
            "stream": False
        },
        timeout=30
    )
    print(f"Status Code: {response.status_code}")
    if response.status_code != 200:
        print(f"Response: {response.text}")
    else:
        print("Success! Reply:", response.json().get("message", {}).get("content", ""))
except Exception as e:
    print(f"Exception: {e}")
conn.close()
