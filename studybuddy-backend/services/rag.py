import os
import requests
from pinecone import Pinecone
import time

# Load Keys
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "index2")

# Global clients
pc = None
index = None

def init_clients():
    global pc, index
    try:
        if not PINECONE_API_KEY:
            raise ValueError("PINECONE_API_KEY missing")
        
        pc = Pinecone(api_key=PINECONE_API_KEY)
        index = pc.Index(PINECONE_INDEX_NAME)
        print("✅ RAG Service Initialized (OpenRouter + Pinecone)")
        return True
    except Exception as e:
        print(f"⚠️ RAG Service Initialization Failed: {e}")
        return False

# Initialize on module load
init_clients()

EMBEDDING_MODEL = "openai/text-embedding-3-small"

def get_embedding(text):
    """
    Get embedding from OpenRouter using openai/text-embedding-3-small
    """
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY missing")

    url = "https://openrouter.ai/api/v1/embeddings"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "HTTP-Referer": "https://studybuddyai.app",
        "X-Title": "StudyBuddyAI",
        "Content-Type": "application/json"
    }
    
    # Text clean up
    text = text.replace("\n", " ")
    
    data = {
        "model": EMBEDDING_MODEL,
        "input": text
    }
    
    response = requests.post(url, json=data, headers=headers)
    if response.status_code != 200:
        raise Exception(f"OpenRouter Embedding Error ({response.status_code}): {response.text}")
        
    return response.json()["data"][0]["embedding"]

def chunk_text(text, chunk_size=1000, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks

def upsert_document(text, file_id):
    """
    Chunks text, creates embeddings, and upserts to Pinecone.
    """
    if not index:
        if not init_clients():
            raise Exception("Pinecone not initialized")

    chunks = chunk_text(text)
    vectors = []
    
    print(f"Upserting {len(chunks)} chunks for file {file_id}...")

    for i, chunk in enumerate(chunks):
        try:
            embedding = get_embedding(chunk)
            chunk_id = f"{file_id}_{i}"
            
            # Metadata is crucial for retrieving the actual text text later
            metadata = {
                "file_id": file_id,
                "text": chunk,
                "chunk_index": i
            }
            
            vectors.append({
                "id": chunk_id,
                "values": embedding,
                "metadata": metadata
            })
            
            # Rate limiting / politeness
            time.sleep(0.1) 
            
        except Exception as e:
            print(f"Error embedding chunk {i}: {e}")
            continue

    # Batch upsert (Pinecone recommends 100 vectors per request)
    batch_size = 100
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i+batch_size]
        if batch:
            index.upsert(vectors=batch)
        
    return len(vectors)

def query_pinecone(query, file_id=None, top_k=5):
    """
    Embeds query, searches Pinecone, returns aggregated context text.
    """
    if not index:
        if not init_clients():
            raise Exception("Pinecone not initialized")

    embedding = get_embedding(query)
    
    filter_dict = {}
    if file_id:
        filter_dict = {"file_id": {"$eq": file_id}}
        
    results = index.query(
        vector=embedding,
        top_k=top_k,
        include_metadata=True,
        filter=filter_dict if file_id else None
    )
    
    contexts = []
    for match in results['matches']:
        if 'metadata' in match and 'text' in match['metadata']:
            contexts.append(match['metadata']['text'])
            
    return "\n\n".join(contexts)
