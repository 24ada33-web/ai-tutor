import re
import os
from pypdf import PdfReader
from docx import Document

# A curated local list of common English stop words to keep extraction extremely lightweight and dependency-free.
STOP_WORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "else", "when", "at", "by", "for", "with", "about", 
    "against", "between", "into", "through", "during", "before", "after", "above", "below", "to", "from", 
    "up", "down", "in", "out", "on", "off", "over", "under", "again", "further", "then", "once", "here", 
    "there", "all", "any", "both", "each", "few", "more", "most", "other", "some", "such", "no", "nor", 
    "not", "only", "own", "same", "so", "than", "too", "very", "s", "t", "can", "will", "just", "don", 
    "should", "shouldn", "now", "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", 
    "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she", "her", "hers", "herself", 
    "it", "its", "itself", "they", "them", "their", "theirs", "themselves", "what", "which", "who", "whom", 
    "this", "that", "these", "those", "am", "is", "are", "was", "were", "be", "been", "being", "have", 
    "has", "had", "having", "do", "does", "did", "doing", "would", "should", "could", "ought", "im", "youre", 
    "hes", "shes", "its", "were", "theyre", "ive", "youve", "weve", "theyve", "d", "ll", "m", "o", "re", 
    "ve", "y", "also", "using", "used", "uses", "use", "make", "makes", "made", "get", "gets", "got", "take", 
    "takes", "took", "know", "knows", "knew", "think", "thinks", "thought", "see", "sees", "saw", "want", 
    "wants", "wanted", "look", "looks", "looked", "find", "finds", "found", "give", "gives", "gave", "like"
}

def extract_text_from_pdf(file_path: str) -> str:
    """Extract text content from a PDF file page by page."""
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text + "\n"
    return text

def extract_text_from_docx(file_path: str) -> str:
    """Extract text content from a Microsoft Word DOCX file."""
    doc = Document(file_path)
    text = []
    for paragraph in doc.paragraphs:
        text.append(paragraph.text)
    return "\n".join(text)

def extract_text_from_file(file_path: str) -> str:
    """Detect file type and extract raw text."""
    _, ext = os.path.splitext(file_path.lower())
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext == ".docx":
        return extract_text_from_docx(file_path)
    elif ext in (".txt", ".md", ".csv", ".json"):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    else:
        raise ValueError(f"Unsupported file format: {ext}")

def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """
    Split text into chunks of specified character length with overlap.
    Averages about 150-200 words per chunk.
    """
    if not text:
        return []
    
    # Normalize whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = start + chunk_size
        if end >= text_len:
            chunks.append(text[start:])
            break
            
        # Try to break chunk at a sentence boundary or space
        chunk_slice = text[start:end]
        last_period = max(chunk_slice.rfind('. '), chunk_slice.rfind('? '), chunk_slice.rfind('! '))
        
        if last_period != -1 and last_period > chunk_size // 2:
            # End chunk at sentence boundary
            end_idx = start + last_period + 1
            chunks.append(text[start:end_idx].strip())
            start = end_idx - overlap
        else:
            # Fallback to last space
            last_space = chunk_slice.rfind(' ')
            if last_space != -1 and last_space > chunk_size // 2:
                end_idx = start + last_space
                chunks.append(text[start:end_idx].strip())
                start = end_idx - overlap
            else:
                chunks.append(chunk_slice.strip())
                start = end - overlap
                
        # Guard against infinite loop
        if start >= end_idx:
            start = end_idx + 1
            
    return [c for c in chunks if len(c) > 50]

def extract_concepts_and_relationships(text: str, max_concepts: int = 20) -> dict:
    """
    Extract key educational concepts (nouns/noun phrases) and their relationships
    from the text, to populate the Knowledge Graph.
    Uses regex pattern matching and word frequencies.
    """
    # 1. Look for explicit definition sentences e.g., "Photosynthesis is the process..."
    # Pattern: [Capitalized phrase] is/are (the/a) [definition...]
    definition_regex = re.compile(
        r'\b([A-Z][a-zA-Z\s]{2,30})\b\s+(?:is|are|refers\s+to|defines|means)\s+([^.]{10,120})\.',
        re.IGNORECASE
    )
    
    definitions = {}
    found_defs = definition_regex.findall(text)
    for concept, def_text in found_defs:
        concept_clean = concept.strip().title()
        # Filter stop words and numbers
        if concept_clean.lower() not in STOP_WORDS and not concept_clean.isdigit():
            definitions[concept_clean] = def_text.strip()
            
    # 2. Extract noun phrases using capitalized word pairs (common in educational text)
    phrase_regex = re.compile(r'\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b')
    phrases = phrase_regex.findall(text)
    
    # 3. Fallback: individual words (excluding stopwords)
    words = re.findall(r'\b[a-zA-Z]{4,15}\b', text)
    word_freq = {}
    for w in words:
        wl = w.lower()
        if wl not in STOP_WORDS:
            word_freq[w.title()] = word_freq.get(w.title(), 0) + 1

    # Populate primary concepts
    concept_scores = {}
    
    # Give high score to defined concepts
    for c in definitions:
        concept_scores[c] = concept_scores.get(c, 0) + 15
        
    # Add phrases
    for p in phrases:
        p_title = p.title()
        concept_scores[p_title] = concept_scores.get(p_title, 0) + 5
        
    # Add frequent words
    for w, count in word_freq.items():
        concept_scores[w] = concept_scores.get(w, 0) + count
        
    # Sort and take top concepts
    sorted_concepts = sorted(concept_scores.items(), key=lambda x: x[1], reverse=True)
    top_concepts = [item[0] for item in sorted_concepts[:max_concepts] if len(item[0]) > 2]
    
    # Generate nodes
    nodes = []
    for concept in top_concepts:
        # Default description if definition wasn't found
        desc = definitions.get(concept, f"Key concept related to this learning material.")
        nodes.append({
            "id": concept,
            "label": concept,
            "description": desc,
            "size": min(25, max(12, int(concept_scores.get(concept, 5) * 1.5)))
        })
        
    # 4. Extract relationships: find links between concepts that appear in same sentences or chunks
    links = []
    sentences = re.split(r'[.!?]\s+', text)
    seen_links = set()
    
    # Compare each pair of concepts
    for i in range(len(top_concepts)):
        for j in range(i + 1, len(top_concepts)):
            c1 = top_concepts[i]
            c2 = top_concepts[j]
            
            # Count sentence co-occurrences
            co_occurrences = 0
            for sentence in sentences:
                if c1.lower() in sentence.lower() and c2.lower() in sentence.lower():
                    co_occurrences += 1
                    
            if co_occurrences > 0:
                link_id = f"{c1}-{c2}"
                # Relate them in graph
                if link_id not in seen_links:
                    links.append({
                        "source": c1,
                        "target": c2,
                        "value": co_occurrences
                    })
                    seen_links.add(link_id)
                    
    return {"nodes": nodes, "links": links}

# Simple self-test
if __name__ == "__main__":
    sample_text = (
        "Photosynthesis is the process used by plants to convert light energy into chemical energy. "
        "During Photosynthesis, plants take carbon dioxide and water to release oxygen. "
        "Chlorophyll is a green pigment found in chloroplasts that absorbs light. "
        "Plants need Light Energy and Chlorophyll for photosynthesis to occur."
    )
    print("Testing chunking:")
    print(chunk_text(sample_text, 100, 20))
    print("\nTesting concept extraction:")
    print(extract_concepts_and_relationships(sample_text))
