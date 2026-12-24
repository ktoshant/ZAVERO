from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .config import settings, project_path
from .ollama_client import check_ollama
from .memory import init_memory, save_memory, list_memories, delete_memory
from .rag import add_document, list_documents, delete_document
from .ingestion import extract_text, SUPPORTED
from .agent import run_agent

app = FastAPI(title="ZAVERO API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_memory()

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)

class MemoryRequest(BaseModel):
    content: str = Field(min_length=1, max_length=2000)

@app.get("/")
def root():
    return {"name": "ZAVERO", "docs": "/docs"}

@app.get("/health")
def health():
    try:
        data = check_ollama()
        models = [item.get("name") for item in data.get("models", [])]
        return {"status": "ok", "ollama": "connected", "models": models,
                "chat_model": settings.chat_model, "embedding_model": settings.embed_model}
    except Exception as exc:
        return {"status": "degraded", "ollama": "disconnected", "detail": str(exc)}

@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    try:
        return run_agent(request.message.strip())
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Agent error: {exc}") from exc

@app.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    original_name = Path(file.filename or "upload").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in SUPPORTED:
        raise HTTPException(status_code=400, detail="Supported formats: PDF, DOCX, TXT and MD.")
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB.")
    safe_name = original_name.replace("\\", "_").replace("/", "_")
    target_dir = project_path(settings.documents_path)
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / safe_name
    target.write_bytes(content)
    try:
        text = extract_text(target)
        result = add_document(safe_name, text)
        return {"message": "Document indexed successfully", **result}
    except Exception as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"Could not index document: {exc}") from exc

@app.get("/documents")
def documents():
    return {"documents": list_documents()}

@app.delete("/documents/{filename}")
def remove_document(filename: str):
    removed = delete_document(filename)
    target = project_path(settings.documents_path) / Path(filename).name
    target.unlink(missing_ok=True)
    return {"filename": filename, "chunks_deleted": removed}

@app.get("/memories")
def memories():
    return {"memories": list_memories()}

@app.post("/memories")
def create_memory(request: MemoryRequest):
    try:
        return save_memory(request.content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

@app.delete("/memories/{memory_id}")
def remove_memory(memory_id: int):
    if not delete_memory(memory_id):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"deleted": True, "id": memory_id}
