# 🎓 StudyBuddyAI

**StudyBuddyAI** is an intelligent research assistant that helps students and researchers interact with academic papers. It uses **Retrieval-Augmented Generation (RAG)** to provide accurate answers, summaries, and quizzes based on uploaded PDF documents.

![Overview](https://via.placeholder.com/800x400?text=StudyBuddyAI+Concept)

---

## ✨ Features

*   **📄 PDF Upload & Parsing**: Automatically extracts text and parses structure from uploaded research papers.
*   **🤖 Intelligent Chat**: Ask questions about the document and get answers grounded in the text (using RAG).
*   **🧠 Hybrid Intelligence**: Switches seamlessly between document-specific answers and general conversational knowledge.
*   **⚡ QDAFI Summary**: Generates structured summaries (Question, Data, Analysis, Findings, Implications) for quick research comprehension.
*   **📝 Auto-Quiz Generation**: Creates 15-question multiple-choice quizzes to test your understanding.
*   **🔎 arXiv Search**: Integrated search to find and import papers directly from arXiv.
*   **💾 Chat History**: Saves your conversation history (persisted via Firestore).
*   **📉 Smart Context**: Uses Pinecone vector search to find the most relevant sections of a paper for every question.

---

## 🏗️ Architecture

The project follows a cloud-native, serverless architecture:

*   **Frontend**: Vanilla HTML/JS/CSS hosted on **Firebase Hosting**.
*   **Backend**: Python (FastAPI) running on **Google Cloud Run**.
*   **Database**: **Firebase Firestore** (Chat History) & **Pinecone** (Vector Embeddings).
*   **AI Engine**: **OpenRouter** (accessing GPT-5, Llama 3, etc.) & **OpenAI Embeddings**.

```mermaid
graph TD
    User-->Frontend["Firebase Hosting"]
    Frontend-->Backend["Cloud Run (FastAPI)"]
    Frontend-->Firestore["Firestore (Chat History)"]
    Backend-->PDF["PDF Parsing"]
    Backend-->RAG["RAG Engine"]
    RAG-->Pinecone["Pinecone (Vectors)"]
    RAG-->OpenRouter["OpenRouter LLM API"]
```

---

## 🔑 Configuration & API Keys

To run this project, you need to configure the following environment variables.
**Note:** `env.yaml` is NOT included in the repo for security. You must create one or set these variables in your deployment environment.

### Required Variables

| Variable | Description |
| :--- | :--- |
| `OPENROUTER_API_KEY` | API Key from [OpenRouter.ai](https://openrouter.ai/) for LLM access. |
| `PINECONE_API_KEY` | API Key from [Pinecone.io](https://www.pinecone.io/) for vector storage. |
| `PINECONE_HOST` | The host URL of your Pinecone index (e.g., `https://index-name-xyz.svc.environment.pinecone.io`). |
| `PINECONE_INDEX_NAME` | The name of your Pinecone index (e.g., `better-embeddings`). |

---

## 🚀 Getting Started

### Prerequisites
*   Node.js & npm (for Firebase CLI)
*   Python 3.9+
*   Google Cloud SDK (`gcloud`)
*   Firebase CLI (`firebase-tools`)

### 1. Backend Setup (Cloud Run)
The backend processes PDFs and handles AI logic.

```bash
cd studybuddy-backend

# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn main:app --reload
```

**Deploy to Cloud Run:**
Use the provided PowerShell script or gcloud command:
```powershell
./deploy-backend.ps1
```

### 2. Frontend Setup (Firebase)
The frontend is a static web app communicating with the backend API.

```bash
cd studybuddy-frontend

# Install Firebase tools if not installed
npm install -g firebase-tools

# Login to Firebase
firebase login

# Deploy to Firebase Hosting
firebase deploy --only hosting
```

---

## 🛠️ Tech Stack

*   **Language**: Python (Backend), JavaScript (Frontend)
*   **Frameworks**: FastAPI, Uvicorn
*   **Cloud**: Google Cloud Platform (Cloud Run, Build), Firebase (Hosting, Firestore, Auth)
*   **AI/ML**: LangChain concepts, Pinecone Vector DB, OpenRouter API
*   **Libraries**: `pdfminer.six` (PDF text), `requests`, `pinecone-client`

---

## 📄 License
[MIT License](LICENSE)
