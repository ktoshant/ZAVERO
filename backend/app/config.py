from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    ollama_base_url: str = "http://127.0.0.1:11434"
    chat_model: str = "qwen2.5:3b"
    embed_model: str = "nomic-embed-text"
    chroma_path: str = "backend/storage/chroma"
    sqlite_path: str = "backend/storage/memory.sqlite3"
    documents_path: str = "backend/storage/documents"
    max_upload_mb: int = 25
    top_k: int = 5

    model_config = SettingsConfigDict(
        env_file=str(ROOT / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

def project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path

for directory in (
    project_path(settings.chroma_path),
    project_path(settings.documents_path),
    project_path(settings.sqlite_path).parent,
):
    directory.mkdir(parents=True, exist_ok=True)
