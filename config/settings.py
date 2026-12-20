from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DOCSEARCH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_path: Path = Path("data/docsearch.sqlite3")
    ranker: Literal["bm25"] = "bm25"
    max_file_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    max_total_upload_bytes: int = 20 * 1024 * 1024  # 20 MB
    max_upload_files: int = 10
    max_k: int = 10
    chunk_size: int = 1200
    chunk_overlap: int = 300

    @model_validator(mode="after")
    def validate_limits(self) -> "Settings":
        if self.max_file_size_bytes < 1:
            raise ValueError("max_file_size_bytes must be positive")
        if self.max_total_upload_bytes < self.max_file_size_bytes:
            raise ValueError(
                "max_total_upload_bytes must be at least max_file_size_bytes"
            )
        if self.max_upload_files < 1 or self.max_k < 1:
            raise ValueError("max_upload_files and max_k must be positive")
        if self.chunk_size < 1 or not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError(
                "chunk_overlap must be non-negative and smaller than chunk_size"
            )
        return self
