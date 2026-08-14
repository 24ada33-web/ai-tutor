import subprocess
import os
import time

print("Stopping any hung Ollama processes...")
subprocess.run("taskkill /f /im ollama.exe", shell=True)
subprocess.run("taskkill /f /im \"ollama app.exe\"", shell=True)

time.sleep(2)

print("\nStarting Ollama service fresh...")
local_appdata = os.environ.get("LOCALAPPDATA", r"C:\Users\MUGUNTHAN M\AppData\Local")
ollama_path = os.path.join(local_appdata, "Programs", "Ollama", "ollama.exe")

try:
    if os.path.exists(ollama_path):
        print(f"Launching: {ollama_path}")
        subprocess.Popen([ollama_path, "serve"], creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        print("Launching default command 'ollama serve'...")
        subprocess.Popen(["ollama", "serve"], creationflags=subprocess.CREATE_NEW_CONSOLE)
        
    print("\nOllama has been restarted successfully. Waiting 5 seconds to warm up...")
    time.sleep(5)
    
    # Test connection
    import requests
    res = requests.get("http://127.0.0.1:11434", timeout=3)
    print(f"Connection test status: {res.status_code} ({res.text})")
except Exception as e:
    print(f"Error launching Ollama: {e}")
