import json
import requests
import random
import re
import database

OLLAMA_URL = "http://127.0.0.1:11434"

def generate_quiz_from_material(material_id: int, model: str = "llama3") -> int:
    """
    Generate a quiz with 5 multiple-choice questions from the uploaded learning material.
    Retrieves chunks from SQLite, constructs the prompt, queries Ollama, and parses the JSON.
    Returns the created quiz_id or -1 if unsuccessful.
    """
    # 1. Retrieve material and chunks
    material = database.get_material_by_id(material_id)
    if not material:
        print(f"Error: Material with ID {material_id} not found.")
        return -1
        
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT content FROM document_chunks WHERE material_id = ?", (material_id,))
    chunks = [r["content"] for r in cursor.fetchall()]
    conn.close()
    
    if not chunks:
        print(f"Error: No text chunks found for material ID {material_id}.")
        return -1
        
    # Pick a random subset of chunks to analyze (up to 4 chunks to avoid context window overflow on CPU)
    sample_size = min(4, len(chunks))
    selected_chunks = random.sample(chunks, sample_size)
    combined_context = "\n---\n".join(selected_chunks)
    
    # 2. System Prompt
    system_prompt = (
        "You are an elite educational assessment editor. Your task is to generate a multiple-choice quiz "
        "to test students on the provided study material. Make sure questions are challenging and cover key concepts.\n"
        "Instructions:\n"
        "1. Generate exactly 5 multiple choice questions based ONLY on the provided text.\n"
        "2. Provide 4 options for each question.\n"
        "3. Indicate the zero-based index of the correct option (0, 1, 2, or 3).\n"
        "4. Provide a clear educational explanation of why the answer is correct.\n"
        "5. Output the result strictly as a valid JSON list. Do not write any conversational text, explanations, or code blocks before or after the JSON.\n\n"
        "Output JSON Schema:\n"
        "[\n"
        "  {\n"
        '    "question": "Question text here?",\n'
        '    "options": ["Option A", "Option B", "Option C", "Option D"],\n'
        '    "correct": 1,\n'
        '    "explanation": "Detailed educational explanation."\n'
        "  }\n"
        "]"
    )
    
    user_prompt = f"Study Material Content:\n{combined_context}\n\nGenerate the 5-question quiz now:"
    
    quiz_id = -1
    
    try:
        # Check connection first
        response = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "stream": False,
                "options": {
                    "temperature": 0.2 # Low temperature for structural consistency
                }
            },
            timeout=180 # High timeout for local LLM generation on CPU
        )
        
        if response.status_code == 200:
            ai_message = response.json().get("message", {}).get("content", "")
            questions = parse_quiz_json(ai_message)
            if questions and len(questions) > 0:
                # Store the quiz
                quiz_title = f"Quiz: {material['filename']}"
                quiz_id = database.create_quiz(material_id, quiz_title)
                for q in questions:
                    # Validate options size
                    opts = q.get("options", ["Option A", "Option B", "Option C", "Option D"])
                    while len(opts) < 4:
                        opts.append(f"Option {len(opts)+1}")
                    opts = opts[:4]
                    
                    correct_idx = q.get("correct", 0)
                    if not isinstance(correct_idx, int) or correct_idx < 0 or correct_idx > 3:
                        correct_idx = 0
                        
                    database.add_quiz_question(
                        quiz_id=quiz_id,
                        question_text=q.get("question", "Self-Assessment Question"),
                        options=opts,
                        correct_option=correct_idx,
                        explanation=q.get("explanation", "Refer to learning material for details.")
                    )
                print(f"Quiz generated successfully via LLM (Quiz ID: {quiz_id})")
                return quiz_id
    except Exception as e:
        print(f"Ollama quiz generation encountered an issue: {e}")
        
    # 3. Fallback: If local LLM fails or is offline, generate a quiz programmatically from document definitions
    print("Falling back to algorithmic quiz generation from extracted text...")
    fallback_quiz = generate_fallback_quiz(material_id, combined_context)
    return fallback_quiz

def parse_quiz_json(text: str) -> list:
    """Extract and parse a JSON array from the LLM output string."""
    try:
        # Try direct parse
        return json.loads(text)
    except json.JSONDecodeError:
        pass
        
    # Search for JSON block boundaries
    try:
        start_idx = text.find('[')
        end_idx = text.rfind(']')
        if start_idx != -1 and end_idx != -1:
            json_str = text[start_idx:end_idx + 1]
            return json.loads(json_str)
    except Exception as e:
        print(f"Failed parsing JSON blocks: {e}")
        
    # Secondary check: search for markdown JSON block
    match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
    if match:
        try:
            return json.loads(match.group(1))
        except Exception:
            pass
            
    return []

def generate_fallback_quiz(material_id: int, context_text: str) -> int:
    """
    Algorithmic Quiz Generator.
    Extracts sentences matching definitions and creates multiple-choice vocabulary quizzes.
    Ensures the student has a quiz to take even if Ollama is offline.
    """
    # Parse sentences like "X is defined as Y" or "X is a Y"
    def_regex = re.compile(
        r'\b([A-Z][a-zA-Z\s]{3,25})\b\s+(?:is\s+defined\s+as|is\s+a|is\s+the|refers\s+to)\s+([^.]{15,100})\.',
        re.IGNORECASE
    )
    matches = def_regex.findall(context_text)
    
    material = database.get_material_by_id(material_id)
    quiz_title = f"Quiz: {material['filename']} (Concept Review)"
    
    questions = []
    
    # If we find enough definitions
    if len(matches) >= 3:
        # Standardize matching tuples
        defs = [(c.strip().title(), d.strip()) for c, d in matches if len(c.strip()) > 2]
        # Remove duplicates
        unique_defs = list({item[0]: item for item in defs}.values())
        
        for idx, (concept, definition) in enumerate(unique_defs[:5]):
            # Correct answer is the concept
            correct_option = concept
            
            # Find distractors (incorrect answers)
            other_concepts = [item[0] for item in unique_defs if item[0] != concept]
            if len(other_concepts) < 3:
                # Add default distractors if not enough concepts found
                other_concepts += ["Algorithm", "Cell Structure", "Thermodynamics", "Chemical Reaction"]
                
            distractors = random.sample(other_concepts, 3)
            options = distractors + [correct_option]
            random.shuffle(options)
            correct_idx = options.index(correct_option)
            
            questions.append({
                "question": f"Which concept fits the following definition?\n\n\"{definition}...\"",
                "options": options,
                "correct": correct_idx,
                "explanation": f"\"{concept}\" matches the definition: {definition}."
            })
            
    # Default fallback questions if no definitions match
    if len(questions) < 3:
        questions = [
            {
                "question": "Which of the following describes the main objective of studying this material?",
                "options": ["Recall facts", "Understand concepts in context", "Develop skillsets", "All of the above"],
                "correct": 3,
                "explanation": "Active reading and answering practice questions covers recalling, understanding, and application."
            },
            {
                "question": "What is the recommended approach to reviewing complex lecture materials?",
                "options": ["Read it once quickly", "Ask questions, create concept maps, and take self-tests", "Memorize definitions only", "Ignore sections containing charts"],
                "correct": 1,
                "explanation": "Creating visual concept relationships and taking active recall quizzes dramatically boosts learning retention."
            },
            {
                "question": "Why is analyzing context crucial when applying learning notes?",
                "options": ["It guarantees higher exam marks", "It helps connect new ideas to prior knowledge for topic-specific mastery", "It shortens exam length", "It eliminates study hours"],
                "correct": 1,
                "explanation": "Contextual connections make knowledge stick by forming stronger pathways in memory."
            }
        ]
        
    # Store in database
    quiz_id = database.create_quiz(material_id, quiz_title)
    for q in questions:
        database.add_quiz_question(
            quiz_id=quiz_id,
            question_text=q["question"],
            options=q["options"],
            correct_option=q["correct"],
            explanation=q["explanation"]
        )
        
    return quiz_id
