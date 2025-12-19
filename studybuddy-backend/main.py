from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import pdfminer.high_level
import io
import os
import requests
import arxiv
import uuid
import time
from fastapi.responses import StreamingResponse
from auth import verify_token
from firebase_admin import firestore

app = FastAPI()
db = firestore.client()

# CORS for Firebase
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# Allowed FREE MODELS
FREE_MODELS = {
    "arcee-ai/trinity-mini:free",
    "allenai/olmo-3-32b-think:free",
    "openai/gpt-5-chat"
}

# ===== PDF Extraction Helper =====
def extract_pdf_text(file_bytes):
    try:
        return pdfminer.high_level.extract_text(io.BytesIO(file_bytes))
    except:
        return ""

# ===== LLM Helper =====
def call_llm(prompt, model):
    if model not in FREE_MODELS:
        raise ValueError(f"Invalid or paid model selected: {model}")

    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not configured")

    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://studybuddyai-425.web.app",
        "X-Title": "StudyBuddyAI"
    }

    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}]
    }

    print(f"Calling OpenRouter with model: {model}")
    r = requests.post(url, json=data, headers=headers, timeout=60)
    print(f"Response status: {r.status_code}")
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

# ===== ROUTES =====

# ===== RAG SERVICE IMPORT =====
rag = None
rag_import_error = None
try:
    from services import rag
    print("✅ RAG Module Imported")
except Exception as e:
    print(f"⚠️ RAG Import Failed: {e}")
    rag_import_error = str(e)
    rag = None

@app.get("/")
def home():
    return {"status": "backend running!"}

@app.get("/health")
def health_check():
    """Debug endpoint to check configuration"""
    return {
        "status": "ok",
        "openrouter_key_set": bool(OPENROUTER_API_KEY),
        "rag_initialized": rag is not None,
        "rag_error": rag_import_error
    }

@app.post("/upload")
async def upload(file: UploadFile = File(...), token: dict = Depends(verify_token)):
    uid = token['uid']
    bytes_data = await file.read()
    text = extract_pdf_text(bytes_data)
    
    if not text.strip():
        return {"error": "Could not extract text from PDF"}
        
    doc_id = str(uuid.uuid4())
    filename = file.filename
    
    # 1. Store in Pinecone (Namespace = UID)
    num_chunks = 0
    if rag:
        try:
            print(f"Upserting to Namespace: {uid}")
            num_chunks = rag.upsert_document(text, doc_id, namespace=uid)
        except Exception as e:
            print(f"RAG Upsert failed: {e}")
            raise HTTPException(status_code=500, detail=f"RAG Indexing Failed: {str(e)}")

    # 2. Create Document Record in Firestore
    doc_ref = db.collection("users").document(uid).collection("documents").document(doc_id)
    doc_data = {
        "id": doc_id,
        "filename": filename,
        "created_at": time.time(),
        "chunk_count": num_chunks,
        "status": "ready"
    }
    doc_ref.set(doc_data)
    
    # 3. Set Last Active Doc
    db.collection("users").document(uid).set({"lastActiveDocId": doc_id}, merge=True)

    return {
        "text": text,
        "doc_id": doc_id,
        "filename": filename
    }

@app.get("/documents")
async def list_documents(token: dict = Depends(verify_token)):
    uid = token['uid']
    docs_ref = db.collection("users").document(uid).collection("documents").stream()
    documents = []
    for doc in docs_ref:
        documents.append(doc.to_dict())
    return {"documents": documents}

@app.post("/summary")
async def summary(data: dict, token: dict = Depends(verify_token)):
    text = data.get("text", "")
    model = data.get("model", "openai/gpt-5-chat")

    prompt = f"Summarize this research paper:\n\n{text}"
    answer = call_llm(prompt, model)
    return {"summary": answer}

@app.post("/ask")
async def ask(data: dict, token: dict = Depends(verify_token)):
    try:
        uid = token['uid']
        text = data.get("text", "")
        question = data.get("question", "")
        model = data.get("model", "openai/gpt-5-chat")
        file_id = data.get("file_id", None) 
        
        context = ""

        # 1. Try RAG if file_id exists
        if file_id and rag:
            # Security Check: Does user own this file?
            doc_ref = db.collection("users").document(uid).collection("documents").document(file_id)
            doc = doc_ref.get()
            if not doc.exists:
                print(f"Access Denied: User {uid} tried to access doc {file_id}")
                # We can either error out or fall back to text. 
                # Let's fail safe -> empty context if unauthorized.
            else:
                try:
                    print(f"RAG Search for file: {file_id} (Namespace: {uid})")
                    # Pass Namespace = UID to query_pinecone
                    context = rag.query_pinecone(question, file_id, namespace=uid)
                    
                    if not context and text:
                        print("RAG returned empty content. Falling back to raw text.")
                        context = text[:20000]

                except Exception as e:
                    print(f"RAG Error: {e}")
                    context = text[:20000] if text else ""
        else:
            context = text[:20000] if text else ""

        # 2. Construct Prompt (Hybrid RAG + Chat)
        prompt = f"""
        SYSTEM:
        You are a helpful research assistant called StudyBuddy.
        
        INSTRUCTIONS:
        1. **Conversational Queries**: If the user asks a general question, greeting, or something unrelated to the document (e.g., "Hi", "How are you?", "What is 2+2?"), answer naturally and helpfully using your general knowledge.
        2. **Document Queries**: If the user asks a question about the uploaded document, answer **strictly** based on the provided CONTEXT.
        3. **Missing Info**: If the user specifically asks for information *from the document* that is not present in the CONTEXT, state that it is not found in the provided text. do NOT hallucinate facts about the document. do NOT fabricate document-specific details or citations. If the question can still be addressed without the document, provide a separate section labeled “General Answer (Not From Document)” using general knowledge, and clearly state it may not match the document.

        CONTEXT from Document:
        {context}

        QUESTION:
        {question}

        Generate Answer:
        """
        
        answer = call_llm(prompt, model)
        return {"answer": answer}
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        print(f"Ask Error: {error_detail}")
        return {"error": str(e), "detail": error_detail}

@app.post("/summary_qdafi")
async def summary_qdafi_endpoint(data: dict, token: dict = Depends(verify_token)):
    text = data.get("text", "")
    model = data.get("model", "openai/gpt-5-chat")

    prompt = f"""
    INSTRUCTIONS:
    Summarize the provided text using the QDAFI method. Follow the specific definitions and formatting below explicitly.
    
    FORMATTING RULES:
    - Use H2 headers (##) for each letter (e.g. ## Q — Question/Hypothesis).
    - Start each section with the specific guiding question in Bold.
    - Use bullet points for the answer content.
    - Be concise but comprehensive.

    STRUCTURE:

    ## Q — Question/Hypothesis
    **What problem did the authors try to solve?**
    (Extract the core research question or hypothesis here)

    ## D — Data/Methods
    **What did they do?**
    (Describe the methodology, data sources, experiments, or study design)

    ## A — Analysis/Results
    **What did the data show?**
    (Summarize the data analysis, key evidence, or observations)

    ## F — Findings/Results
    **Key result**
    (State the primary conclusions or outcomes derived from the analysis)

    ## I — Interpretation/Implications
    **What does it mean?**
    (Explain the broader significance, implications, or interpretation of the findings)

    TEXT TO SUMMARIZE:
    {text[:30000]}
    """
    answer = call_llm(prompt, model)
    return {"summary": answer}

@app.post("/quiz")
async def quiz_endpoint(data: dict, token: dict = Depends(verify_token)):
    text = data.get("text", "")
    model = data.get("model", "openai/gpt-5-chat")
    
    prompt = f"Generate a 15-question multiple choice quiz based on this text:\n\n{text[:30000]}\n\nFormat: Question, Options, Correct Answer."
    answer = call_llm(prompt, model)
    return {"quiz": answer}

@app.get("/arxiv_search")
def arxiv_search(q: str):
    """
    Searches arXiv. 
    STRATEGY: 
    1. Try precise title search first (ti:"query").
    2. If few/no results, fallback to broad all-field search.
    """
    client = arxiv.Client()
    
    # 1. Try Title Search
    title_query = f'ti:"{q}"'
    search_title = arxiv.Search(
        query=title_query,
        max_results=5,
        sort_by=arxiv.SortCriterion.Relevance
    )
    
    results = []
    
    # Check title matches
    title_matches = list(client.results(search_title))
    if title_matches:
        print(f"Found {len(title_matches)} title matches for '{q}'")
        for r in title_matches:
            results.append({
                "id": r.get_short_id(),
                "title": r.title,
                "authors": [a.name for a in r.authors],
                "summary": r.summary,
                "pdf_url": r.pdf_url
            })
            
    # 2. Fallback if < 3 results found (or mixed strategy?)
    # Let's say if we found 0, definitely fallback.
    if len(results) < 3:
        print(f"Fallback to broad search for '{q}'")
        search_broad = arxiv.Search(
            query=q,
            max_results=5,
            sort_by=arxiv.SortCriterion.Relevance
        )
        for r in client.results(search_broad):
            # Avoid duplicates
            if not any(existing['id'] == r.get_short_id() for existing in results):
                results.append({
                    "id": r.get_short_id(),
                    "title": r.title,
                    "authors": [a.name for a in r.authors],
                    "summary": r.summary,
                    "pdf_url": r.pdf_url
                })
    
    # Limit to 5 total
    return {"results": results[:5]}

@app.get("/arxiv_download/{paper_id}")
def arxiv_download(paper_id: str):
    """
    Streams the PDF from arXiv to the client.
    """
    # Create an object to fetch just matched ID
    # Note: paper_id should look like "2101.00001v1" or similar
    try:
        paper = next(arxiv.Client().results(arxiv.Search(id_list=[paper_id])))
        
        # We can stream response using requests
        def iterfile():
            # Use requests to get the PDF content as a stream
            with requests.get(paper.pdf_url, stream=True) as r:
                r.raise_for_status()
                for chunk in r.iter_content(chunk_size=8192):
                    yield chunk
                    
        return StreamingResponse(iterfile(), media_type="application/pdf")
        
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
