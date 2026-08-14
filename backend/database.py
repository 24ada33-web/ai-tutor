import sqlite3
import os
import json
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tutor.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # 1. Users Table (Role-based: teacher or student)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('teacher', 'student')),
        created_at TEXT NOT NULL
    )
    """)
    
    # 2. Materials Table (uploaded files)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS materials (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        file_path TEXT NOT NULL,
        uploaded_by INTEGER NOT NULL,
        uploaded_at TEXT NOT NULL,
        FOREIGN KEY (uploaded_by) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    # 3. Sessions Table (student chat sessions)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        pedagogical_mode TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    # 4. ChatMessages Table (message history for sessions)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL,
        sender TEXT NOT NULL CHECK(sender IN ('student', 'tutor')),
        content TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
    )
    """)
    
    # 5. Quizzes Table (associated with uploaded materials)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quizzes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (material_id) REFERENCES materials(id) ON DELETE CASCADE
    )
    """)
    
    # 6. QuizQuestions Table (multiple choice questions)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_questions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        quiz_id INTEGER NOT NULL,
        question_text TEXT NOT NULL,
        options_json TEXT NOT NULL, -- JSON array of strings
        correct_option INTEGER NOT NULL, -- 0, 1, 2, or 3
        explanation TEXT NOT NULL,
        FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
    )
    """)
    
    # 7. QuizAttempts Table (student grading history)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        quiz_id INTEGER NOT NULL,
        score INTEGER NOT NULL,
        total_questions INTEGER NOT NULL,
        completed_at TEXT NOT NULL,
        FOREIGN KEY (student_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
    )
    """)
    
    # 8. Active Tokens Table (to persist sessions across server restarts)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS active_tokens (
        token TEXT PRIMARY KEY,
        user_id INTEGER NOT NULL,
        username TEXT NOT NULL,
        role TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    )
    """)
    
    # Create default teacher and student for quick start/testing if not exists
    # Simple clear password: 'password123' (hash check will be handled in auth.py)
    # We will insert them directly or let auth handle it.
    conn.commit()
    conn.close()

# Database Helper Functions

# --- User Management ---
def create_user(username, password_hash, role):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, created_at) VALUES (?, ?, ?, ?)",
            (username, password_hash, role, datetime.now().isoformat())
        )
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def get_user_by_username(username):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_user_by_id(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_all_students():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, created_at FROM users WHERE role = 'student'")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- Token Session Management (Persist across server restarts) ---
def add_active_token(token, user_id, username, role):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO active_tokens (token, user_id, username, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (token, user_id, username, role, datetime.now().isoformat())
        )
        conn.commit()
        return True
    except Exception:
        return False
    finally:
        conn.close()

def delete_active_token(token):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM active_tokens WHERE token = ?", (token,))
    conn.commit()
    conn.close()

def get_active_token_user(token):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT user_id as id, username, role FROM active_tokens WHERE token = ?", (token,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

# --- Materials Management ---
def add_material(filename, file_path, uploaded_by_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO materials (filename, file_path, uploaded_by, uploaded_at) VALUES (?, ?, ?, ?)",
        (filename, file_path, uploaded_by_id, datetime.now().isoformat())
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_all_materials():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT m.id, m.filename, m.file_path, m.uploaded_at, u.username as uploader 
        FROM materials m 
        JOIN users u ON m.uploaded_by = u.id
        ORDER BY m.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_material_by_id(material_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM materials WHERE id = ?", (material_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

# --- Session Management ---
def create_session(student_id, title, pedagogical_mode="Direct Explanation"):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (student_id, title, pedagogical_mode, created_at) VALUES (?, ?, ?, ?)",
        (student_id, title, pedagogical_mode, datetime.now().isoformat())
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_sessions_by_student(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions WHERE student_id = ? ORDER BY id DESC", (student_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_session_by_id(session_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def get_all_sessions_with_student_details():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id, s.title, s.pedagogical_mode, s.created_at, u.username as student_name, s.student_id
        FROM sessions s
        JOIN users u ON s.student_id = u.id
        ORDER BY s.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- Message Management ---
def add_chat_message(session_id, sender, content):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO chat_messages (session_id, sender, content, timestamp) VALUES (?, ?, ?, ?)",
        (session_id, sender, content, datetime.now().isoformat())
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id

def get_chat_messages(session_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM chat_messages WHERE session_id = ? ORDER BY id ASC", (session_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# --- Quiz Management ---
def create_quiz(material_id, title):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO quizzes (material_id, title, created_at) VALUES (?, ?, ?)",
        (material_id, title, datetime.now().isoformat())
    )
    conn.commit()
    quiz_id = cursor.lastrowid
    conn.close()
    return quiz_id

def add_quiz_question(quiz_id, question_text, options, correct_option, explanation):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO quiz_questions (quiz_id, question_text, options_json, correct_option, explanation) VALUES (?, ?, ?, ?, ?)",
        (quiz_id, question_text, json.dumps(options), correct_option, explanation)
    )
    conn.commit()
    conn.close()

def get_quizzes_by_material(material_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quizzes WHERE material_id = ?", (material_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_quiz_questions(quiz_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quiz_questions WHERE quiz_id = ?", (quiz_id,))
    rows = cursor.fetchall()
    conn.close()
    
    questions = []
    for r in rows:
        q = dict(r)
        q["options"] = json.loads(q["options_json"])
        questions.append(q)
    return questions

# --- Quiz Attempts ---
def record_quiz_attempt(student_id, quiz_id, score, total_questions):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO quiz_attempts (student_id, quiz_id, score, total_questions, completed_at) VALUES (?, ?, ?, ?, ?)",
        (student_id, quiz_id, score, total_questions, datetime.now().isoformat())
    )
    conn.commit()
    attempt_id = cursor.lastrowid
    conn.close()
    return attempt_id

def get_student_attempts(student_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, a.score, a.total_questions, a.completed_at, q.title as quiz_title, m.filename as material_name
        FROM quiz_attempts a
        JOIN quizzes q ON a.quiz_id = q.id
        JOIN materials m ON q.material_id = m.id
        WHERE a.student_id = ?
        ORDER BY a.id DESC
    """, (student_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_all_quiz_attempts_with_details():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT a.id, a.score, a.total_questions, a.completed_at, u.username as student_name, q.title as quiz_title, m.filename as material_name
        FROM quiz_attempts a
        JOIN users u ON a.student_id = u.id
        JOIN quizzes q ON a.quiz_id = q.id
        JOIN materials m ON q.material_id = m.id
        ORDER BY a.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

# Run initialization when database.py runs directly
if __name__ == "__main__":
    init_db()
    print("Database initialized successfully at:", DB_PATH)
