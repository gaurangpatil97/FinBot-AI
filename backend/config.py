from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


# Project root and unified runtime data directory (never hardcoded)
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
DATA_DIR = Path(os.getenv("FINBOT_DATA_DIR") or (ROOT_DIR / "data")).resolve()
COMPANIES_FILE = str(DATA_DIR / "db" / "companies.json")


@dataclass(frozen=True)
class Settings:
    BASE_DIR: Path = BASE_DIR
    ROOT_DIR: Path = ROOT_DIR
    DATA_DIR: Path = DATA_DIR
    COMPANIES_FILE: str = str(DATA_DIR / "db" / "companies.json")
    SESSIONS_DB_PATH: Path = DATA_DIR / "db" / "sessions.db"
    BASE_UPLOAD_DIR: str = str(DATA_DIR / "uploads")
    CHROMA_BASE_DIR: str = str(DATA_DIR / "chroma")
    LOG_DIR: Path = DATA_DIR / "logs"
    OLLAMA_MODEL: str = "llama3.1:8b"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    TMP_DIR: str = str(DATA_DIR / "tmp")
    CACHE_DIR: Path = DATA_DIR / "cache"
    ENABLE_IMAGE_EMBEDDING: bool = os.getenv("ENABLE_IMAGE_EMBEDDING", "False").lower() == "true"
    IMAGE_EMBED_FILENAME_PATTERNS: list = field(default_factory=lambda: [
        x.strip() for x in os.getenv("IMAGE_EMBED_FILENAME_PATTERNS", "FY2022,FY2023").split(",") if x.strip()
    ])
    EMBEDDING_MODEL: str = "BAAI/bge-large-en-v1.5"
    EMBEDDING_DEVICE: str = "cpu"
    TOP_K_CHUNKS: int = 16
    EXCEL_FILE_PATH: str = str(DATA_DIR / "uploads")
    TOP_K_CHUNKS_MULTI: int = 12
    CHUNK_SIZE: int = 800
    CHUNK_OVERLAP: int = 150
    TOP_K_PDF: int = 8
    TOP_K_CONCALL: int = 8
    MIN_BUDGET_PER_SOURCE: int = 4
    TOP_K_IMAGES: int = 5


settings = Settings()


def get_settings():
    return settings


def resolve_data_path(stored_path: str | Path) -> Path:
    """Resolve a stored relative data path (e.g. uploads/<co>/<type>/<file>) against DATA_DIR."""
    raw = str(stored_path).replace("\\", "/")
    if "/uploads/" in raw:
        raw = "uploads/" + raw.split("/uploads/", 1)[1].lstrip("/")
    p = Path(raw)
    if p.is_absolute():
        return p
    return (settings.DATA_DIR / p).resolve()
