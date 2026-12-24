# ZAVERO — Personal AI Assistant

ZAVERO is a local-first personal knowledge assistant built with React, FastAPI, Ollama, ChromaDB and SQLite.

## Features

- Chat with a locally running Ollama model.
- Upload PDF, DOCX, TXT and Markdown documents.
- Retrieve relevant passages from the indexed knowledge base.
- Save and recall personal memories.
- View document sources and agent activity.
- Keep documents, embeddings and memories on your own machine.

## Technology

- Frontend: React + Vite
- Backend: Python + FastAPI
- Local model runtime: Ollama
- Chat model: `gemma3:270m` (configurable)
- Embedding model: `nomic-embed-text`
- Vector database: ChromaDB
- Memory database: SQLite
- Agent workflow: LangGraph

## Requirements

- Windows 10/11
- Python 3.11 recommended for this project setup
- Node.js 20+
- Ollama for Windows

## 1. Install and download Ollama models

Install Ollama from https://ollama.com/download/windows, then run:

```powershell
ollama pull gemma3:270m
ollama pull nomic-embed-text
ollama list
```

The chat model and embedding model serve different purposes.

## 2. Configure the backend

Open PowerShell in the project root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

You can edit `backend\.env` to choose another Ollama model. Never commit this file.

## 3. Start the backend

From the project root, with the virtual environment activated:

```powershell
uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

Health check: http://127.0.0.1:8000/health

## 4. Start the frontend

Open a second PowerShell window:

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally http://127.0.0.1:5173).

## 5. Uploading your own knowledge

Upload files from inside the ZAVERO interface. The backend stores uploaded documents and index data under `backend/storage/` on your machine. The personal knowledge file is intentionally not included in this GitHub source package; add your own private knowledge after setup.

## 6. Upload this project to GitHub

From the project root:

```powershell
git init
git branch -M main
git add .
git status
git commit -m "Initial commit - ZAVERO Personal AI Assistant"
git remote add origin https://github.com/YOUR_USERNAME/ZAVERO.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username. Create an empty GitHub repository named `ZAVERO` first.

## Privacy

Do not commit:
- `.env` files, passwords, API keys or tokens.
- `.venv/` or `node_modules/`.
- Uploaded personal documents.
- ChromaDB storage or SQLite memory databases.
- Private knowledge files.

The `.gitignore` file excludes these local files by default. Always inspect `git status` before committing.

## Project structure

```text
ZAVERO/
├── backend/
│   ├── app/
│   │   ├── agent.py
│   │   ├── config.py
│   │   ├── ingestion.py
│   │   ├── main.py
│   │   ├── memory.py
│   │   ├── ollama_client.py
│   │   └── rag.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   ├── index.html
│   └── package.json
├── .gitignore
└── README.md
```
