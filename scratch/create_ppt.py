import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    # Use widescreen ratio (16:9)
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # ----------------------------------------------------
    # Styling Palette & Helpers
    # ----------------------------------------------------
    COLOR_BG_LIGHT = RGBColor(248, 250, 252) # Slate-50 (Very light gray)
    COLOR_BG_DARK = RGBColor(15, 23, 42)     # Slate-900 (Dark Slate)
    
    COLOR_TEXT_DARK = RGBColor(30, 41, 59)   # Slate-800
    COLOR_TEXT_LIGHT = RGBColor(241, 245, 249) # Slate-100
    COLOR_TEXT_MUTED = RGBColor(100, 116, 139) # Slate-500
    
    COLOR_ACCENT_ORANGE = RGBColor(255, 107, 53) # Primary App Orange
    COLOR_BORDER_ORANGE = RGBColor(255, 159, 28) # Secondary Accent Orange
    
    FONT_TITLE = "Arial"
    FONT_BODY = "Arial"
    
    blank_layout = prs.slide_layouts[6] # Entirely blank layout to prevent template overlap
    
    def set_slide_background(slide, color):
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def add_title_header(slide, title_text):
        # Draw a small orange accent block on the left
        shape = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE, 
            Inches(0.75), Inches(0.6), Inches(0.15), Inches(0.6)
        )
        shape.fill.solid()
        shape.fill.fore_color.rgb = COLOR_ACCENT_ORANGE
        shape.line.color.rgb = COLOR_ACCENT_ORANGE
        
        # Add Title text box
        title_box = slide.shapes.add_textbox(Inches(1.0), Inches(0.55), Inches(11.5), Inches(0.7))
        tf = title_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.name = FONT_TITLE
        p.font.size = Pt(36)
        p.font.bold = True
        p.font.color.rgb = COLOR_TEXT_DARK

    # ====================================================
    # SLIDE 1: Title Page / Team Info (Dark Theme)
    # ====================================================
    slide_1 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_1, COLOR_BG_DARK)
    
    # Large Logo block / Subtitle wrapper
    title_box = slide_1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.3), Inches(2.5))
    tf = title_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    p = tf.paragraphs[0]
    p.text = "EduVerse AI"
    p.font.name = FONT_TITLE
    p.font.size = Pt(64)
    p.font.bold = True
    p.font.color.rgb = COLOR_TEXT_LIGHT
    
    p2 = tf.add_paragraph()
    p2.text = "Private, Local AI-Powered Multimodal Tutoring Companion"
    p2.font.name = FONT_BODY
    p2.font.size = Pt(22)
    p2.font.color.rgb = COLOR_ACCENT_ORANGE
    p2.space_before = Pt(12)
    
    # Team Info text block
    team_box = slide_1.shapes.add_textbox(Inches(1.0), Inches(4.5), Inches(11.3), Inches(2.0))
    tf_team = team_box.text_frame
    tf_team.word_wrap = True
    tf_team.margin_left = tf_team.margin_top = tf_team.margin_right = tf_team.margin_bottom = 0
    
    p_team_header = tf_team.paragraphs[0]
    p_team_header.text = "PROJECT PRESENTATION"
    p_team_header.font.name = FONT_BODY
    p_team_header.font.size = Pt(14)
    p_team_header.font.bold = True
    p_team_header.font.color.rgb = COLOR_TEXT_MUTED
    
    p_members = tf_team.add_paragraph()
    p_members.text = "Team Members:\n• Mugunthan M           • Thanigaivelan R\n• Lishapriya V             • Rithanya M"
    p_members.font.name = FONT_BODY
    p_members.font.size = Pt(16)
    p_members.font.color.rgb = COLOR_TEXT_LIGHT
    p_members.space_before = Pt(8)

    # ====================================================
    # SLIDE 2: Problem Statement (Light Theme)
    # ====================================================
    slide_2 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_2, COLOR_BG_LIGHT)
    add_title_header(slide_2, "Problem Statement")
    
    # Two columns layout
    col_width = Inches(5.6)
    col_gap = Inches(0.5)
    
    # Left Column: The Comprehension & Resource Gap
    left_col = slide_2.shapes.add_textbox(Inches(0.75), Inches(1.8), col_width, Inches(5.0))
    tf_l = left_col.text_frame
    tf_l.word_wrap = True
    tf_l.margin_left = tf_l.margin_top = tf_l.margin_right = tf_l.margin_bottom = 0
    
    p_l1 = tf_l.paragraphs[0]
    p_l1.text = "⚠️ Comprehension Challenges"
    p_l1.font.name = FONT_TITLE
    p_l1.font.size = Pt(20)
    p_l1.font.bold = True
    p_l1.font.color.rgb = COLOR_ACCENT_ORANGE
    
    p_l2 = tf_l.add_paragraph()
    p_l2.text = "Students often face difficulties understanding concepts even after attending classes or reading study materials."
    p_l2.font.name = FONT_BODY
    p_l2.font.size = Pt(16)
    p_l2.font.color.rgb = COLOR_TEXT_DARK
    p_l2.space_before = Pt(8)
    
    p_l3 = tf_l.add_paragraph()
    p_l3.text = "⚠️ Limitations of Static Material"
    p_l3.font.name = FONT_TITLE
    p_l3.font.size = Pt(20)
    p_l3.font.bold = True
    p_l3.font.color.rgb = COLOR_ACCENT_ORANGE
    p_l3.space_before = Pt(24)
    
    p_l4 = tf_l.add_paragraph()
    p_l4.text = "Traditional learning resources are static and cannot adapt explanations based on a learner's knowledge level, learning style, or misconceptions."
    p_l4.font.name = FONT_BODY
    p_l4.font.size = Pt(16)
    p_l4.font.color.rgb = COLOR_TEXT_DARK
    p_l4.space_before = Pt(8)

    # Right Column: The Intelligent Solution Needed
    right_col = slide_2.shapes.add_textbox(Inches(0.75) + col_width + col_gap, Inches(1.8), col_width, Inches(5.0))
    tf_r = right_col.text_frame
    tf_r.word_wrap = True
    tf_r.margin_left = tf_r.margin_top = tf_r.margin_right = tf_r.margin_bottom = 0
    
    p_r1 = tf_r.paragraphs[0]
    p_r1.text = "💡 Interactive & Multimodal Guidance"
    p_r1.font.name = FONT_TITLE
    p_r1.font.size = Pt(20)
    p_r1.font.bold = True
    p_r1.font.color.rgb = COLOR_ACCENT_ORANGE
    
    p_r2 = tf_r.add_paragraph()
    p_r2.text = "An intelligent academic assistant capable of answering questions, providing alternative explanations, generating examples, creating visual aids, and interacting through both voice and text can significantly improve learning outcomes."
    p_r2.font.name = FONT_BODY
    p_r2.font.size = Pt(16)
    p_r2.font.color.rgb = COLOR_TEXT_DARK
    p_r2.space_before = Pt(8)
    
    p_r3 = tf_r.add_paragraph()
    p_r3.text = "💡 Next-Gen Pedagogical Systems"
    p_r3.font.name = FONT_TITLE
    p_r3.font.size = Pt(20)
    p_r3.font.bold = True
    p_r3.font.color.rgb = COLOR_ACCENT_ORANGE
    p_r3.space_before = Pt(20)
    
    p_r4 = tf_r.add_paragraph()
    p_r4.text = "The next generation of educational assistants should not only answer questions but also teach concepts using multiple pedagogical approaches and multimodal content."
    p_r4.font.name = FONT_BODY
    p_r4.font.size = Pt(16)
    p_r4.font.color.rgb = COLOR_TEXT_DARK
    p_r4.space_before = Pt(8)

    # ====================================================
    # SLIDE 3: Objective (Light Theme)
    # ====================================================
    slide_3 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_3, COLOR_BG_LIGHT)
    add_title_header(slide_3, "Objective")
    
    obj_box = slide_3.shapes.add_textbox(Inches(0.75), Inches(1.8), Inches(11.833), Inches(5.0))
    tf_obj = obj_box.text_frame
    tf_obj.word_wrap = True
    tf_obj.margin_left = tf_obj.margin_top = tf_obj.margin_right = tf_obj.margin_bottom = 0
    
    objectives = [
        ("Deploy a 100% Local AI Ecosystem", "Build an offline-first learning system that runs local open-source Large Language Models (LLMs) on standard consumer-grade computer hardware without internet dependencies."),
        ("Implement a Private RAG Engine", "Develop a local vector search engine using NumPy and SQLite to query uploaded course materials securely, ensuring zero telemetry, cloud database costs, or external API leaks."),
        ("Develop Interactive Concept Relationships", "Automatically construct a physics-based visual graph that dynamically extracts keyword links from study notes, helping students visualize the connection between course modules."),
        ("Support Natural Multimodal Interactions", "Integrate native browser-based voice inputs (Speech-to-Text) and audio guidelines (Text-to-Speech) to create a conversational, hands-free study lounge experience."),
        ("Offer Tailored Pedagogical Methodologies", "Introduce Socratic and exam-practice modes that mimic real-world tutor guidance by questioning and evaluating responses instead of just showing copy-paste solutions.")
    ]
    
    for idx, (title, desc) in enumerate(objectives):
        p = tf_obj.add_paragraph() if idx > 0 else tf_obj.paragraphs[0]
        p.text = f"🎯  {title}: "
        p.font.name = FONT_TITLE
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT_ORANGE
        if idx > 0:
            p.space_before = Pt(18)
            
        run = p.add_run()
        run.text = desc
        run.font.name = FONT_BODY
        run.font.size = Pt(16)
        run.font.bold = False
        run.font.color.rgb = COLOR_TEXT_DARK

    # ====================================================
    # SLIDE 4: Key Features (Light Theme)
    # ====================================================
    slide_4 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_4, COLOR_BG_LIGHT)
    add_title_header(slide_4, "Key Features")
    
    # 3 Column Card Layout
    card_w = Inches(3.6)
    card_h = Inches(4.5)
    card_gap = Inches(0.5)
    
    features = [
        ("📁 Local Library & RAG Study", 
         "• Drag & drop ingestion for PDF, DOCX, TXT, and Markdown files.\n"
         "• Smart text chunking splits documents to fit local memory contexts.\n"
         "• Live Focus Selector switches search contexts instantly between files."),
        ("🧠 Visual Mind-Map Graph", 
         "• Physics-based canvas cluster renders key nouns and associations.\n"
         "• Nodes push away and links pull together to map concepts naturally.\n"
         "• Zoom, pan, and drag nodes to interact with syllabus structures."),
        ("🎙️ Voice Tutoring Lounge", 
         "• Speech-to-text recognition enables natural spoken queries.\n"
         "• Text-to-speech engine speaks tutor replies aloud with speed slider.\n"
         "• Adaptive pedagogical modes change AI guidelines in real-time.")
    ]
    
    for idx, (title, content) in enumerate(features):
        x = Inches(0.75) + idx * (card_w + card_gap)
        y = Inches(1.8)
        
        # Add background panel card
        card_bg = slide_4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, card_w, card_h)
        card_bg.fill.solid()
        card_bg.fill.fore_color.rgb = RGBColor(255, 255, 255)
        card_bg.line.color.rgb = RGBColor(226, 232, 240)
        
        # Add text box inside the card
        tb = slide_4.shapes.add_textbox(x + Inches(0.2), y + Inches(0.2), card_w - Inches(0.4), card_h - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_TITLE
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT_ORANGE
        p.alignment = PP_ALIGN.CENTER
        
        p_desc = tf.add_paragraph()
        p_desc.text = content
        p_desc.font.name = FONT_BODY
        p_desc.font.size = Pt(14)
        p_desc.font.color.rgb = COLOR_TEXT_DARK
        p_desc.space_before = Pt(16)
        p_desc.line_spacing = 1.3

    # ====================================================
    # SLIDE 5: Architecture (Light Theme)
    # ====================================================
    slide_5 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_5, COLOR_BG_LIGHT)
    add_title_header(slide_5, "Architecture")
    
    col_w = Inches(5.6)
    
    # Left Column - Core Stack
    tb_l = slide_5.shapes.add_textbox(Inches(0.75), Inches(1.8), col_w, Inches(5.0))
    tf_l = tb_l.text_frame
    tf_l.word_wrap = True
    tf_l.margin_left = tf_l.margin_top = tf_l.margin_right = tf_l.margin_bottom = 0
    
    p = tf_l.paragraphs[0]
    p.text = "⚙️  Decoupled Full-Stack Architecture"
    p.font.name = FONT_TITLE
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_ACCENT_ORANGE
    
    points_l = [
        "**Python FastAPI:** Core router handles authentication, document uploads, embeddings creation, database logging, and system metrics reporting.",
        "**Glassmorphic Frontend:** Ultra-modern Vanilla HTML5, CSS3, and JavaScript interface containing custom theme toggle and dynamic panel layouts.",
        "**Integrated Telemetry:** Backend utilizes the Python `psutil` library to feed real-time hardware status metrics (CPU/RAM load) directly into the UI dashboard."
    ]
    for pt in points_l:
        p = tf_l.add_paragraph()
        p.space_before = Pt(14)
        p.font.name = FONT_BODY
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT_DARK
        
        parts = pt.split("**")
        if len(parts) == 3:
            r1 = p.add_run()
            r1.text = parts[1]
            r1.font.bold = True
            r2 = p.add_run()
            r2.text = parts[2]
            r2.font.bold = False

    # Right Column - Data & AI
    tb_r = slide_5.shapes.add_textbox(Inches(0.75) + col_w + col_gap, Inches(1.8), col_w, Inches(5.0))
    tf_r = tb_r.text_frame
    tf_r.word_wrap = True
    tf_r.margin_left = tf_r.margin_top = tf_r.margin_right = tf_r.margin_bottom = 0
    
    p = tf_r.paragraphs[0]
    p.text = "🧠  Local RAG & Inference Pipeline"
    p.font.name = FONT_TITLE
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLOR_ACCENT_ORANGE
    
    points_r = [
        "**Ollama Engine API:** Handles server-side local model loading and vector requests directly on localhost port 11434.",
        "**SQLite Vector & Text Store:** Maintains indexed document vectors (4096 dimensions), chat history lines, active tokens, and generated tests.",
        "**NumPy Similarity Engine:** Computes cosine similarity math over high-dimensional vector arrays in memory for fast retrieval times.",
        "**RTX 3050 CUDA Acceleration:** Direct integration with NVIDIA GPU cores using CUDA v12 to run models 10x faster than CPU inference."
    ]
    for pt in points_r:
        p = tf_r.add_paragraph()
        p.space_before = Pt(12)
        p.font.name = FONT_BODY
        p.font.size = Pt(14)
        p.font.color.rgb = COLOR_TEXT_DARK
        
        parts = pt.split("**")
        if len(parts) == 3:
            r1 = p.add_run()
            r1.text = parts[1]
            r1.font.bold = True
            r2 = p.add_run()
            r2.text = parts[2]
            r2.font.bold = False

    # ====================================================
    # SLIDE 6: Solution (Light Theme)
    # ====================================================
    slide_6 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_6, COLOR_BG_LIGHT)
    add_title_header(slide_6, "Solution")
    
    tb_sol = slide_6.shapes.add_textbox(Inches(0.75), Inches(1.8), Inches(11.833), Inches(5.0))
    tf_sol = tb_sol.text_frame
    tf_sol.word_wrap = True
    tf_sol.margin_left = tf_sol.margin_top = tf_sol.margin_right = tf_sol.margin_bottom = 0
    
    sols = [
        ("Private Personal AI Tutor", "EduVerse AI provides each student with a privately-hosted digital tutoring environment. All syllabus contents and student inputs are processed locally on the host computer, ensuring absolute privacy."),
        ("No Cost Operations", "By leveraging local models, the application functions completely free of cost. There are no monthly API charges or subscriptions, making high-end AI tutoring accessible to anyone with a computer."),
        ("Optimized for Laptops", "The project features a dynamic model switcher that automatically detects and runs lightweight models like Gemma3:1B. This allows it to run smoothly on laptop CPUs or low-VRAM graphics cards."),
        ("Interactive Learning", "Features a visual physics graph that maps term links and Socratic mode instructions that question the student, turning reading into a highly engaging, interactive conversation.")
    ]
    
    for idx, (title, desc) in enumerate(sols):
        p = tf_sol.add_paragraph() if idx > 0 else tf_sol.paragraphs[0]
        p.text = f"✅  {title}: "
        p.font.name = FONT_TITLE
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT_ORANGE
        if idx > 0:
            p.space_before = Pt(18)
            
        run = p.add_run()
        run.text = desc
        run.font.name = FONT_BODY
        run.font.size = Pt(16)
        run.font.color.rgb = COLOR_TEXT_DARK

    # ====================================================
    # SLIDE 7: AI Features (Light Theme)
    # ====================================================
    slide_7 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_7, COLOR_BG_LIGHT)
    add_title_header(slide_7, "AI Features")
    
    tb_ai = slide_7.shapes.add_textbox(Inches(0.75), Inches(1.8), Inches(11.833), Inches(5.0))
    tf_ai = tb_ai.text_frame
    tf_ai.word_wrap = True
    tf_ai.margin_left = tf_ai.margin_top = tf_ai.margin_right = tf_ai.margin_bottom = 0
    
    ai_feats = [
        ("Dynamic Model Selection", "Allows students to hot-swap AI models on the fly (e.g., Llama3:8B for complex deep research vs. Gemma3:1B for instant CPU replies). The frontend persists this to localStorage and routes it automatically."),
        ("Automatic MCQ Assessment Generator", "Select any material and trigger the LLM to read chunks and compile 5 unique multiple-choice questions with 4 options, a correct index, and descriptive answers. Grade checks are run in the backend."),
        ("Socratic & Practice Pedagogy System", "Rather than immediately returning direct answers, Socratic Mode forces the AI to check relevant chunks, generate hints, and ask guiding questions, training logic rather than memorization."),
        ("Embedded Similarity Matching (RAG)", "Generates high-dimensional embedding vectors for all uploaded texts. A cosine similarity matrix is computed during queries, grounding the model only to facts inside your files.")
    ]
    
    for idx, (title, desc) in enumerate(ai_feats):
        p = tf_ai.add_paragraph() if idx > 0 else tf_ai.paragraphs[0]
        p.text = f"🤖  {title}: "
        p.font.name = FONT_TITLE
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT_ORANGE
        if idx > 0:
            p.space_before = Pt(18)
            
        run = p.add_run()
        run.text = desc
        run.font.name = FONT_BODY
        run.font.size = Pt(16)
        run.font.color.rgb = COLOR_TEXT_DARK

    # ====================================================
    # SLIDE 8: Advantages (Light Theme)
    # ====================================================
    slide_8 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_8, COLOR_BG_LIGHT)
    add_title_header(slide_8, "Advantages")
    
    tb_adv = slide_8.shapes.add_textbox(Inches(0.75), Inches(1.8), Inches(11.833), Inches(5.0))
    tf_adv = tb_adv.text_frame
    tf_adv.word_wrap = True
    tf_adv.margin_left = tf_adv.margin_top = tf_adv.margin_right = tf_adv.margin_bottom = 0
    
    advs = [
        ("Data Sovereignty & Privacy", "No document or chat data is sent to external clouds. Perfect for secure learning environments, company assets, or private school syllabi."),
        ("Cost Efficiency", "Zero subscription bills. Running local models like Gemma or Llama on consumer devices means there are no ongoing operational server charges."),
        ("Internet Independence", "The RAG similarity, local vector store, and AI generation execute fully locally. Ideal for offline study, rural schools, and transit settings."),
        ("Instant GPU Acceleration", "NVIDIA CUDA integration ensures that generation is fast and lightweight, making local models run smoothly at low latency.")
    ]
    
    for idx, (title, desc) in enumerate(advs):
        p = tf_adv.add_paragraph() if idx > 0 else tf_adv.paragraphs[0]
        p.text = f"🌟  {title}: "
        p.font.name = FONT_TITLE
        p.font.size = Pt(18)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT_ORANGE
        if idx > 0:
            p.space_before = Pt(18)
            
        run = p.add_run()
        run.text = desc
        run.font.name = FONT_BODY
        run.font.size = Pt(16)
        run.font.color.rgb = COLOR_TEXT_DARK

    # ====================================================
    # SLIDE 9: Technologies Used (Light Theme)
    # ====================================================
    slide_9 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_9, COLOR_BG_LIGHT)
    add_title_header(slide_9, "Technologies Used")
    
    # 4 column layout
    tech_col_w = Inches(2.7)
    tech_col_gap = Inches(0.3)
    
    techs = [
        ("🐍 Backend Core", 
         "• **Python**\n"
         "• **FastAPI**\n"
         "• **Uvicorn**\n"
         "• **psutil** (telemetry)\n"
         "• **Requests**"),
        ("💾 Database & Math", 
         "• **SQLite** (vector store)\n"
         "• **NumPy** (math calculations)\n"
         "• **PyPDF** (PDF parser)\n"
         "• **python-docx** (Word parsing)"),
        ("🎨 Web Interface", 
         "• **HTML5 & Vanilla CSS3**\n"
         "• **Vanilla ES6 JS**\n"
         "• **HTML5 Canvas** (Mind Map)\n"
         "• **Mermaid.js** (AI diagrams)"),
        ("🤖 Local LLM Engine", 
         "• **Ollama API**\n"
         "• **NVIDIA CUDA v12**\n"
         "• **Llama3 (8B)** (Meta)\n"
         "• **Gemma3 (1B)** (Google)")
    ]
    
    for idx, (title, content) in enumerate(techs):
        x = Inches(0.75) + idx * (tech_col_w + tech_col_gap)
        y = Inches(1.8)
        
        # Add background panel card
        card_bg = slide_9.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, tech_col_w, card_h)
        card_bg.fill.solid()
        card_bg.fill.fore_color.rgb = RGBColor(255, 255, 255)
        card_bg.line.color.rgb = RGBColor(226, 232, 240)
        
        # Add text box inside the card
        tb = slide_9.shapes.add_textbox(x + Inches(0.15), y + Inches(0.2), tech_col_w - Inches(0.3), card_h - Inches(0.4))
        tf = tb.text_frame
        tf.word_wrap = True
        
        p = tf.paragraphs[0]
        p.text = title
        p.font.name = FONT_TITLE
        p.font.size = Pt(17)
        p.font.bold = True
        p.font.color.rgb = COLOR_ACCENT_ORANGE
        p.alignment = PP_ALIGN.CENTER
        
        lines = content.split("\n")
        for line in lines:
            p_desc = tf.add_paragraph()
            p_desc.space_before = Pt(8)
            p_desc.font.name = FONT_BODY
            p_desc.font.size = Pt(13)
            p_desc.font.color.rgb = COLOR_TEXT_DARK
            
            parts = line.split("**")
            if len(parts) == 3:
                r1 = p_desc.add_run()
                r1.text = parts[0] + parts[1]
                r1.font.bold = True
                r2 = p_desc.add_run()
                r2.text = parts[2]
                r2.font.bold = False
            else:
                p_desc.text = line

    # ====================================================
    # SLIDE 10: Thank You (Dark Theme)
    # ====================================================
    slide_10 = prs.slides.add_slide(blank_layout)
    set_slide_background(slide_10, COLOR_BG_DARK)
    
    # Large Logo block / Subtitle wrapper
    title_box = slide_10.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.3), Inches(2.5))
    tf = title_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    
    p = tf.paragraphs[0]
    p.text = "Thank You!"
    p.font.name = FONT_TITLE
    p.font.size = Pt(72)
    p.font.bold = True
    p.font.color.rgb = COLOR_TEXT_LIGHT
    
    p2 = tf.add_paragraph()
    p2.text = "Questions & Answers"
    p2.font.name = FONT_BODY
    p2.font.size = Pt(28)
    p2.font.color.rgb = COLOR_ACCENT_ORANGE
    p2.space_before = Pt(12)
    
    p3 = tf.add_paragraph()
    p3.text = "Empowering Students with Private, Local Intelligence."
    p3.font.name = FONT_BODY
    p3.font.size = Pt(16)
    p3.font.color.rgb = COLOR_TEXT_MUTED
    p3.space_before = Pt(8)
    
    # Save the file in the root
    ppt_path = r"C:\Users\MUGUNTHAN M\.gemini\antigravity-ide\scratch\ai-tutor\EduVerse_AI_Presentation.pptx"
    try:
        prs.save(ppt_path)
        print(f"Presentation saved successfully at: {ppt_path}")
    except PermissionError:
        alt_path = r"C:\Users\MUGUNTHAN M\.gemini\antigravity-ide\scratch\ai-tutor\EduVerse_AI_Presentation_v2.pptx"
        prs.save(alt_path)
        print(f"Presentation saved successfully at alternative path: {alt_path} (original was open in PowerPoint)")

if __name__ == "__main__":
    create_presentation()
