import json
import requests
import numpy as np
import database

OLLAMA_URL = "http://127.0.0.1:11434"

def init_vector_table():
    """Create the document_chunks table in the SQLite database if it doesn't exist."""
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS document_chunks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_id INTEGER NOT NULL,
        chunk_index INTEGER NOT NULL,
        content TEXT NOT NULL,
        embedding_json TEXT NOT NULL, -- JSON array of floats
        FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE
    )
    """)
    conn.commit()
    conn.close()

def get_embedding(text: str, model: str = "llama3") -> list[float]:
    """
    Fetch vector embedding from the local Ollama instance for a given text.
    Uses the specified model.
    """
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/embeddings",
            json={"model": model, "prompt": text},
            timeout=120
        )
        if response.status_code == 200:
            return response.json().get("embedding", [])
        else:
            # Fallback/Debug print if error
            print(f"Ollama embedding failed with status {response.status_code}: {response.text}")
            return []
    except Exception as e:
        print(f"Error connecting to Ollama embeddings API: {e}")
        return []

def store_document_chunks(material_id: int, chunks: list[str], model: str = "llama3") -> bool:
    """
    Generate embeddings for each chunk and save them to the SQLite database.
    """
    init_vector_table()
    conn = database.get_connection()
    cursor = conn.cursor()
    
    try:
        for idx, chunk in enumerate(chunks):
            embedding = get_embedding(chunk, model)
            if not embedding:
                # If embedding fails, generate a mock or skip (we need a warning but we should continue)
                # To prevent failing completely, we can store a zero vector, but we log a warning.
                print(f"Warning: could not generate embedding for chunk {idx}. Storing empty vector.")
                embedding = [0.0] * 4096 # default llama3 embedding size is 4096
                
            cursor.execute(
                "INSERT INTO document_chunks (material_id, chunk_index, content, embedding_json) VALUES (?, ?, ?, ?)",
                (material_id, idx, chunk, json.dumps(embedding))
            )
        conn.commit()
        return True
    except Exception as e:
        print(f"Error storing chunks: {e}")
        return False
    finally:
        conn.close()

def cosine_similarity(vec1, vec2):
    """Calculate the cosine similarity between two vectors."""
    a = np.array(vec1)
    b = np.array(vec2)
    dot_product = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot_product / (norm_a * norm_b))

def search_relevant_chunks(query: str, material_ids: list[int] = None, top_k: int = 4, model: str = "llama3") -> list[dict]:
    """
    Search the stored chunks for the most similar to the query.
    Optionally filter by a list of allowed material IDs.
    """
    init_vector_table()
    query_emb = get_embedding(query, model)
    if not query_emb or all(v == 0.0 for v in query_emb):
        # If we cannot fetch the query embedding, return basic keyword search or empty list
        print("Warning: query embedding could not be fetched. Falling back to keyword search.")
        return fallback_keyword_search(query, material_ids, top_k)
        
    conn = database.get_connection()
    cursor = conn.cursor()
    
    # Retrieve candidates
    if material_ids:
        placeholders = ",".join("?" for _ in material_ids)
        cursor.execute(
            f"SELECT id, material_id, content, embedding_json FROM document_chunks WHERE material_id IN ({placeholders})",
            material_ids
        )
    else:
        cursor.execute("SELECT id, material_id, content, embedding_json FROM document_chunks")
        
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        chunk_emb = json.loads(r["embedding_json"])
        sim = cosine_similarity(query_emb, chunk_emb)
        results.append({
            "id": r["id"],
            "material_id": r["material_id"],
            "content": r["content"],
            "similarity": sim
        })
        
    # Sort by similarity descending
    results.sort(key=lambda x: x["similarity"], reverse=True)
    return results[:top_k]

def fallback_keyword_search(query: str, material_ids: list[int] = None, top_k: int = 4) -> list[dict]:
    """Fallback simple keyword search in case local embedding service is down."""
    conn = database.get_connection()
    cursor = conn.cursor()
    
    query_words = [w.lower() for w in query.split() if len(w) > 3]
    if not query_words:
        # Default to select some chunks if query is empty
        query_words = ["*"]
        
    if material_ids:
        placeholders = ",".join("?" for _ in material_ids)
        cursor.execute(f"SELECT id, material_id, content FROM document_chunks WHERE material_id IN ({placeholders})", material_ids)
    else:
        cursor.execute("SELECT id, material_id, content FROM document_chunks")
        
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        content = r["content"].lower()
        score = sum(1 for w in query_words if w in content)
        results.append({
            "id": r["id"],
            "material_id": r["material_id"],
            "content": r["content"],
            "similarity": float(score) / len(query_words) if query_words else 0.0
        })
        
    results.sort(key=lambda x: x["similarity"], reverse=True)
    return results[:top_k]

def delete_material_chunks(material_id: int):
    """Remove chunks associated with a deleted material."""
    init_vector_table()
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM document_chunks WHERE material_id = ?", (material_id,))
    conn.commit()
    conn.close()
