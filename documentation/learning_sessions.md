# Sample Learning Sessions & Visual/Audio Samples

This document contains transcripts of sample student interactions, generated visual Mermaid charts, and audio setup guidelines.

---

## 1. Sample Learning Session Transcripts

The following transcripts simulate tutor responses generated under different **Pedagogical Modes** based on an uploaded document titled *"Cell Biology Introduction"*.

### Session A: Socratic Mode (Conceptual Discovery)
> **Student:** "What does the mitochondria do?"
>
> **AI Tutor (Socratic):** "That is a great starting question! The mitochondria is often called the powerhouse of the cell. If you look at your notes under cellular metabolism, what raw materials do you see cells taking in from foods, and what form of energy do they need to convert them into? Think about what would happen if the cell had no way to perform this conversion."
>
> **Student:** "They take in glucose and need to make ATP?"
>
> **AI Tutor (Socratic):** "Spot on! Glucose is the fuel, and ATP is the cellular currency. Now, connecting this back: which specific organelle is responsible for taking that glucose and synthesizing ATP through cellular respiration? (Hint: it's the one we started talking about!)"

---

### Session B: Direct Explanation Mode (Structured Breakdown)
> **Student:** "Explain photosynthesis simply."
>
> **AI Tutor (Direct):** "Photosynthesis is the process that plants use to convert light energy into chemical energy (food). Here is a simple breakdown based on your syllabus notes:
>
> **1. The Core Inputs:**
> - **Light Energy:** Absorbed by the green pigment called Chlorophyll.
> - **Water ($H_2O$):** Absorbed by the plant's roots from the soil.
> - **Carbon Dioxide ($CO_2$):** Absorbed from the air through microscopic leaves pores.
>
> **2. The Chemical Conversion:**
> Under the influence of light energy, the plant converts water and carbon dioxide into:
> - **Glucose ($C_6H_{12}O_6$):** The food sugar stored for energy.
> - **Oxygen ($O_2$):** Released back into the atmosphere as a byproduct.
>
> **3. Summary Equation:**
> $$\text{Carbon Dioxide} + \text{Water} + \text{Light} \rightarrow \text{Glucose} + \text{Oxygen}$$"

---

## 2. Generated Visual Samples (Mermaid.js Flowcharts)

When asked to explain cycles, structures, or processes, the AI Tutor outputs standard Mermaid.js flowcharts that are dynamically compiled by the browser frontend.

### Sample Flowchart: Photosynthesis Process
The LLM outputs the following code block in the chat response:
```mermaid
graph TD
    A[Sunlight] -->|Absorbed by Chlorophyll| B(Chloroplast)
    C[Water H2O] -->|From Roots| B
    D[Carbon Dioxide CO2] -->|From Leaves| B
    B -->|Light Reactions| E[Oxygen O2 Released]
    B -->|Calvin Cycle| F[Glucose Sugar Synthesized]
    F -->|Stored Energy| G[Plant Growth]
```

---

## 3. Audio Demonstrations & Voice Control Setup

Voice interaction relies on browser-native Speech Synthesis (TTS) and Web Speech Recognition (STT).

### Browser Activation Settings
1. **Google Chrome / Microsoft Edge (Recommended):**
   - No external downloads are required. The browser leverages the operating system's built-in natural voices (e.g., *Microsoft Aria* or *Google US English*).
   - Ensure microphone permissions are allowed when prompted by click-to-talk.
2. **Offline Support:**
   - On Windows, Speech Synthesis works 100% offline. Speech Recognition (`webkitSpeechRecognition`) requires an internet connection on standard Chrome unless using Edge or Chrome with local dictation packages enabled.
   - Microphone volume should be adjusted to clear thresholds in OS settings to ensure optimal transcription.
