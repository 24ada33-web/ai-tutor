let graphData = { nodes: [], links: [] };
let canvas = null;
let ctx = null;
let tooltip = null;

// Panning and Zooming State
let transform = { x: 0, y: 0, k: 1 };
let isDraggingCanvas = false;
let startDragOffset = { x: 0, y: 0 };

// Selected/Hovered Node State
let hoveredNode = null;
let draggedNode = null;

// Simulation loop parameters
let animationFrameId = null;
const forceStrength = {
    repulsion: 800,
    attraction: 0.08,
    friction: 0.85
};

window.loadNetworkGraph = async function(materialId) {
    canvas = document.getElementById("graph-canvas");
    tooltip = document.getElementById("tooltip");
    if (!canvas) return;
    
    ctx = canvas.getContext("2d");
    
    // Resize canvas to fill parent container
    resizeCanvas();
    
    // Clear simulation if already running
    if (animationFrameId) {
        cancelAnimationFrame(animationFrameId);
    }
    
    // Bind canvas event listeners
    setupGraphEventListeners();
    
    try {
        const response = await fetch(`${API_URL}/materials/${materialId}/graph`, {
            headers: { "Authorization": `Bearer ${token}` }
        });
        graphData = await response.json();
        
        if (graphData.nodes.length === 0) {
            drawEmptyState("No concepts found in this document yet.");
            return;
        }
        
        // Initialize positions randomly near the center
        const width = canvas.width;
        const height = canvas.height;
        
        graphData.nodes.forEach(node => {
            node.x = width / 2 + (Math.random() - 0.5) * 200;
            node.y = height / 2 + (Math.random() - 0.5) * 200;
            node.vx = 0;
            node.vy = 0;
            node.radius = node.size || 15;
        });
        
        // Center view
        transform = { x: 0, y: 0, k: 1 };
        
        // Start physical simulation loop
        runSimulationLoop();
        
    } catch (err) {
        console.error("Error loading network graph:", err);
        drawEmptyState("Failed to load Knowledge Graph.");
    }
};

function resizeCanvas() {
    if (!canvas) return;
    const rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width;
    canvas.height = rect.height;
}

function drawEmptyState(text) {
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.font = "14px Outfit, sans-serif";
    ctx.fillStyle = "#a0a0ba";
    ctx.textAlign = "center";
    ctx.fillText(text, canvas.width / 2, canvas.height / 2);
}

function resetGraphView() {
    transform = { x: 0, y: 0, k: 1 };
}

// =====================================================================
// Physics Simulation Engine (Force-directed layout)
// =====================================================================
function runSimulationLoop() {
    if (!canvas || graphData.nodes.length === 0) return;
    
    // 1. Apply physical forces
    applyForces();
    
    // 2. Clear & Draw Graph
    drawGraph();
    
    animationFrameId = requestAnimationFrame(runSimulationLoop);
}

function applyForces() {
    const nodes = graphData.nodes;
    const links = graphData.links;
    const numNodes = nodes.length;
    
    // Attraction force (pull linked nodes together)
    links.forEach(link => {
        const sourceNode = nodes.find(n => n.id === link.source);
        const targetNode = nodes.find(n => n.id === link.target);
        
        if (sourceNode && targetNode) {
            const dx = targetNode.x - sourceNode.x;
            const dy = targetNode.y - sourceNode.y;
            const dist = Math.sqrt(dx * dx + dy * dy) || 1.0;
            
            // Hooke's Law spring pull force
            const force = (dist - 100) * forceStrength.attraction;
            const fx = (dx / dist) * force;
            const fy = (dy / dist) * force;
            
            sourceNode.vx += fx;
            sourceNode.vy += fy;
            targetNode.vx -= fx;
            targetNode.vy -= fy;
        }
    });
    
    // Repulsion force (push all nodes away from each other)
    for (let i = 0; i < numNodes; i++) {
        for (let j = i + 1; j < numNodes; j++) {
            const n1 = nodes[i];
            const n2 = nodes[j];
            
            const dx = n2.x - n1.x;
            const dy = n2.y - n1.y;
            const dist = Math.sqrt(dx * dx + dy * dy) || 1.0;
            
            if (dist < 300) {
                // Coulomb's Law repulsion
                const force = forceStrength.repulsion / (dist * dist);
                const fx = (dx / dist) * force;
                const fy = (dy / dist) * force;
                
                n1.vx -= fx;
                n1.vy -= fy;
                n2.vx += fx;
                n2.vy += fy;
            }
        }
        
        // Soft pull toward the screen center to keep clusters aligned
        const centerPull = 0.005;
        const cx = canvas.width / 2;
        const cy = canvas.height / 2;
        nodes[i].vx += (cx - nodes[i].x) * centerPull;
        nodes[i].vy += (cy - nodes[i].y) * centerPull;
    }
    
    // Update coordinates using friction
    nodes.forEach(node => {
        if (node === draggedNode) return; // Keep stationary if being dragged
        
        node.x += node.vx;
        node.y += node.vy;
        
        node.vx *= forceStrength.friction;
        node.vy *= forceStrength.friction;
    });
}

function drawGraph() {
    if (!ctx) return;
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    ctx.save();
    
    // Apply pan/zoom transformations
    ctx.translate(transform.x, transform.y);
    ctx.scale(transform.k, transform.k);
    
    // 1. Draw Links
    graphData.links.forEach(link => {
        const sourceNode = graphData.nodes.find(n => n.id === link.source);
        const targetNode = graphData.nodes.find(n => n.id === link.target);
        
        if (sourceNode && targetNode) {
            ctx.beginPath();
            ctx.moveTo(sourceNode.x, sourceNode.y);
            ctx.lineTo(targetNode.x, targetNode.y);
            const isLightTheme = document.body.classList.contains("light-theme");
            ctx.strokeStyle = isLightTheme ? "rgba(255, 107, 53, 0.18)" : "rgba(255, 255, 255, 0.07)";
            ctx.lineWidth = 1.5;
            ctx.stroke();
        }
    });
    
    // 2. Draw Nodes
    const isLightTheme = document.body.classList.contains("light-theme");
    graphData.nodes.forEach(node => {
        const isHovered = (node === hoveredNode);
        
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.radius, 0, 2 * Math.PI);
        
        // Node Fill Gradient
        const grad = ctx.createRadialGradient(node.x, node.y, 2, node.x, node.y, node.radius);
        if (isLightTheme) {
            if (isHovered) {
                grad.addColorStop(0, "#ff9f1c"); // yellow-orange
                grad.addColorStop(1, "#ff6b35"); // bright orange
            } else {
                grad.addColorStop(0, "#ff6b35"); // bright orange
                grad.addColorStop(1, "#f77f00"); // dark orange
            }
        } else {
            if (isHovered) {
                grad.addColorStop(0, "#00f5d4");
                grad.addColorStop(1, "#9d4edd");
            } else {
                grad.addColorStop(0, "#9d4edd");
                grad.addColorStop(1, "#5a189a");
            }
        }
        
        ctx.fillStyle = grad;
        ctx.fill();
        
        // Border ring
        ctx.strokeStyle = isHovered ? (isLightTheme ? "#ff6b35" : "#ffffff") : (isLightTheme ? "rgba(255, 107, 53, 0.25)" : "rgba(255, 255, 255, 0.15)");
        ctx.lineWidth = isHovered ? 2 : 1;
        ctx.stroke();
        
        // Node labels
        ctx.fillStyle = isHovered ? (isLightTheme ? "#e85d04" : "#ffffff") : (isLightTheme ? "#5e5e6e" : "#a0a0ba");
        ctx.font = isHovered ? "bold 11px Outfit, sans-serif" : "9px Outfit, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(node.label, node.x, node.y + node.radius + 13);
    });
    
    ctx.restore();
}

// =====================================================================
// Interactive Events (Click, Pan, Zoom, Hover, Tooltip)
// =====================================================================
function setupGraphEventListeners() {
    canvas.addEventListener("mousedown", handleMouseDown);
    canvas.addEventListener("mousemove", handleMouseMove);
    canvas.addEventListener("mouseup", handleMouseUp);
    canvas.addEventListener("wheel", handleWheel, { passive: false });
    window.addEventListener("resize", resizeCanvas);
}

// Screen position to node relative coordinate mapper
function getMousePos(e) {
    const rect = canvas.getBoundingClientRect();
    const screenX = e.clientX - rect.left;
    const screenY = e.clientY - rect.top;
    
    // Reverse transform to find physics coordinates
    const graphX = (screenX - transform.x) / transform.k;
    const graphY = (screenY - transform.y) / transform.k;
    
    return { screenX, screenY, graphX, graphY };
}

function handleMouseDown(e) {
    const pos = getMousePos(e);
    
    // Check if clicked a node
    const node = findNodeAt(pos.graphX, pos.graphY);
    if (node) {
        draggedNode = node;
        isDraggingCanvas = false;
    } else {
        isDraggingCanvas = true;
        startDragOffset = { x: e.clientX - transform.x, y: e.clientY - transform.y };
    }
}

function handleMouseMove(e) {
    const pos = getMousePos(e);
    
    if (draggedNode) {
        // Dragging a node updates its position directly
        draggedNode.x = pos.graphX;
        draggedNode.y = pos.graphY;
        draggedNode.vx = 0;
        draggedNode.vy = 0;
    } else if (isDraggingCanvas) {
        // Dragging the canvas pans the viewport
        transform.x = e.clientX - startDragOffset.x;
        transform.y = e.clientY - startDragOffset.y;
    } else {
        // Update hovered node
        const node = findNodeAt(pos.graphX, pos.graphY);
        if (node !== hoveredNode) {
            hoveredNode = node;
            
            if (node) {
                showTooltip(node, pos.screenX, pos.screenY);
            } else {
                hideTooltip();
            }
        }
    }
}

function handleMouseUp(e) {
    if (draggedNode) {
        // Click on a node to ask about it!
        const dx = e.clientX - startDragOffset.x;
        const dy = e.clientY - startDragOffset.y;
        
        // If it was a quick click rather than a long drag
        if (draggedNode) {
            initiateNodeQuery(draggedNode.label);
        }
        draggedNode = null;
    }
    isDraggingCanvas = false;
}

function handleWheel(e) {
    e.preventDefault();
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    
    // Zoom factor
    const zoomIntensity = 0.05;
    let factor = e.deltaY < 0 ? (1 + zoomIntensity) : (1 - zoomIntensity);
    
    // Constrain Zoom
    const newK = Math.min(3, Math.max(0.4, transform.k * factor));
    factor = newK / transform.k;
    
    // Zoom relative to mouse pointer position
    transform.x = mouseX - (mouseX - transform.x) * factor;
    transform.y = mouseY - (mouseY - transform.y) * factor;
    transform.k = newK;
}

function findNodeAt(x, y) {
    return graphData.nodes.find(node => {
        const dx = node.x - x;
        const dy = node.y - y;
        return (dx * dx + dy * dy) < (node.radius * node.radius);
    });
}

function showTooltip(node, x, y) {
    tooltip.innerHTML = `<strong>🔮 ${node.label}</strong><p style="margin-top:4px; font-size:0.75rem; color:#a0a0ba;">${node.description}</p>`;
    tooltip.style.left = `${x + 15}px`;
    tooltip.style.top = `${y + 15}px`;
    tooltip.style.display = "block";
}

function hideTooltip() {
    tooltip.style.display = "none";
}

// Clicks on a node will paste a question about that concept in the chat!
function initiateNodeQuery(concept) {
    const inputEl = document.getElementById("chat-text-input");
    if (!inputEl || inputEl.disabled) return;
    
    inputEl.value = `Explain the concept of "${concept}" in detail based on the text.`;
    inputEl.focus();
}
