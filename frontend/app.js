const API_URL = window.location.origin.startsWith("file://") ? "http://127.0.0.1:8000/api" : `${window.location.origin}/api`;

// Global HTTP Interceptor for automatic redirect on session expiration (401)
const originalFetch = window.fetch;
window.fetch = async function(...args) {
    const response = await originalFetch(...args);
    if (response.status === 401 && !args[0].includes("/login") && !args[0].includes("/signup")) {
        localStorage.clear();
        window.location.href = "login.html";
    }
    return response;
};
let token = localStorage.getItem("tutor_token");
let role = localStorage.getItem("tutor_role");
let username = localStorage.getItem("tutor_username");

// Auth Check
if (!token) {
    localStorage.clear();
    window.location.href = "login.html";
}

let activeSessionId = null;
let activePedagogicalMode = "Direct Explanation";
let activeMaterialId = null;
let speechRecognitionInstance = null;
let isVoiceListening = false;

document.addEventListener("DOMContentLoaded", () => {
    // Populate username display
    document.getElementById("student-username-label").textContent = username || "Student";
    
    // Quick Teacher Nav Shortcut
    if (role === "teacher") {
        document.getElementById("teacher-nav-shortcut").classList.remove("hidden");
    }
    
    // Query active models in Ollama and populate dropdown
    loadAvailableModels();
    
    // Initialize Dashboard stats & health monitor
    loadStudentDashboardStats();
    loadStudentSystemMetrics();
    setInterval(loadStudentSystemMetrics, 6000);
    
    // Set up drag & drop file upload dropzone
    initDropZone();
    
    // Text input enter key handler
    const chatInput = document.getElementById("chat-text-input");
    chatInput.addEventListener("keypress", (e) => {
        if (e.key === "Enter" && chatInput.value.trim() !== "") {
            sendChatMessage();
        }
    });
    
    // Initialize Web Speech Recognition (STT)
    initSpeechRecognition();
});

// Log Out
function handleLogout() {
    fetch(`${API_URL}/logout`, {
        method: "POST",
        headers: { "Authorization": `Bearer ${token}` }
    }).finally(() => {
        localStorage.clear();
        window.location.href = "login.html";
    });
}

// =====================================================================
// 1. Sidebar Lists loaders
// =====================================================================

async function loadSessions() {
    const container = document.getElementById("sessions-list-container");
    if (!container) return;
    
    try {
        const response = await fetch(`${API_URL}/sessions`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const sessions = await response.json();
        
        if (sessions.length === 0) {
            container.innerHTML = `<div style="padding: 15px; text-align: center; font-size: 0.8rem; color: var(--text-secondary);">No sessions yet. Create one!</div>`;
            return;
        }
        
        container.innerHTML = sessions.map(s => `
            <div class="list-item ${activeSessionId === s.id ? 'selected' : ''}" onclick="selectSession(${s.id}, '${s.title.replace(/'/g, "\\'")}', '${s.pedagogical_mode}')">
                <span>💬 ${s.title}</span>
                <small style="font-size: 0.65rem; opacity: 0.6;">${s.pedagogical_mode.split(' ')[0]}</small>
            </div>
        `).join("");
        
    } catch (err) {
        console.error("Error loading sessions:", err);
    }
}

async function loadMaterials() {
    const grid = document.getElementById("student-materials-grid");
    if (!grid) return;
    
    try {
        const response = await fetch(`${API_URL}/materials`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const materials = await response.json();
        
        if (materials.length === 0) {
            grid.innerHTML = `
                <div style="grid-column: 1/-1; padding: 40px; text-align: center; font-size: 0.9rem; color: var(--text-secondary);" class="glass-card">
                    📚 No course materials available yet. Upload document notes to study!
                </div>`;
            return;
        }
        
        const userId = parseInt(localStorage.getItem("tutor_user_id"));
        grid.innerHTML = materials.map(m => {
            const isSelected = (activeMaterialId === m.id);
            const canDelete = (m.uploaded_by === userId || role === "teacher");
            
            return `
                <div class="glass-card" style="padding: 20px; display: flex; flex-direction: column; justify-content: space-between; border: 1px solid ${isSelected ? 'var(--accent-purple)' : 'var(--border-color)'}; box-shadow: ${isSelected ? 'var(--shadow)' : 'none'};">
                    <div>
                        <div style="font-size: 2rem; margin-bottom: 10px;">📄</div>
                        <h4 style="font-size: 0.95rem; margin-bottom: 5px; word-break: break-all; color: var(--text-primary);">${m.filename}</h4>
                        <p style="font-size: 0.72rem; color: var(--text-secondary); margin-bottom: 15px;">
                            Uploaded: ${new Date(m.uploaded_at).toLocaleDateString()}
                        </p>
                    </div>
                    <div style="display: flex; flex-direction: column; gap: 8px;">
                        <button class="btn ${isSelected ? 'btn-primary' : 'btn-secondary'}" style="width: 100%; font-size: 0.75rem; padding: 6px;" onclick="selectMaterial(${m.id}, '${m.filename.replace(/'/g, "\\'")}')">
                            ${isSelected ? '⭐ Studying Now' : '📖 Select & Study'}
                        </button>
                        <div style="display: flex; gap: 5px;">
                            <button class="btn btn-secondary" style="flex: 1; font-size: 0.7rem; padding: 5px;" onclick="triggerQuizFromLibrary(${m.id}, '${m.filename.replace(/'/g, "\\'")}')">⚡ Quiz</button>
                            ${canDelete ? `
                                <button class="btn btn-secondary" style="flex: 1; font-size: 0.7rem; padding: 5px; background: rgba(255, 94, 98, 0.08); border-color: rgba(255, 94, 98, 0.2); color: var(--danger);" onclick="deleteMaterial(${m.id})">🗑️ Delete</button>
                            ` : ''}
                        </div>
                    </div>
                </div>
            `;
        }).join("");
        
        // Update focused document selector in tutor lounge
        populateLoungeMaterialDropdown();
        
    } catch (err) {
        console.error("Error loading materials:", err);
    }
}

// =====================================================================
// 2. Chat Session Management
// =====================================================================

async function promptNewSession() {
    const title = prompt("Enter a topic or name for this tutoring session:");
    if (!title || title.trim() === "") return;
    
    try {
        const response = await fetch(`${API_URL}/sessions`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                title: title.trim(),
                pedagogical_mode: activePedagogicalMode
            })
        });
        const newSess = await response.json();
        
        await loadSessions();
        selectSession(newSess.session_id, newSess.title, newSess.pedagogical_mode);
        
    } catch (err) {
        alert("Failed to create new session.");
    }
}

async function selectSession(sessionId, title, mode) {
    activeSessionId = sessionId;
    activePedagogicalMode = mode;
    
    // Highlight in sidebar
    loadSessions();
    
    // Update active labels
    document.getElementById("active-session-title").textContent = title;
    document.getElementById("active-session-mode").textContent = `Pedagogical Mode: ${mode}`;
    
    // Highlight pedagogical mode badges in controls
    updatePedagogicalBadges();
    
    // Enable inputs
    document.getElementById("chat-text-input").removeAttribute("disabled");
    document.getElementById("chat-text-input").placeholder = "Ask a question about the syllabus notes...";
    document.getElementById("mic-record-btn").removeAttribute("disabled");
    
    // Load historical messages
    await loadChatHistory(sessionId);
}

async function selectMaterial(materialId, filename) {
    activeMaterialId = materialId;
    
    // Highlight in sidebar list & grid
    loadMaterials();
    
    // Reveal student quiz generation button
    const genBtn = document.getElementById("student-generate-quiz-btn");
    if (genBtn) genBtn.classList.remove("hidden");
    
    // Reveal summarize document shortcut
    const sumBtn = document.getElementById("summarize-doc-btn");
    if (sumBtn) sumBtn.style.display = "block";
    
    // Load Knowledge Graph for this file
    if (window.loadNetworkGraph) {
        window.loadNetworkGraph(materialId);
    }
    
    // Load Quizzes for this file
    loadQuizzesList(materialId);
}

function updatePedagogicalBadges() {
    document.querySelectorAll(".mode-badge").forEach(b => b.classList.remove("active"));
    if (activePedagogicalMode === "Direct Explanation") document.getElementById("badge-direct").classList.add("active");
    if (activePedagogicalMode === "Socratic Mode") document.getElementById("badge-socratic").classList.add("active");
    if (activePedagogicalMode === "Practice Mode") document.getElementById("badge-practice").classList.add("active");
}

function setPedagogicalMode(mode) {
    activePedagogicalMode = mode;
    document.getElementById("active-session-mode").textContent = `Pedagogical Mode: ${mode}`;
    updatePedagogicalBadges();
    
    if (activeSessionId) {
        // If active session, we can alert student that tutor prompt changed
        appendSystemStatusMessage(`AI Tutor pedagogical approach switched to: "${mode}".`);
    }
}

// =====================================================================
// 3. Message rendering and Chat API
// =====================================================================

async function loadChatHistory(sessionId) {
    const container = document.getElementById("chat-messages-container");
    container.innerHTML = `<div style="text-align: center; color: var(--text-secondary); width:100%;">Loading conversation...</div>`;
    
    try {
        const response = await fetch(`${API_URL}/sessions/${sessionId}/messages`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const messages = await response.json();
        
        if (messages.length === 0) {
            container.innerHTML = `
                <div class="system-status">
                    <span class="status-indicator"></span>
                    <span>Tutoring session initialized. Ask a question or select a document!</span>
                </div>
            `;
            return;
        }
        
        container.innerHTML = "";
        messages.forEach(m => {
            appendMessageBubble(m.sender, m.content);
        });
        
        scrollToBottom();
        
    } catch (err) {
        container.innerHTML = `<div style="text-align: center; color: var(--danger); width:100%;">Failed to load chat history.</div>`;
    }
}

function appendMessageBubble(sender, content) {
    const container = document.getElementById("chat-messages-container");
    
    const msgDiv = document.createElement("div");
    msgDiv.className = `msg ${sender}`;
    
    // Parse Markdown & Mermaid syntax in the bubble content
    msgDiv.innerHTML = parseMarkdown(content);
    container.appendChild(msgDiv);
    
    // Compile Mermaid graphics dynamically if script is loaded
    if (content.includes("```mermaid") && window.mermaid) {
        try {
            window.mermaid.run({ nodes: [msgDiv] });
        } catch (e) {
            console.error("Mermaid rendering error: ", e);
        }
    }
    
    scrollToBottom();
}

function appendSystemStatusMessage(text) {
    const container = document.getElementById("chat-messages-container");
    const div = document.createElement("div");
    div.className = "system-status";
    div.innerHTML = `<span class="status-indicator"></span> <span>${text}</span>`;
    container.appendChild(div);
    scrollToBottom();
}

function scrollToBottom() {
    const container = document.getElementById("chat-messages-container");
    container.scrollTop = container.scrollHeight;
}

// Send chat message
async function sendChatMessage(overrideText = null) {
    if (!activeSessionId) return;
    
    const inputEl = document.getElementById("chat-text-input");
    const queryText = overrideText || inputEl.value.trim();
    if (!queryText) return;
    
    // Clear input
    if (!overrideText) inputEl.value = "";
    
    // Stop speaking if TTS is active
    window.speechSynthesis.cancel();
    
    // Render student bubble
    appendMessageBubble("student", queryText);
    
    // Create temporary tutor thinking bubble
    const container = document.getElementById("chat-messages-container");
    const thinkingDiv = document.createElement("div");
    thinkingDiv.className = "msg tutor thinking";
    thinkingDiv.innerHTML = `<em>Tutor is thinking...</em>`;
    container.appendChild(thinkingDiv);
    scrollToBottom();
    
    try {
        const selectedModel = localStorage.getItem("tutor_model") || "";
        const response = await fetch(`${API_URL}/sessions/${activeSessionId}/chat`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({
                message: queryText,
                pedagogical_mode: activePedagogicalMode,
                model: selectedModel
            })
        });
        
        const data = await response.json();
        
        // Remove thinking bubble
        thinkingDiv.remove();
        
        if (!response.ok) {
            throw new Error(data.detail || "Chat request failed");
        }
        
        // Render tutor bubble
        appendMessageBubble("tutor", data.reply);
        
        // Read aloud via TTS if enabled
        if (document.getElementById("tts-voice-toggle").checked) {
            speakText(data.reply);
        }
        
    } catch (err) {
        thinkingDiv.remove();
        appendMessageBubble("tutor", `⚠️ Error: Could not get a response from local LLM. ${err.message}`);
    }
}

// =====================================================================
// 4. Natural Voice Speech-to-Text & Text-to-Speech
// =====================================================================

function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        console.warn("Speech Recognition not supported in this browser.");
        return;
    }
    
    speechRecognitionInstance = new SpeechRecognition();
    speechRecognitionInstance.continuous = false;
    speechRecognitionInstance.lang = 'en-US';
    speechRecognitionInstance.interimResults = false;
    speechRecognitionInstance.maxAlternatives = 1;
    
    speechRecognitionInstance.onstart = () => {
        isVoiceListening = true;
        const micBtn = document.getElementById("mic-record-btn");
        micBtn.classList.add("listening");
        micBtn.textContent = "🛑";
        document.getElementById("chat-text-input").placeholder = "Listening... Speak clearly.";
    };
    
    speechRecognitionInstance.onend = () => {
        isVoiceListening = false;
        const micBtn = document.getElementById("mic-record-btn");
        micBtn.classList.remove("listening");
        micBtn.textContent = "🎤";
        document.getElementById("chat-text-input").placeholder = "Ask a question about the syllabus notes...";
    };
    
    speechRecognitionInstance.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        document.getElementById("chat-text-input").value = transcript;
        
        // Auto send after 1s delay
        setTimeout(() => {
            sendChatMessage();
        }, 800);
    };
    
    speechRecognitionInstance.onerror = (e) => {
        console.error("Speech Recognition Error: ", e);
        isVoiceListening = false;
    };
}

function toggleVoiceInput() {
    if (!speechRecognitionInstance) {
        alert("Voice recognition is not supported in this browser. Please use Chrome/Edge.");
        return;
    }
    
    if (isVoiceListening) {
        speechRecognitionInstance.stop();
    } else {
        // Cancel active readings
        window.speechSynthesis.cancel();
        speechRecognitionInstance.start();
    }
}

// TTS Text-To-Speech Reader
function speakText(text) {
    if (!('speechSynthesis' in window)) return;
    
    // Strip markdown code/symbols to make speech sound natural
    let cleanText = text
        .replace(/```[\s\S]*?```/g, "[diagram details omitted]") // Skip code blocks in voice
        .replace(/`([^`]+)`/g, "$1")
        .replace(/\*\*([^*]+)\*\*/g, "$1")
        .replace(/\*([^*]+)\*/g, "$1")
        .replace(/<[^>]*>/g, ""); // Strip HTML
        
    const utterance = new SpeechSynthesisUtterance(cleanText);
    
    // Choose custom English voice if available
    const voices = window.speechSynthesis.getVoices();
    const englishVoice = voices.find(v => v.lang.startsWith("en-") && v.name.includes("Natural"));
    if (englishVoice) {
        utterance.voice = englishVoice;
    }
    
    // Configure speed rate
    const speed = parseFloat(document.getElementById("tts-voice-speed").value) || 1.0;
    utterance.rate = speed;
    
    window.speechSynthesis.speak(utterance);
}

// =====================================================================
// 5. Quiz Hub and Grading Modals
// =====================================================================
let activeQuizQuestions = [];
let activeQuizId = null;

async function loadQuizzesList(materialId) {
    const listInner = document.getElementById("quiz-list-inner");
    if (!listInner) return;
    
    listInner.innerHTML = `<div style="font-size: 0.82rem; color: var(--text-secondary); text-align: center;">Loading material quizzes...</div>`;
    
    try {
        const response = await fetch(`${API_URL}/materials/${materialId}/quizzes`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const quizzes = await response.json();
        
        if (quizzes.length === 0) {
            listInner.innerHTML = `
                <div style="font-size: 0.82rem; color: var(--text-secondary); text-align: center; padding: 10px;">
                    No quizzes found. Ask your teacher to click "Make Quiz" for this document.
                </div>
            `;
            return;
        }
        
        listInner.innerHTML = quizzes.map(q => `
            <button class="btn btn-secondary btn-block" style="text-align: left; font-size: 0.85rem;" onclick="startQuiz(${q.id}, '${q.title.replace(/'/g, "\\'")}')">
                📝 Launch '${q.title}'
            </button>
        `).join("");
        
    } catch (err) {
        listInner.innerHTML = `<div style="font-size: 0.82rem; color: var(--danger); text-align: center;">Failed to load quizzes.</div>`;
    }
}

async function startQuiz(quizId, title) {
    activeQuizId = quizId;
    document.getElementById("modal-quiz-title").textContent = title;
    
    const container = document.getElementById("quiz-questions-container");
    container.innerHTML = `<div style="text-align: center; color: var(--text-secondary); width:100%;">Fetching quiz questions...</div>`;
    
    // Enable submit btn
    const submitBtn = document.getElementById("submit-quiz-btn");
    submitBtn.style.display = "block";
    submitBtn.disabled = false;
    submitBtn.textContent = "Submit Answers";
    
    document.getElementById("quiz-modal-overlay").classList.remove("hidden");
    
    try {
        const response = await fetch(`${API_URL}/quizzes/${quizId}`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        activeQuizQuestions = await response.json();
        
        if (activeQuizQuestions.length === 0) {
            container.innerHTML = `<div style="text-align: center; color: var(--text-secondary);">No questions found in this quiz.</div>`;
            return;
        }
        
        // Render MCQs
        let html = "";
        activeQuizQuestions.forEach((q, qIdx) => {
            html += `
                <div class="quiz-question-block" id="question-${qIdx}-block">
                    <h4>Q${qIdx + 1}. ${q.question_text}</h4>
                    <div class="quiz-options">
                        ${q.options.map((opt, optIdx) => `
                            <button class="quiz-option-btn" id="q-${qIdx}-opt-${optIdx}" onclick="selectQuizOption(${qIdx}, ${optIdx})">
                                ${String.fromCharCode(65 + optIdx)}. ${opt}
                            </button>
                        `).join("")}
                    </div>
                    <div id="q-${qIdx}-explanation" class="quiz-explanation hidden"></div>
                </div>
            `;
        });
        container.innerHTML = html;
        
    } catch (err) {
        container.innerHTML = `<div style="text-align: center; color: var(--danger);">Failed to load questions: ${err.message}</div>`;
    }
}

// Track student choices locally
let studentAnswers = [];

function selectQuizOption(questionIdx, optionIdx) {
    // Check if quiz is already submitted
    const submitBtn = document.getElementById("submit-quiz-btn");
    if (submitBtn.style.display === "none") return; // Quiz submitted, lock changes
    
    studentAnswers[questionIdx] = optionIdx;
    
    // Reset highlights for this question
    document.querySelectorAll(`#question-${questionIdx}-block .quiz-option-btn`).forEach(btn => {
        btn.classList.remove("selected");
    });
    
    // Select option
    document.getElementById(`q-${questionIdx}-opt-${optionIdx}`).classList.add("selected");
}

async function submitQuizAnswers() {
    if (studentAnswers.length < activeQuizQuestions.length || studentAnswers.includes(undefined)) {
        alert("Please answer all questions before submitting.");
        return;
    }
    
    const submitBtn = document.getElementById("submit-quiz-btn");
    submitBtn.disabled = true;
    submitBtn.textContent = "Grading...";
    
    try {
        const response = await fetch(`${API_URL}/quizzes/${activeQuizId}/submit`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": `Bearer ${token}`
            },
            body: JSON.stringify({ answers: studentAnswers })
        });
        
        const grading = await response.json();
        
        if (!response.ok) {
            throw new Error(grading.detail || "Submission failed");
        }
        
        // Render score grading results
        grading.results.forEach((res, qIdx) => {
            const block = document.getElementById(`question-${qIdx}-block`);
            
            // Highlight options
            res.options.forEach((opt, optIdx) => {
                const btn = document.getElementById(`q-${qIdx}-opt-${optIdx}`);
                btn.classList.remove("selected");
                
                if (optIdx === res.correct_choice) {
                    btn.classList.add("correct"); // emerald green correct options
                } else if (optIdx === res.student_choice && !res.is_correct) {
                    btn.classList.add("wrong"); // crimson red incorrect student choices
                }
            });
            
            // Display explanations
            const expEl = document.getElementById(`q-${qIdx}-explanation`);
            expEl.textContent = `Key Reference: ${res.explanation}`;
            expEl.classList.remove("hidden");
        });
        
        // Hide submit btn
        submitBtn.style.display = "none";
        
        // Display final score
        const scoreClass = grading.score >= 4 ? "color: var(--success);" : "color: var(--danger);";
        appendSystemStatusMessage(`Quiz completed! You scored: <strong style="${scoreClass}">${grading.score} out of ${grading.total}</strong>.`);
        
        alert(`Quiz grading complete! Score: ${grading.score} / ${grading.total}`);
        
    } catch (err) {
        alert(`Grading error: ${err.message}`);
        submitBtn.disabled = false;
        submitBtn.textContent = "Submit Answers";
    }
}

function closeQuizModal() {
    document.getElementById("quiz-modal-overlay").classList.add("hidden");
    // Reset answers
    studentAnswers = [];
    activeQuizQuestions = [];
    activeQuizId = null;
}

// =====================================================================
// 6. Markdown Text Formatter
// =====================================================================

function parseMarkdown(text) {
    if (!text) return "";
    let html = text;
    
    // Code blocks with syntax highlighting container (generic & mermaid)
    html = html.replace(/```mermaid([\s\S]*?)```/g, '<div class="mermaid-diagram-container"><pre class="mermaid">$1</pre></div>');
    html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');
    
    // Bold
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    
    // Italic
    html = html.replace(/\*([^*]+)\*/g, '<em>$1</em>');
    
    // Code lines
    html = html.replace(/`([^`]+)`/g, '<code>$1</code>');
    
    // Newlines to line breaks (excluding code tags to prevent extra breaks)
    // A simple approach since it's local
    html = html.replace(/\n/g, '<br>');
    
    return html;
}

// Student Document Upload Handler
async function handleStudentUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    const statusEl = document.getElementById("student-upload-status");
    statusEl.classList.remove("hidden", "error", "success");
    statusEl.textContent = `Ingesting "${file.name}"...`;
    statusEl.classList.add("success");
    
    const formData = new FormData();
    formData.append("file", file);
    
    try {
        const response = await fetch(`${API_URL}/upload`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` },
            body: formData
        });
        
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Upload failed");
        }
        
        statusEl.textContent = "Ingestion complete!";
        statusEl.className = "auth-message success";
        
        // Refresh document list and statistics
        loadMaterials();
        loadStudentDashboardStats();
        
        setTimeout(() => {
            statusEl.classList.add("hidden");
        }, 4000);
    } catch (err) {
        statusEl.textContent = `Error: ${err.message}`;
        statusEl.className = "auth-message error";
    }
}

// Student Quiz Generation Pipeline trigger
async function triggerStudentQuizGeneration() {
    if (!activeMaterialId) return;
    const btn = document.getElementById("student-generate-quiz-btn");
    const originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Generating...";
    
    try {
        const response = await fetch(`${API_URL}/materials/${activeMaterialId}/generate-quiz`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` }
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Quiz generation failed");
        }
        
        appendSystemStatusMessage("A new multiple-choice practice quiz has been generated from this document!");
        loadQuizzesList(activeMaterialId);
    } catch (err) {
        alert(`Failed to generate quiz: ${err.message}`);
    } finally {
        btn.disabled = false;
        btn.textContent = originalText;
    }
}

// Tab navigation for Student workspace
function switchStudentPanel(panelId) {
    document.getElementById("panel-student-dashboard").classList.add("hidden");
    document.getElementById("panel-student-library").classList.add("hidden");
    document.getElementById("panel-student-tutor").classList.add("hidden");
    
    document.getElementById("nav-student-dashboard").classList.remove("active");
    document.getElementById("nav-student-library").classList.remove("active");
    document.getElementById("nav-student-tutor").classList.remove("active");
    
    if (panelId === 'dashboard') {
        document.getElementById("panel-student-dashboard").classList.remove("hidden");
        document.getElementById("nav-student-dashboard").classList.add("active");
        document.getElementById("workspace-title").textContent = "Overview Dashboard";
        loadStudentDashboardStats();
    } else if (panelId === 'library') {
        document.getElementById("panel-student-library").classList.remove("hidden");
        document.getElementById("nav-student-library").classList.add("active");
        document.getElementById("workspace-title").textContent = "Course Materials Library";
        loadMaterials();
    } else if (panelId === 'tutor') {
        document.getElementById("panel-student-tutor").classList.remove("hidden");
        document.getElementById("nav-student-tutor").classList.add("active");
        document.getElementById("workspace-title").textContent = "AI Tutor Lounge";
        loadSessions();
        populateLoungeMaterialDropdown();
    }
}

// Load statistics for student dashboard
async function loadStudentDashboardStats() {
    try {
        const response = await fetch(`${API_URL}/student/summary`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const stats = await response.json();
        
        document.getElementById("stat-student-materials").textContent = stats.materials_count;
        document.getElementById("stat-student-quizzes").textContent = stats.quizzes_taken;
        document.getElementById("stat-student-score").textContent = `${stats.average_quiz_score}%`;
        document.getElementById("stat-student-sessions").textContent = stats.sessions_count;
        
        // Populate quiz attempts table
        const tbody = document.getElementById("student-attempts-tbody");
        if (tbody) {
            if (!stats.recent_attempts || stats.recent_attempts.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="5" style="text-align: center; color: var(--text-secondary); padding: 20px;">No quizzes completed yet. Select a document in the Library and click Quiz!</td>
                    </tr>`;
            } else {
                tbody.innerHTML = stats.recent_attempts.map(a => `
                    <tr>
                        <td style="font-weight: 500; color: var(--text-primary);">📝 ${a.quiz_title}</td>
                        <td style="color: var(--text-secondary); font-size: 0.82rem;">📄 ${a.material_filename}</td>
                        <td style="font-weight: 600; color: var(--text-primary);">${a.score} / ${a.total_questions} correct</td>
                        <td>
                            <span class="status-pill online" style="background: rgba(255, 107, 53, 0.12); color: #ff6b35; border: 1px solid rgba(255, 107, 53, 0.2); font-weight: 600; font-size: 0.72rem; padding: 2px 8px;">
                                ${Math.round((a.score / a.total_questions) * 100)}%
                            </span>
                        </td>
                        <td style="color: var(--text-secondary); font-size: 0.8rem;">${new Date(a.completed_at).toLocaleDateString()} ${new Date(a.completed_at).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</td>
                    </tr>
                `).join("");
            }
        }
    } catch (err) {
        console.error("Error loading student stats:", err);
    }
}

// Student System Telemetry Monitor
async function loadStudentSystemMetrics() {
    try {
        const response = await fetch(`${API_URL}/metrics`);
        const metrics = await response.json();
        
        const statusEl = document.getElementById("student-ollama-status");
        if (statusEl) {
            if (metrics.ollama.status === "Online") {
                statusEl.textContent = "Ollama Active";
                statusEl.style.color = "#ff6b35";
            } else {
                statusEl.textContent = "Ollama Offline";
                statusEl.style.color = "var(--danger)";
            }
        }
        
        const cpuEl = document.getElementById("student-cpu-status");
        if (cpuEl) {
            cpuEl.textContent = `${Math.round(metrics.cpu_usage_pct)}% CPU Load`;
        }
        
        const modelEl = document.getElementById("student-model-status");
        if (modelEl) {
            modelEl.textContent = metrics.ollama.models.length > 0 
                ? metrics.ollama.models.join(", ") 
                : "Checking loaded models...";
        }
    } catch (err) {
        console.error("Error loading system metrics:", err);
    }
}

// Initialize Drag & Drop Handlers for Student import card
function initDropZone() {
    const dropZone = document.getElementById("student-drop-zone");
    if (!dropZone) return;
    
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, (e) => {
            e.preventDefault();
            e.stopPropagation();
        }, false);
    });
    
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('highlight'), false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('highlight'), false);
    });
    
    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            const mockEvent = { target: { files: files } };
            handleStudentUpload(mockEvent);
        }
    }, false);
}

// Trigger Quiz generation directly from the Library card
function triggerQuizFromLibrary(materialId, filename) {
    selectMaterial(materialId, filename);
    switchStudentPanel('library');
    setTimeout(() => {
        triggerStudentQuizGeneration();
    }, 150);
}

// Delete study materials uploaded by the current student
async function deleteMaterial(materialId) {
    if (!confirm("Are you sure you want to delete this study document? It will remove all associated chunk indexes, keywords, and practice quizzes.")) return;
    
    try {
        const response = await fetch(`${API_URL}/materials/${materialId}`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${token}` }
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Deletion failed");
        }
        
        if (activeMaterialId === materialId) {
            activeMaterialId = null;
            document.getElementById("student-generate-quiz-btn").classList.add("hidden");
            document.getElementById("summarize-doc-btn").style.display = "none";
            if (window.resetGraphView) window.resetGraphView();
        }
        
        loadMaterials();
        loadStudentDashboardStats();
    } catch (err) {
        alert(`Error: ${err.message}`);
    }
}

// Auto-summarize active syllabus material in chat
async function summarizeActiveDocument() {
    if (!activeMaterialId) return;
    
    if (!activeSessionId) {
        const startNew = confirm("An active Tutoring Chat is required to generate a summarized report. Create a new chat session?");
        if (!startNew) return;
        
        try {
            const response = await fetch(`${API_URL}/sessions`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    title: `Syllabus Summary`,
                    pedagogical_mode: activePedagogicalMode
                })
            });
            const data = await response.json();
            await selectSession(data.session_id, "Syllabus Summary", activePedagogicalMode);
        } catch (err) {
            alert(`Failed to create summary session: ${err.message}`);
            return;
        }
    }
    
    // Switch to Tutor lounge
    switchStudentPanel('tutor');
    
    const sumBtn = document.getElementById("summarize-doc-btn");
    if (sumBtn) sumBtn.disabled = true;
    
    const chatInput = document.getElementById("chat-text-input");
    chatInput.value = "📖 Please summarize this document for me. Write out a structured summary of the key concepts, core formulas, and key facts in a syllabus format.";
    sendChatMessage();
    
    setTimeout(() => {
        if (sumBtn) sumBtn.disabled = false;
    }, 4000);
}

// Populates active Focus Document dropdown inside AI Tutor lounge
async function populateLoungeMaterialDropdown() {
    const select = document.getElementById("chat-material-select");
    if (!select) return;
    
    try {
        const response = await fetch(`${API_URL}/materials`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const materials = await response.json();
        
        let html = '<option value="">No Active Document (Global Search)</option>';
        html += materials.map(m => `
            <option value="${m.id}" ${activeMaterialId === m.id ? 'selected' : ''}>📄 ${m.filename}</option>
        `).join("");
        
        select.innerHTML = html;
    } catch (err) {
        console.error("Error populating materials select dropdown:", err);
    }
}

// Updates study context focus when dropdown changes in lounge
function handleLoungeMaterialChange(event) {
    const val = event.target.value;
    if (val === "") {
        activeMaterialId = null;
        document.getElementById("student-generate-quiz-btn").classList.add("hidden");
        document.getElementById("summarize-doc-btn").style.display = "none";
        // Refresh grid
        loadMaterials();
    } else {
        const selectedId = parseInt(val);
        const select = event.target;
        const filename = select.options[select.selectedIndex].text.replace("📄 ", "");
        selectMaterial(selectedId, filename);
    }
}

// Theme Management
function toggleTheme() {
    const body = document.body;
    body.classList.toggle("light-theme");
    const theme = body.classList.contains("light-theme") ? "light" : "dark";
    localStorage.setItem("tutor_theme", theme);
}

// Initialize Theme on load
(function() {
    const storedTheme = localStorage.getItem("tutor_theme");
    if (storedTheme === "light") {
        document.body.classList.add("light-theme");
    }
})();

// Fetch active Ollama tags and populate model switcher in header
async function loadAvailableModels() {
    const select = document.getElementById("header-model-select");
    if (!select) return;
    
    try {
        const response = await fetch(`${API_URL}/models`);
        const models = await response.json();
        
        if (models.length === 0) {
            select.innerHTML = '<option value="">No local models found</option>';
            return;
        }
        
        let storedModel = localStorage.getItem("tutor_model");
        
        // Default to gemma3:1b (highly efficient on CPU) if present and no model saved
        if (!storedModel) {
            if (models.includes("gemma3:1b")) {
                storedModel = "gemma3:1b";
            } else if (models.includes("gemma2:2b")) {
                storedModel = "gemma2:2b";
            } else {
                storedModel = models[0];
            }
            localStorage.setItem("tutor_model", storedModel);
        }
        
        select.innerHTML = models.map(m => `
            <option value="${m}" ${storedModel === m ? 'selected' : ''}>🤖 ${m}</option>
        `).join("");
        
    } catch (err) {
        console.error("Error loading Ollama models:", err);
        select.innerHTML = '<option value="llama3">🤖 llama3 (Default)</option>';
    }
}

// Handle dynamic model change
function handleModelChange(event) {
    const val = event.target.value;
    if (!val) return;
    localStorage.setItem("tutor_model", val);
    
    // Update active system info text in dashboard
    const modelStatus = document.getElementById("student-model-status");
    if (modelStatus) {
        modelStatus.textContent = val;
    }
    
    appendSystemStatusMessage(`Model switched to: ${val}`);
}
