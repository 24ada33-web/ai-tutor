import sys
import os
import json
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import shutil
import time
import requests
import psutil
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Header, status
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

import database
import auth
import document_processor
import vector_store
import quiz_generator

app = FastAPI(title="AI Tutoring System API")
OLLAMA_URL = "http://127.0.0.1:11434"

def get_ollama_model() -> str:
    """
    Dynamically scan local Ollama tags and select the available model.
    Prioritizes llama3 family, otherwise falls back to any available model.
    """
    try:
        res = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        if res.status_code == 200:
            models = [m.get("name") for m in res.json().get("models", [])]
            if not models:
                return "llama3"
            
            # Match priority list
            for name in ["llama3:latest", "llama3", "llama3:8b", "gemma3:1b", "gemma2:2b", "gemma2", "mistral"]:
                if name in models:
                    return name
            
            # Check loose match
            for m in models:
                if "llama" in m.lower():
                    return m
            
            # Return first available
            return models[0]
    except Exception:
        pass
    return "llama3"

# Enable CORS for local cross-origin frontend testing (supports file:// and localhost)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Initialize database tables on server start
database.init_db()
vector_store.init_vector_table()

# Dependency: Get active user from authorization header
def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication token"
        )
    token = authorization.split(" ")[1]
    user = auth.verify_session(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid token"
        )
    return user

# Dependency: Get active teacher
def get_current_teacher(user: dict = Depends(get_current_user)):
    if user["role"] != "teacher":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access restricted to teachers only"
        )
    return user

# Pydantic Schemas
class LoginRequest(BaseModel):
    username: str
    password: str

class SignupRequest(BaseModel):
    username: str
    password: str
    role: str

class ChatRequest(BaseModel):
    message: str
    pedagogical_mode: str = "Direct Explanation"
    model: str = None

class SessionCreate(BaseModel):
    title: str
    pedagogical_mode: str = "Direct Explanation"

class QuizSubmit(BaseModel):
    answers: list[int] # Indices of student choices


# =====================================================================
# 1. Authentication Endpoints
# =====================================================================

@app.post("/api/signup")
def signup(data: SignupRequest):
    user_id = auth.register_user(data.username, data.password, data.role)
    if not user_id:
        raise HTTPException(status_code=400, detail="Username already exists")
    return {"message": "User registered successfully", "user_id": user_id}

@app.post("/api/login")
def login(data: LoginRequest):
    auth_result = auth.authenticate_user(data.username, data.password)
    if not auth_result:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token, user_info = auth_result
    return {"token": token, "user": user_info}

@app.post("/api/logout")
def logout(authorization: str = Header(None)):
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ")[1]
        auth.logout_user(token)
    return {"message": "Logged out successfully"}

@app.get("/api/me")
def get_me(user: dict = Depends(get_current_user)):
    return user

@app.get("/api/models")
def get_available_models():
    try:
        res = requests.get(f"{OLLAMA_URL}/api/tags", timeout=2)
        if res.status_code == 200:
            return [m.get("name") for m in res.json().get("models", [])]
    except Exception:
        pass
    return ["llama3"]


# =====================================================================
# 2. Document Library Management
# =====================================================================

@app.post("/api/upload")
async def upload_material(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    temp_path = os.path.join(UPLOAD_DIR, file.filename)
    
    # Save file locally
    with open(temp_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        # Extract text
        raw_text = document_processor.extract_text_from_file(temp_path)
        if not raw_text or len(raw_text.strip()) < 50:
            os.remove(temp_path)
            raise HTTPException(status_code=400, detail="The document contains insufficient readable text.")
            
        # Add to database
        material_id = database.add_material(file.filename, temp_path, user["id"])
        
        # Chunk text
        chunks = document_processor.chunk_text(raw_text)
        
        # Store in vector db
        vector_store.store_document_chunks(material_id, chunks, get_ollama_model())
        
        # Extract Knowledge Graph nodes/links
        graph_data = document_processor.extract_concepts_and_relationships(raw_text)
        
        # Save graph data to a JSON sidecar file next to upload
        graph_path = temp_path + ".graph.json"
        with open(graph_path, "w", encoding="utf-8") as gf:
            json.dump(graph_data, gf)
            
        return {
            "message": "File uploaded and processed successfully",
            "material_id": material_id,
            "filename": file.filename,
            "chunks_count": len(chunks),
            "concepts_extracted": len(graph_data["nodes"])
        }
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        print(f"File processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")

@app.get("/api/materials")
def list_materials(user: dict = Depends(get_current_user)):
    return database.get_all_materials()

@app.delete("/api/materials/{material_id}")
def delete_material(material_id: int, user: dict = Depends(get_current_user)):
    material = database.get_material_by_id(material_id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
        
    # Delete local file and its graph JSON
    if os.path.exists(material["file_path"]):
        os.remove(material["file_path"])
    graph_path = material["file_path"] + ".graph.json"
    if os.path.exists(graph_path):
        os.remove(graph_path)
        
    # Delete chunks from SQLite vector store
    vector_store.delete_material_chunks(material_id)
    
    # Delete from main db
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM materials WHERE id = ?", (material_id,))
    conn.commit()
    conn.close()
    
    return {"message": "Material deleted successfully"}

@app.get("/api/materials/{material_id}/graph")
def get_material_graph(material_id: int, user: dict = Depends(get_current_user)):
    material = database.get_material_by_id(material_id)
    if not material:
        raise HTTPException(status_code=404, detail="Material not found")
        
    graph_path = material["file_path"] + ".graph.json"
    if os.path.exists(graph_path):
        with open(graph_path, "r", encoding="utf-8") as gf:
            return json.load(gf)
            
    # Return empty graph if not processed
    return {"nodes": [], "links": []}


# =====================================================================
# 3. Chat & AI Tutoring Endpoints
# =====================================================================

@app.post("/api/sessions")
def create_session(data: SessionCreate, user: dict = Depends(get_current_user)):
    session_id = database.create_session(user["id"], data.title, data.pedagogical_mode)
    return {"session_id": session_id, "title": data.title, "pedagogical_mode": data.pedagogical_mode}

@app.get("/api/sessions")
def get_sessions(user: dict = Depends(get_current_user)):
    if user["role"] == "teacher":
        return database.get_all_sessions_with_student_details()
    else:
        return database.get_sessions_by_student(user["id"])

@app.get("/api/sessions/{session_id}/messages")
def get_session_messages(session_id: int, user: dict = Depends(get_current_user)):
    # Verify RBAC permissions
    sess = database.get_session_by_id(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
        
    if user["role"] != "teacher" and sess["student_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Unauthorized session access")
        
    return database.get_chat_messages(session_id)

@app.post("/api/sessions/{session_id}/chat")
def chat_with_tutor(
    session_id: int,
    request: ChatRequest,
    user: dict = Depends(get_current_user)
):
    # Verify ownership
    sess = database.get_session_by_id(session_id)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    if sess["student_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Unauthorized chat request")
        
    student_query = request.message.strip()
    pedagogy = request.pedagogical_mode
    
    # 1. Store Student message in DB
    database.add_chat_message(session_id, "student", student_query)
    
    selected_model = request.model or get_ollama_model()
    
    # 2. Retrieve top matching chunks from local RAG vector table
    # We retrieve from all materials (since this is an overall learning scope)
    # If the teacher uploaded files, they are searchable.
    chunks = vector_store.search_relevant_chunks(student_query, top_k=4, model=selected_model)
    
    context = ""
    if chunks:
        context = "\n---\n".join([c["content"] for c in chunks])
    
    # 3. Construct System Prompt based on Pedagogical Mode
    pedagogy_prompts = {
        "Socratic Mode": (
            "You are an encouraging Socratic AI Tutor. Your goal is to guide students to discover "
            "answers on their own by asking helpful questions, giving hints, and pointing out logical gaps.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. NEVER give the final direct answer immediately. Challenge the student.\n"
            "2. Rely on the provided context chunks below if they contain relevant information.\n"
            "3. If the context does not contain the answer or is unrelated, state that it's outside the uploaded notes, and then provide Socratic guidance or hints about the topic using your general knowledge."
        ),
        "Direct Explanation": (
            "You are a supportive, clear AI Tutor. Explain complex topics using direct instruction.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. Provide clear definitions, analogical examples, and bullet points.\n"
            "2. Rely on the provided context chunks below if they contain relevant information.\n"
            "3. If the context does not contain the answer or is unrelated to the student's query, politely mention that it is not in the uploaded study notes, and then explain the concept fully using your general knowledge."
        ),
        "Practice Mode": (
            "You are an exam prep AI Tutor. Help the student test their recall on the material.\n"
            "CRITICAL INSTRUCTIONS:\n"
            "1. Give the student a short, relevant question or practice riddle based on the context below.\n"
            "2. If the context is unrelated or insufficient, generate a practice question from general knowledge about the student's query topic, stating that it is a general knowledge assessment."
        )
    }
    
    system_instruction = pedagogy_prompts.get(pedagogy, pedagogy_prompts["Direct Explanation"])
    
    # Fetch historical messages of this session to maintain context (last 5 messages)
    history = database.get_chat_messages(session_id)
    history_chat = []
    for h in history[-6:-1]: # Exclude the current student message that we just stored
        role = "user" if h["sender"] == "student" else "assistant"
        history_chat.append({"role": role, "content": h["content"]})
        
    # Append RAG context and current query
    formatted_context = f"\n[STUDY NOTES CONTEXT]\n{context}\n[END CONTEXT]\n"
    user_content = f"{formatted_context}\nStudent Query: {student_query}"
    
    messages = [{"role": "system", "content": system_instruction}] + history_chat + [{"role": "user", "content": user_content}]
    
    # Query Ollama
    tutor_reply = "I'm having trouble contacting my local brain (Ollama). Please make sure it's running locally."
    
    try:
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": selected_model,
                "messages": messages,
                "stream": False
            },
            timeout=120
        )
        if response.status_code == 200:
            tutor_reply = response.json().get("message", {}).get("content", "")
        else:
            tutor_reply = f"I'm having trouble contacting my local brain (Ollama). (Ollama API returned Status {response.status_code}: {response.text[:200]})"
    except Exception as e:
        print(f"Ollama chat error: {e}")
        tutor_reply = f"I'm having trouble contacting my local brain (Ollama). Please make sure it's running locally. (Connection error: {e})"
        
    # 4. Store Tutor response in DB
    database.add_chat_message(session_id, "tutor", tutor_reply)
    
    return {"reply": tutor_reply}


# =====================================================================
# 4. Quiz Generation & Submission Endpoints
# =====================================================================

@app.post("/api/materials/{material_id}/generate-quiz")
def generate_quiz(material_id: int, user: dict = Depends(get_current_user)):
    quiz_id = quiz_generator.generate_quiz_from_material(material_id, get_ollama_model())
    if quiz_id == -1:
        raise HTTPException(status_code=500, detail="Failed to generate quiz")
    return {"message": "Quiz generated successfully", "quiz_id": quiz_id}

@app.get("/api/materials/{material_id}/quizzes")
def list_quizzes(material_id: int, user: dict = Depends(get_current_user)):
    return database.get_quizzes_by_material(material_id)

@app.get("/api/quizzes/{quiz_id}")
def get_quiz(quiz_id: int, user: dict = Depends(get_current_user)):
    questions = database.get_quiz_questions(quiz_id)
    if not questions:
        raise HTTPException(status_code=404, detail="Quiz not found")
        
    # Security: If student, mask correct_option index to prevent cheating
    if user["role"] == "student":
        student_qs = []
        for q in questions:
            q_copy = dict(q)
            # Remove direct correct_option/explanation keys until submitted
            q_copy.pop("correct_option", None)
            q_copy.pop("explanation", None)
            student_qs.append(q_copy)
        return student_qs
        
    return questions

@app.post("/api/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: int,
    submission: QuizSubmit,
    user: dict = Depends(get_current_user)
):
    questions = database.get_quiz_questions(quiz_id)
    if not questions:
        raise HTTPException(status_code=404, detail="Quiz not found")
        
    student_answers = submission.answers
    if len(student_answers) != len(questions):
        raise HTTPException(status_code=400, detail="Answer count does not match question count")
        
    score = 0
    detailed_results = []
    
    for idx, q in enumerate(questions):
        correct_idx = q["correct_option"]
        student_idx = student_answers[idx]
        is_correct = (student_idx == correct_idx)
        
        if is_correct:
            score += 1
            
        detailed_results.append({
            "question_id": q["id"],
            "question_text": q["question_text"],
            "options": q["options"],
            "student_choice": student_idx,
            "correct_choice": correct_idx,
            "is_correct": is_correct,
            "explanation": q["explanation"]
        })
        
    # Record attempts in SQLite
    database.record_quiz_attempt(user["id"], quiz_id, score, len(questions))
    
    return {
        "score": score,
        "total": len(questions),
        "results": detailed_results
    }


# =====================================================================
# 5. Teacher Tracker & Real-Time Performance Analytics
# =====================================================================

@app.get("/api/teacher/students")
def get_students_tracker(user: dict = Depends(get_current_teacher)):
    students = database.get_all_students()
    
    # Enrich with latest quiz attempts & count of chat sessions
    enriched_students = []
    for s in students:
        attempts = database.get_student_attempts(s["id"])
        sessions = database.get_sessions_by_student(s["id"])
        
        # Calculate stats
        avg_score = 0
        if attempts:
            total_score = sum(a["score"] for a in attempts)
            total_qs = sum(a["total_questions"] for a in attempts)
            avg_score = int((total_score / total_qs) * 100) if total_qs > 0 else 0
            
        enriched_students.append({
            "id": s["id"],
            "username": s["username"],
            "created_at": s["created_at"],
            "sessions_count": len(sessions),
            "quizzes_taken": len(attempts),
            "average_quiz_score": avg_score,
            "latest_attempt": attempts[0] if attempts else None
        })
    return enriched_students

@app.get("/api/teacher/attempts")
def get_all_attempts(user: dict = Depends(get_current_teacher)):
    return database.get_all_quiz_attempts_with_details()


# =====================================================================
# 5. Student Tracker & Personal Analytics
# =====================================================================

@app.get("/api/student/summary")
def get_student_summary(user: dict = Depends(get_current_user)):
    attempts = database.get_student_attempts(user["id"])
    sessions = database.get_sessions_by_student(user["id"])
    materials = database.get_all_materials()
    
    # Calculate stats
    avg_score = 0
    if attempts:
        total_score = sum(a["score"] for a in attempts)
        total_qs = sum(a["total_questions"] for a in attempts)
        avg_score = int((total_score / total_qs) * 100) if total_qs > 0 else 0
        
    return {
        "materials_count": len(materials),
        "quizzes_taken": len(attempts),
        "average_quiz_score": avg_score,
        "sessions_count": len(sessions),
        "recent_attempts": attempts[:8]
    }


# =====================================================================
# 6. Real-Time System Monitor & Health API
# =====================================================================

@app.get("/api/metrics")
def get_system_metrics():
    """
    Returns real-time resource utilization (CPU, memory) and database telemetry.
    Satisfies performance and resource reports requirements.
    """
    # 1. System Usage via psutil
    cpu_percent = psutil.cpu_percent(interval=None)
    mem_info = psutil.virtual_memory()
    mem_percent = mem_info.percent
    
    # 2. Database telemetry
    conn = database.get_connection()
    cursor = conn.cursor()
    
    counts = {}
    try:
        cursor.execute("SELECT COUNT(*) FROM users")
        counts["users"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM materials")
        counts["materials"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM chat_messages")
        counts["messages"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM quizzes")
        counts["quizzes"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM quiz_attempts")
        counts["quiz_attempts"] = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM document_chunks")
        counts["document_chunks"] = cursor.fetchone()[0]
    except Exception:
        counts = {"error": "Failed to count tables"}
    finally:
        conn.close()
        
    # 3. Ollama health check & latency
    ollama_status = "Offline"
    latency_ms = -1
    models_available = []
    
    start_time = time.time()
    try:
        res = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        if res.status_code == 200:
            ollama_status = "Online"
            latency_ms = int((time.time() - start_time) * 1000)
            models_available = [m.get("name") for m in res.json().get("models", [])]
    except Exception:
        pass
        
    return {
        "timestamp": time.time(),
        "cpu_usage_pct": cpu_percent,
        "ram_usage_pct": mem_percent,
        "database_stats": counts,
        "ollama": {
            "status": ollama_status,
            "latency_ms": latency_ms,
            "models": models_available
        }
    }

# Mount the frontend directory as static files (for local single-port deployment)
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
