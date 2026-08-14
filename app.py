import uvicorn
import socket
import webbrowser
import threading
import time

def find_free_port(start_port=8000):
    """Scan and find the first available local port starting from start_port."""
    port = start_port
    while port < 9000:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                port += 1
    return start_port

def open_browser(port):
    """Wait for server to start, then open web browser directly to login page."""
    time.sleep(1.5) # Short delay to let uvicorn initialize
    url = f"http://127.0.0.1:{port}/login.html"
    print(f"\n[Launcher] Opening browser to: {url}\n")
    webbrowser.open(url)

if __name__ == "__main__":
    print("--------------------------------------------------")
    print("[System] Starting local AI Tutoring System...")
    print("--------------------------------------------------")
    
    port = find_free_port(8000)
    print(f"[System] Using local port: {port}")
    
    # Run browser trigger in a background thread
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()
    
    # Start the single-process Uvicorn server hosting both backend API and static frontend
    uvicorn.run("backend.main:app", host="127.0.0.1", port=port, reload=True)
