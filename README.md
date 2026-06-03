# 🎓 rag-paper-assistant

**A RAG-powered research assistant for academic papers.** Upload a PDF and ask questions, generate structured summaries, and auto-create quizzes — all grounded in the document via Retrieval-Augmented Generation.

> Built with FastAPI on Google Cloud Run, Pinecone vector search, and LLM routing through OpenRouter.

<!--
  📸 REPLACE THIS with a real screenshot or GIF of the app in action.
  1. Take a screenshot (or record a short GIF) of the upload → question → answer flow.
  2. Add the file to a /docs or /assets folder in the repo (e.g. docs/demo.png).
  3. Update the path below.
  A real screenshot here is the single biggest upgrade to this README.
-->
![StudyBuddyAI demo](docs/demo.png)

---

## ✨ Features

* **📄 PDF Upload & Parsing** — extracts text and structure from uploaded research papers.
* **🤖 Grounded Q&A** — ask questions about the document and get answers grounded in the source text via RAG.
* **🧠 Hybrid Intelligence** — switches between document-specific answers and general conversational knowledge.
* **⚡ QDAFI Summaries** — structured summaries (Question, Data, Analysis, Findings, Implications) for fast comprehension.
* **📝 Auto-Quiz Generation** — creates 15-question multiple-choice quizzes to test understanding.
* **🔎 arXiv Search** — find and import papers directly from arXiv.
* **💾 Chat History** — conversation history persisted in Firestore.
* **📉 Smart Context Retrieval** — Pinecone vector search surfaces the most relevant sections for every question.

---

## 🏗️ Architecture

A cloud-native, serverless design:

* **Frontend** — HTML/JS/CSS on **Firebase Hosting**
* **Backend** — Python (**FastAPI**) on **Google Cloud Run**
* **Storage** — **Firestore** (chat history) + **Pinecone** (vector embeddings)
* **AI Engine** — **OpenRouter** for LLM routing + **OpenAI embeddings**

```mermaid
graph TD
    User --> Frontend["Firebase Hosting"]
    Frontend --> Backend["Cloud Run (FastAPI)"]
    Frontend --> Firestore["Firestore (Chat History)"]
    Backend --> PDF["PDF Parsing"]
    Backend --> RAG["RAG Engine"]
    RAG --> Pinecone["Pinecone (Vectors)"]
    RAG --> OpenRouter["OpenRouter LLM API"]
```

**How RAG works here:** uploaded PDFs are parsed, chunked, and embedded into Pinecone. At query time, the most semantically relevant chunks are retrieved and passed as context to the LLM (routed via OpenRouter), so answers stay grounded in the actual paper rather than the model's general knowledge.

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python, FastAPI, Uvicorn |
| Frontend | HTML / JavaScript / CSS |
| Cloud | Google Cloud Run + Build, Firebase (Hosting, Firestore) |
| Vector DB | Pinecone |
| LLM access | OpenRouter (GPT, Llama, etc.) + OpenAI embeddings |
| Retrieval | Custom RAG pipeline (chunking, embedding, semantic retrieval) |
| Libraries | `pdfminer.six`, `pinecone-client`, `requests` |

---

## 🔑 Configuration

Set the following environment variables. **`env.yaml` is not committed** — create your own or set these in your deployment environment.

| Variable | Description |
| :--- | :--- |
| `OPENROUTER_API_KEY` | API key from [OpenRouter](https://openrouter.ai/) for LLM access |
| `PINECONE_API_KEY` | API key from [Pinecone](https://www.pinecone.io/) for vector storage |
| `PINECONE_HOST` | Host URL of your Pinecone index |
| `PINECONE_INDEX_NAME` | Name of your Pinecone index (e.g. `better-embeddings`) |

---

## 🚀 Getting Started

### Prerequisites

* Python 3.9+
* Node.js & npm (for Firebase CLI)
* Google Cloud SDK (`gcloud`)
* Firebase CLI (`firebase-tools`)

### 1. Backend (Cloud Run)

```bash
cd studybuddy-backend
pip install -r requirements.txt

# Run locally
uvicorn main:app --reload
```

Deploy:

```powershell
./deploy-backend.ps1   # or the equivalent gcloud run deploy command
```

### 2. Frontend (Firebase)

```bash
cd studybuddy-frontend
npm install -g firebase-tools
firebase login
firebase deploy --only hosting
```

---

## 📄 License

[MIT License](LICENSE)
