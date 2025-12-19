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

EMBEDDING_MODEL = "openai/text-embedding-3-large"

def get_embeddings_batch(texts):
    """
    Get embeddings for a list of texts using OpenRouter.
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
    
    # Clean up texts
    cleaned_texts = [t.replace("\n", " ") for t in texts]
    
    data = {
        "model": EMBEDDING_MODEL,
        "input": cleaned_texts
    }
    
    try:
        response = requests.post(url, json=data, headers=headers, timeout=60)
        if response.status_code != 200:
            raise Exception(f"OpenRouter Embedding Error ({response.status_code}): {response.text}")
            
        json_data = response.json()
        if "data" not in json_data:
             raise Exception(f"Invalid API Response: {json_data}")
             
        # Ensure order
        embeddings = [item["embedding"] for item in json_data["data"]]
        return embeddings
        
    except Exception as e:
        print(f"Embedding Batch Error: {e}")
        raise e

def chunk_text(text, chunk_size=1000, overlap=100):
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += (chunk_size - overlap)
    return chunks

def upsert_document(text, file_id, namespace=None):
    """
    Chunks text, creates embeddings in batches, and upserts to Pinecone.
    """
    if not index:
        if not init_clients():
            raise Exception("Pinecone not initialized")

    chunks = chunk_text(text)
    print(f"Processing {len(chunks)} chunks for file {file_id} (Namespace: {namespace})...")
    
    vectors = []
    
    # Process in batches of 20 to avoid payload limits
    BATCH_SIZE = 20
    
    for i in range(0, len(chunks), BATCH_SIZE):
        batch_chunks = chunks[i : i + BATCH_SIZE]
        batch_indices = range(i, i + len(batch_chunks))
        
        try:
            print(f"Embedding batch {i} to {i+len(batch_chunks)}...")
            embeddings = get_embeddings_batch(batch_chunks)
            
            for j, embedding in zip(batch_indices, embeddings):
                chunk_text_val = chunks[j]
                chunk_id = f"{file_id}_{j}"
                
                metadata = {
                    "file_id": file_id,
                    "text": chunk_text_val,
                    "chunk_index": j
                }
                
                vectors.append({
                    "id": chunk_id,
                    "values": embedding,
                    "metadata": metadata
                })
                
        except Exception as e:
            print(f"Failed to embed batch starting at {i}: {e}")
            continue

    # Batch upsert to Pinecone (100 at a time)
    if vectors:
        print(f"Upserting {len(vectors)} vectors to Pinecone...")
        UPSERT_BATCH_SIZE = 100
        for i in range(0, len(vectors), UPSERT_BATCH_SIZE):
            batch = vectors[i : i + UPSERT_BATCH_SIZE]
            index.upsert(vectors=batch, namespace=namespace)
        
    return len(vectors)

def query_pinecone(query, file_id=None, namespace=None, top_k=7):
    """
    Embeds query, searches Pinecone, returns aggregated context text.
    """
    if not index:
        if not init_clients():
            raise Exception("Pinecone not initialized")

    # Reuse batch function for single query
    embeddings = get_embeddings_batch([query])
    if not embeddings:
         raise Exception("Failed to embed query")
    
    query_embedding = embeddings[0]
    
    filter_dict = {}
    if file_id:
        filter_dict = {"file_id": {"$eq": file_id}}
        
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True,
        filter=filter_dict if file_id else None,
        namespace=namespace
    )
    
    contexts = []
    for match in results['matches']:
        if 'metadata' in match and 'text' in match['metadata']:
            contexts.append(match['metadata']['text'])
            
    return "\n\n".join(contexts)

