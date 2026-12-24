import requests
from .config import settings

def _url(path: str) -> str:
    return settings.ollama_base_url.rstrip("/") + path

def check_ollama():
    try:
        response = requests.get(_url("/api/tags"), timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        raise RuntimeError(
            "Cannot reach Ollama. Start Ollama and check that it listens on "
            "http://127.0.0.1:11434."
        ) from exc

def embed_texts(texts: list[str]) -> list[list[float]]:
    vectors = []
    for text in texts:
        response = requests.post(
            _url("/api/embed"),
            json={"model": settings.embed_model, "input": text},
            timeout=120,
        )
        response.raise_for_status()
        data = response.json()
        embeddings = data.get("embeddings", [])
        if not embeddings:
            raise RuntimeError("Ollama returned no embedding. Check the embedding model.")
        vectors.append(embeddings[0])
    return vectors

def chat(messages: list[dict], json_mode: bool = False) -> str:
    payload = {
        "model": settings.chat_model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    if json_mode:
        payload["format"] = "json"
    response = requests.post(_url("/api/chat"), json=payload, timeout=180)
    response.raise_for_status()
    return response.json()["message"]["content"]
