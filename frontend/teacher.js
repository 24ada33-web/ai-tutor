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
if (!token || role !== "teacher") {
    localStorage.clear();
    window.location.href = "login.html";
}

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("teacher-name-label").textContent = username || "Teacher";
    
    // Initialize Dashboard data
    refreshAllData();
    
    // Set up Metrics update polling (every 3 seconds)
    setInterval(updateMetrics, 3000);
    
    // Set up file drag and drop
    setupDragAndDrop();
});

// Refresh all sections
function refreshAllData() {
    updateMetrics();
    loadMaterials();
    loadStudents();
    loadRecentAttempts();
}

// Panel Toggling
function switchPanel(panelId) {
    // Nav highlight
    document.querySelectorAll(".nav-item").forEach(item => item.classList.remove("active"));
    const activeNav = document.getElementById(`nav-${panelId}`);
    if (activeNav) activeNav.classList.add("active");
    
    // Update Title
    const titleMap = {
        'dashboard': 'Overview Dashboard',
        'materials': 'Syllabus Course Materials',
        'students': 'Student Tracker & Analytics',
        'system': 'System Telemetry Monitor'
    };
    document.getElementById("workspace-title").textContent = titleMap[panelId] || "Dashboard";
    
    // Display panel
    document.querySelectorAll(".teacher-grid").forEach(p => p.classList.add("hidden"));
    document.getElementById(`panel-${panelId}`).classList.remove("hidden");
    
    // Load specific tab data
    if (panelId === 'materials') loadMaterials();
    if (panelId === 'students') loadStudents();
    if (panelId === 'system') updateMetrics();
}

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

// Setup Drag & Drop File Upload
function setupDragAndDrop() {
    const dropZone = document.getElementById("quick-drop-zone");
    const fileInput = document.getElementById("quick-file-input");
    const statusEl = document.getElementById("upload-status");

    dropZone.addEventListener("click", () => fileInput.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("dragover");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("dragover");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("dragover");
        const files = e.dataTransfer.files;
        if (files.length > 0) {
            uploadFile(files[0]);
        }
    });

    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            uploadFile(e.target.files[0]);
        }
    });
}

// Upload File API Call
async function uploadFile(file) {
    const statusEl = document.getElementById("upload-status");
    statusEl.classList.remove("hidden", "error", "success");
    statusEl.textContent = `Uploading & analyzing "${file.name}"... Please wait.`;
    statusEl.classList.add("success");

    const formData = new FormData();
    formData.append("file", file);

    try {
        const response = await fetch(`${API_URL}/upload`, {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${token}`
            },
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Upload failed");
        }

        statusEl.textContent = `Success! Uploaded and chunked into ${data.chunks_count} nodes.`;
        statusEl.className = "auth-message success";
        
        // Refresh grids
        refreshAllData();
        
        setTimeout(() => {
            statusEl.classList.add("hidden");
        }, 5000);

    } catch (err) {
        statusEl.textContent = `Error: ${err.message}`;
        statusEl.className = "auth-message error";
    }
}

// Fetch and Render Course Materials
async function loadMaterials() {
    const container = document.getElementById("materials-grid-container");
    if (!container) return;
    
    try {
        const response = await fetch(`${API_URL}/materials`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const materials = await response.json();
        
        document.getElementById("stat-materials-count").textContent = materials.length;
        
        if (materials.length === 0) {
            container.innerHTML = `
                <div style="grid-column: span 12; text-align: center; padding: 40px; color: var(--text-secondary);">
                    No files uploaded yet. Drag and drop notes above to begin.
                </div>
            `;
            return;
        }
        
        // Render each file card
        let html = "";
        for (let m of materials) {
            // Check if there are quizzes for this file
            const qRes = await fetch(`${API_URL}/materials/${m.id}/quizzes`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            const quizzes = await qRes.json();
            const hasQuiz = quizzes.length > 0;
            
            html += `
                <div class="glass-card material-mini-card">
                    <div class="material-info-text">
                        <h4>📄 ${m.filename}</h4>
                        <p>Uploaded by: ${m.uploader}</p>
                        <p style="font-size: 0.7rem; color: rgba(255,255,255,0.3); margin-top: 3px;">
                            ${new Date(m.uploaded_at).toLocaleString()}
                        </p>
                    </div>
                    <div style="display: flex; gap: 8px;">
                        ${hasQuiz 
                            ? `<button class="btn btn-secondary" style="font-size: 0.75rem; padding: 6px 12px;" disabled>✅ Quiz Ready</button>`
                            : `<button class="btn btn-primary" style="font-size: 0.75rem; padding: 6px 12px;" onclick="generateQuiz(${m.id}, this)">⚡ Make Quiz</button>`
                        }
                        <button class="btn btn-danger" style="font-size: 0.75rem; padding: 6px 12px;" onclick="deleteMaterial(${m.id})">🗑️</button>
                    </div>
                </div>
            `;
        }
        container.innerHTML = html;
        
    } catch (err) {
        console.error("Error loading materials:", err);
    }
}

// Generate Quiz API call
async function generateQuiz(materialId, buttonEl) {
    const originalText = buttonEl.textContent;
    buttonEl.disabled = true;
    buttonEl.textContent = "Generating...";
    
    try {
        const response = await fetch(`${API_URL}/materials/${materialId}/generate-quiz`, {
            method: "POST",
            headers: { "Authorization": `Bearer ${token}` }
        });
        
        if (!response.ok) {
            const data = await response.json();
            throw new Error(data.detail || "Failed to generate quiz");
        }
        
        alert("Quiz generated successfully based on document context!");
        loadMaterials();
        refreshAllData();
    } catch (err) {
        alert(`Quiz generation error: ${err.message}`);
        buttonEl.disabled = false;
        buttonEl.textContent = originalText;
    }
}

// Delete Document API call
async function deleteMaterial(materialId) {
    if (!confirm("Are you sure you want to delete this learning material? It will remove all associated database chunks, quizzes and visual knowledge graphs.")) return;
    
    try {
        const response = await fetch(`${API_URL}/materials/${materialId}`, {
            method: "DELETE",
            headers: { "Authorization": `Bearer ${token}` }
        });
        
        if (response.ok) {
            loadMaterials();
            refreshAllData();
        } else {
            alert("Delete failed.");
        }
    } catch (err) {
        console.error(err);
    }
}

// Load Students Roster Table
async function loadStudents() {
    const tbody = document.getElementById("students-table-tbody");
    if (!tbody) return;
    
    try {
        const response = await fetch(`${API_URL}/teacher/students`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const students = await response.json();
        
        document.getElementById("stat-students-count").textContent = students.length;
        
        if (students.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" style="text-align: center; color: var(--text-secondary);">No students registered yet.</td></tr>`;
            return;
        }
        
        // Fetch sessions to display
        const sessRes = await fetch(`${API_URL}/sessions`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const sessions = await sessRes.json();
        
        let html = "";
        for (let s of students) {
            // Find active sessions for this student
            const studentSessions = sessions.filter(x => x.student_id === s.id);
            let sessionsHtml = "No active chat";
            if (studentSessions.length > 0) {
                sessionsHtml = studentSessions.map(sess => 
                    `<button class="btn btn-secondary" style="font-size: 0.72rem; padding: 4px 8px; margin: 2px;" onclick="viewChatReview(${sess.id}, '${s.username}', '${sess.title}')">
                        💬 ${sess.title} (${sess.pedagogical_mode})
                     </button>`
                ).join(" ");
            }
            
            const scoreClass = s.average_quiz_score >= 80 ? "color: var(--success);" : (s.average_quiz_score >= 50 ? "color: var(--accent-blue);" : "color: var(--danger);");
            
            html += `
                <tr>
                    <td><strong>🧑‍🎓 ${s.username}</strong></td>
                    <td>${new Date(s.created_at).toLocaleDateString()}</td>
                    <td>${s.sessions_count} sessions</td>
                    <td>${s.quizzes_taken} quizzes</td>
                    <td><strong style="${scoreClass}">${s.quizzes_taken > 0 ? s.average_quiz_score + '%' : 'N/A'}</strong></td>
                    <td>${s.latest_attempt ? `Quiz '${s.latest_attempt.quiz_title}' (${s.latest_attempt.score}/${s.latest_attempt.total_questions})` : 'No recent action'}</td>
                    <td>
                        <div style="display: flex; gap: 5px; flex-wrap: wrap;">
                            ${sessionsHtml}
                        </div>
                    </td>
                </tr>
            `;
        }
        tbody.innerHTML = html;
        
    } catch (err) {
        console.error("Error loading student tracker:", err);
    }
}

// Load Recent Quiz Attempts
async function loadRecentAttempts() {
    const tbody = document.getElementById("attempts-summary-tbody");
    if (!tbody) return;
    
    try {
        const response = await fetch(`${API_URL}/teacher/attempts`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const attempts = await response.json();
        
        document.getElementById("stat-quizzes-count").textContent = [...new Set(attempts.map(a => a.quiz_title))].length;
        
        if (attempts.length === 0) {
            tbody.innerHTML = `<tr><td colspan="6" style="text-align: center; color: var(--text-secondary);">No attempts logged yet.</td></tr>`;
            return;
        }
        
        let html = "";
        attempts.slice(0, 8).forEach(a => {
            const pct = Math.round((a.score / a.total_questions) * 100);
            const scoreClass = pct >= 80 ? "color: var(--success);" : (pct >= 50 ? "color: var(--accent-blue);" : "color: var(--danger);");
            
            html += `
                <tr>
                    <td><strong>${a.student_name}</strong></td>
                    <td>📝 ${a.quiz_title}</td>
                    <td>📄 ${a.material_name}</td>
                    <td>${a.score} / ${a.total_questions}</td>
                    <td><strong style="${scoreClass}">${pct}%</strong></td>
                    <td>${new Date(a.completed_at).toLocaleString()}</td>
                </tr>
            `;
        });
        tbody.innerHTML = html;
        
    } catch (err) {
        console.error(err);
    }
}

// Fetch and display real-time host resource metrics
async function updateMetrics() {
    try {
        const response = await fetch(`${API_URL}/metrics`);
        const metrics = await response.json();
        
        // 1. Update stats elements
        document.getElementById("stat-cpu-load").textContent = `${Math.round(metrics.cpu_usage_pct)}%`;
        
        // 2. Update meter fills
        const cpuFill = document.getElementById("metric-cpu-fill");
        const cpuText = document.getElementById("metric-cpu-text");
        if (cpuFill && cpuText) {
            cpuFill.style.width = `${metrics.cpu_usage_pct}%`;
            cpuText.textContent = `${Math.round(metrics.cpu_usage_pct)}%`;
        }
        
        const ramFill = document.getElementById("metric-ram-fill");
        const ramText = document.getElementById("metric-ram-text");
        if (ramFill && ramText) {
            ramFill.style.width = `${metrics.ram_usage_pct}%`;
            ramText.textContent = `${Math.round(metrics.ram_usage_pct)}%`;
        }
        
        // Detailed system status panel
        const sysCpuFill = document.getElementById("sys-cpu-fill");
        const sysCpuText = document.getElementById("sys-cpu-text");
        if (sysCpuFill && sysCpuText) {
            sysCpuFill.style.width = `${metrics.cpu_usage_pct}%`;
            sysCpuText.textContent = `${Math.round(metrics.cpu_usage_pct)}%`;
        }
        
        const sysRamFill = document.getElementById("sys-ram-fill");
        const sysRamText = document.getElementById("sys-ram-text");
        if (sysRamFill && sysRamText) {
            sysRamFill.style.width = `${metrics.ram_usage_pct}%`;
            sysRamText.textContent = `${Math.round(metrics.ram_usage_pct)}%`;
        }
        
        // 3. Database Stats Panel
        const dbStats = metrics.database_stats;
        if (dbStats && !dbStats.error) {
            const elChunks = document.getElementById("db-chunk-count");
            if (elChunks) elChunks.textContent = dbStats.document_chunks;
            
            const elUsers = document.getElementById("db-user-count");
            if (elUsers) elUsers.textContent = dbStats.users;
            
            const elMsgs = document.getElementById("db-message-count");
            if (elMsgs) elMsgs.textContent = dbStats.messages;
            
            const elMat = document.getElementById("db-material-count");
            if (elMat) elMat.textContent = dbStats.materials;
        }
        
        // 4. Ollama Status
        const ollamaBadge = document.getElementById("ollama-status-badge");
        if (ollamaBadge) {
            if (metrics.ollama.status === "Online") {
                ollamaBadge.className = "status-pill online";
                ollamaBadge.textContent = "Ollama Active";
            } else {
                ollamaBadge.className = "status-pill offline";
                ollamaBadge.textContent = "Ollama Offline";
            }
        }
        
        const latencyEl = document.getElementById("metric-latency-text");
        if (latencyEl) {
            latencyEl.textContent = metrics.ollama.latency_ms !== -1 
                ? `${metrics.ollama.latency_ms} ms` 
                : "Offline";
        }
        
        const modelEl = document.getElementById("metric-model-text");
        if (modelEl) {
            modelEl.textContent = metrics.ollama.models.length > 0 
                ? metrics.ollama.models.join(", ") 
                : "None Loaded";
        }
        
    } catch (err) {
        console.error("Error fetching system resource metrics:", err);
    }
}

// Student Chat Logs Review
async function viewChatReview(sessionId, studentName, title) {
    document.getElementById("review-chat-title").textContent = `Chat Review: ${studentName}`;
    document.getElementById("review-chat-subtitle").textContent = `Topic: "${title}"`;
    
    const messagesContainer = document.getElementById("review-chat-messages-container");
    messagesContainer.innerHTML = `<div style="text-align: center; color: var(--text-secondary); width:100%;">Loading chat log...</div>`;
    
    document.getElementById("chat-review-overlay").classList.remove("hidden");
    
    try {
        const response = await fetch(`${API_URL}/sessions/${sessionId}/messages`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        const messages = await response.json();
        
        if (messages.length === 0) {
            messagesContainer.innerHTML = `<div style="text-align: center; color: var(--text-secondary); width:100%;">No messages in this tutoring session.</div>`;
            return;
        }
        
        messagesContainer.innerHTML = messages.map(m => `
            <div class="msg ${m.sender}">
                <div style="font-size: 0.72rem; color: rgba(255,255,255,0.4); margin-bottom: 5px;">
                    ${m.sender === 'student' ? '🧑‍🎓 Student' : '🎓 AI Tutor'} • ${new Date(m.timestamp).toLocaleTimeString()}
                </div>
                <div>${formatMessageContent(m.content)}</div>
            </div>
        `).join("");
        
    } catch (err) {
        messagesContainer.innerHTML = `<div style="text-align: center; color: var(--danger); width:100%;">Failed to load messages: ${err.message}</div>`;
    }
}

function closeChatReview() {
    document.getElementById("chat-review-overlay").classList.add("hidden");
}

// Text Formatter (Minimal Markdown rendering helper)
function formatMessageContent(content) {
    if (!content) return "";
    let html = content;
    // Replace newlines
    html = html.replace(/\n/g, "<br>");
    return html;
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
