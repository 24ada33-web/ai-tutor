# EduVerse AI - Project Architecture & Source Documentation

---

## 🌟 Project Pitch & Simple Presentation Guide (Explain to Anyone!)

If you are explaining this project to teachers, evaluators, or classmates, use this section as your presentation guide.

### 1. The 1-Minute Pitch (What is EduVerse AI?)
> *"EduVerse AI is a private, local AI Tutoring companion that helps students study their course materials (PDFs, Word docs, texts) completely offline. Unlike normal study apps that send your files to expensive online servers (like OpenAI or ChatGPT), EduVerse runs 100% on your laptop. It indexes your documents, generates custom practice quizzes, talks to you via voice, and maps out a visual connection graph of key concepts in your notes."*

### 2. The "Library Study" Analogy (How to explain RAG easily)
If someone asks: **"What is Retrieval-Augmented Generation (RAG)?"**, explain it like this:
*   **Without RAG (Standard AI):** It is like a student trying to take a closed-book history exam using only their general memory. They might forget details or make things up (hallucinate).
*   **With RAG (EduVerse AI):** It is like an open-book exam. When you ask a question, the app instantly search-reads your uploaded PDF library, finds the exact 4 most relevant paragraphs (Retrieval), places them on the AI's desk (Augmented), and asks the AI to write a clear explanation based *only* on those paragraphs (Generation). This ensures 100% accuracy and zero guesswork.

### 3. Core Capabilities (What makes it special?)
*   **Private Brain (Ollama):** Integrates with lightweight models like `gemma3:1b` and `llama3` to answer questions offline in seconds.
*   **Visual Mind-Map:** Automatically scans documents for repeating key terms and renders them as a dynamic, interactive canvas cluster graph.
*   **Adaptive Pedagogical Modes:** Switches between:
    *   *Direct Explanation:* Quick, direct answers.
    *   *Socratic Mode:* Acts like a wise guide—hints at answers and asks questions rather than giving the solution away.
    *   *Practice Mode:* Tests user comprehension step-by-step.
*   **Self-Assessment (Quiz Generator):** Generates 5-question multiple choice quizzes with instant grading and saves the attempt history.
*   **Interactive Voice System:** Converts microphone voice queries to text and reads responses aloud using native browser speech engines.

### 4. Simple Data Flow (How the parts talk)
```mermaid
graph TD
    A[Student Uploads PDF/DOCX] --> B[Backend parses text & chunks it]
    B --> C[Ollama generates Vector Embeddings]
    C --> D[(SQLite Vector Table)]
    E[Student asks: 'What is Regression?'] --> F[Search SQLite database using Cosine Similarity]
    F --> G[Retrieve matching paragraphs]
    G --> H[Inject paragraphs + Socratic prompt into Ollama LLM]
    H --> I[Generate clean answers]
    I --> J[Text-to-Speech reads answer aloud]
```

### 5. Frequently Asked Questions (Q&A Cheat Sheet)
*   **Q: Why use SQLite for vector storage instead of professional vector databases like Pinecone or ChromaDB?**
    *   *A:* Keeping the system lightweight and zero-config is key. SQLite is built into Python by default. RAG performance is lightning-fast since it runs on local NumPy matrices, making it easy to run on standard computers without cloud configuration or subscriptions.
*   **Q: How does voice control work offline?**
    *   *A:* It uses the browser's built-in Web Speech API (`webkitSpeechRecognition` and `speechSynthesis`), which leverages hardware acceleration locally without sending audio bytes to any cloud endpoint.
*   **Q: What is the CPU resource telemetry monitor?**
    *   *A:* In the teacher's dashboard, the system polls the CPU and RAM usage of the server using `psutil`. This allows admins to monitor local hardware workloads when multiple students connect.
*   **Q: How many parameters does my `llama3` model have?**
    *   *A:* The standard `llama3` model (also labeled `llama3:latest` or `llama3:8b`) has **8 Billion (8B) parameters**. It is quantized to 4-bits, reducing its storage footprint to 4.7 GB while retaining high intelligence. For comparison, the highly optimized `gemma3:1b` model has **1.2 Billion (1B) parameters** (~800 MB), which allows it to run much faster on lower-spec laptop CPUs.
*   **Q: How are the concept relation graphs generated?**
    *   *A:* 
        1. **Keyword Extraction:** The backend (`document_processor.py`) parses the text and extracts the most repeating, high-value nouns (keywords).
        2. **Co-occurrence Mapping:** It scans how close keywords are in the text. If two words repeatedly appear near each other, the processor creates a "link" between them.
        3. **Physics Canvas Engine:** The frontend (`graph.js`) draws the nodes (keywords) and links on an HTML5 canvas. It uses a **Force-Directed Graph simulation** (similar to D3.js). The nodes behave like magnets that push each other away (so they do not overlap) and the links behave like rubber bands that pull related concepts together. This results in interactive, self-organizing clusters you can drag around.

---

## 1. Technical Stack Overview

The application is structured as a decoupled full-stack project (FastAPI Python backend + Glassmorphic HTML/CSS/JS frontend):

### Backend (Python 3.11/3.12)
*   **FastAPI & Uvicorn:** Serves the backend APIs and mounts static frontend assets dynamically.
*   **SQLite (sqlite3):** Serves as both the metadata database and the vector storage database.
*   **NumPy:** Performs high-speed local mathematical matrix calculations, specifically **Cosine Similarity** for vector searches.
*   **PyPDF & python-docx:** Parses raw text from PDF and DOCX files.
*   **psutil:** Gathers real-time OS resource metrics (CPU and RAM) to populate the telemetry indicators.
*   **Requests:** Handles HTTP communication with the local Ollama API service (`127.0.0.1:11434`).

### Frontend (Vanilla HTML5 / CSS3 / JavaScript)
*   **Glassmorphic Design System:** Styled using modern, responsive CSS variables, featuring a Dark Mode (Obsidian & Cyan/Purple) and a standardized Light Mode (White & Orange/Black).
*   **HTML5 Canvas (graph.js):** Custom physics-based cluster graph rendering engine that maps document keywords and relationships dynamically.
*   **Web Speech API:** Native browser-level Speech-to-Text (speech recognition) and Text-to-Speech (speech synthesis) to enable natural voice-guided tutoring.
*   **Mermaid.js:** Renders structural diagrams, flowcharts, and mind-maps written by the AI tutor in markdown format directly inside the chat window.

---

## 2. Directory & Codebase Structure

```
ai-tutor/
├── app.py                     # Project entry-point launcher
├── backend/
│   ├── main.py                # Core API Router & Server mounting
│   ├── auth.py                # Passwords hashing & session verification
│   ├── database.py            # SQLite schema builder & SQL queries
│   ├── document_processor.py  # Text parser, parser, chunker & keyword map builder
│   ├── vector_store.py        # Ollama embeddings encoder & Cosine Similarity searcher
│   ├── quiz_generator.py      # LLM quiz builder, JSON parsing & DB mapping
│   ├── requirements.txt       # Python dependencies
│   └── tutor.db               # SQLite database file
└── frontend/
    ├── login.html             # Login/Registration entry page
    ├── index.html             # Student dashboard workspace (Overview, Library, Chat)
    ├── teacher.html           # Teacher oversight panel & student analytics tracker
    ├── app.js                 # Student workspace controller & Web Speech binder
    ├── teacher.js             # Teacher panel controller & telemetry poller
    ├── graph.js               # Interactive canvas network cluster drawing loop
    └── style.css              # Obsidian Glassmorphic & Orange/White variables stylesheet
```

---

## 3. Database Architecture (SQLite Schema)

All data is stored inside a single relational SQLite database file at `backend/tutor.db` containing 8 tables:

1.  **`users`**: Manages credentials and roles.
    *   `id` (INTEGER PK), `username` (TEXT Unique), `password_hash` (TEXT, format `sha256_hash:salt`), `role` (TEXT: `teacher` or `student`), `created_at` (TEXT).
2.  **`active_tokens`**: Persists authentication sessions across server restarts.
    *   `token` (TEXT PK), `user_id` (INTEGER FK), `username` (TEXT), `role` (TEXT), `created_at` (TEXT).
3.  **`materials`**: Metadata list of uploaded books/notes.
    *   `id` (INTEGER PK), `filename` (TEXT), `file_path` (TEXT), `uploaded_by` (INTEGER FK), `uploaded_at` (TEXT).
4.  **`document_chunks`**: Stores segmented text blocks and their vectorized representations.
    *   `id` (INTEGER PK), `material_id` (INTEGER FK), `chunk_index` (INTEGER), `content` (TEXT), `embedding_json` (TEXT: JSON array of 4096 float dimensions from Ollama).
5.  **`sessions`**: Keeps track of AI tutoring conversation headers.
    *   `id` (INTEGER PK), `student_id` (INTEGER FK), `title` (TEXT), `pedagogical_mode` (TEXT), `created_at` (TEXT).
6.  **`chat_messages`**: Saves historical chat lines for RAG context building.
    *   `id` (INTEGER PK), `session_id` (INTEGER FK), `sender` (TEXT: `student` or `tutor`), `content` (TEXT), `timestamp` (TEXT).
7.  **`quizzes`**: Holds auto-generated assessment headers.
    *   `id` (INTEGER PK), `material_id` (INTEGER FK), `title` (TEXT), `created_at` (TEXT).
8.  **`quiz_questions`**: Stores multiple-choice questions.
    *   `id` (INTEGER PK), `quiz_id` (INTEGER FK), `question_text` (TEXT), `options_json` (TEXT: JSON array of 4 options), `correct_option` (INTEGER: 0-3), `explanation` (TEXT).
9.  **`quiz_attempts`**: Tracks student self-assessment grading history.
    *   `id` (INTEGER PK), `student_id` (INTEGER FK), `quiz_id` (INTEGER FK), `score` (INTEGER), `total_questions` (INTEGER), `completed_at` (TEXT).

---

## 4. Key Code Modules & Core Workflows

### A. Document Processing & Knowledge Graph Builder
*   **File Parser (`backend/document_processor.py`):** Checks extension (.pdf, .docx, .txt, .md) and parses raw text paragraphs cleanly.
*   **Chunker:** Segments raw text into overlapping windows of **750 characters with a 100-character overlap** to ensure contextual coherence during embeddings queries.
*   **Keyword Relationship Extractor:** Scans the text using frequency metrics and lexical distance to build concept nodes and link relationships (stored as a `.json` sidecar file next to the material) to draw the network graph on the canvas.

### B. SQLite Vector Store & RAG Engine (`backend/vector_store.py`)
*   **Embeddings Generation:** When a file is uploaded, the backend queries Ollama's `/api/embeddings` endpoint using your active local model to encode each 750-character text segment into a high-dimensional vector. These vectors are serialized as JSON strings inside the `document_chunks` table.
*   **RAG Cosine Similarity Search:** When a student sends a query, the system generates its query embedding. It loads all document chunk vectors from the SQLite table into memory, converts the JSON arrays to NumPy vectors, and runs:
    $$\text{Similarity} = \frac{A \cdot B}{\|A\| \|B\|}$$
    It returns the top 4 context chunks matching the student's question to inject into the LLM system prompt.

### C. AI Chat Router (`backend/main.py`)
*   **Dynamic Local Model Selector (`get_ollama_model`):** Queries `http://127.0.0.1:11434/api/tags` to scan pulled models on your device. It matches the list against `llama3:latest` and falls back automatically to lightweight models like `gemma3:1b` (recommended for CPU laptops for high speed) or any first available tag.
*   **Pedagogical Mode Injectors:**
    *   *Direct Explanation:* Instructs the AI to explain the context topic simply and directly.
    *   *Socratic Mode:* Instructs the AI to never give the direct answer, but instead ask guiding questions, hints, and logical challenges.
    *   *Practice Mode:* Prompts the student with questions and reviews their answers.

### D. Automated Quiz Generator (`backend/quiz_generator.py`)
*   Extracts random text slices from an uploaded file and prompts the LLM using structural guidelines to output a strict JSON list of 5 multiple-choice questions, containing question text, 4 options, a correct index, and educational explanations.
*   The backend parses the LLM JSON output, registers it under `quizzes`, and serves it to the student.

---

## 5. Security & Session Persistence

*   **Salting & Hashing (`backend/auth.py`):** Passwords are salted with a cryptographically secure 16-byte hex value and hashed using `SHA-256`. 
*   **Database Session Persistence:** Login tokens are saved in the `active_tokens` table. If the server is restarted or Uvicorn reloads, you will remain logged in.
*   **HTTP 401 Interceptors:** If a session token is deleted or expires, the frontend fetch wrapper intercepts the `401 Unauthorized` status and immediately redirects the user to `login.html`.

---

## 6. How to Run the System

1.  **Verify Ollama is running:** Make sure Ollama is active in your system tray. If it is not, start it from your start menu.
2.  **Pull lightweight models (Highly recommended for high-speed CPU performance):**
    ```cmd
    ollama pull gemma3:1b
    ```
3.  **Start the platform:**
    ```cmd
    py app.py
    ```
    *(The script will scan for an open port, launch Uvicorn, and automatically load http://127.0.0.1:8000/login.html in your default web browser).*
