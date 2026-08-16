"""Small, dependency-free application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_path: Path
    cors_origins: tuple[str, ...]
    default_min_minutes: int = 900

    @classmethod
    def from_env(cls) -> "Settings":
        raw_path = os.getenv(
            "RADAR9_DATA_PATH", "data/processed/current/dataset.json"
        )
        raw_origins = os.getenv("RADAR9_CORS_ORIGINS", "http://localhost:3000")
        origins = tuple(
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        )
        raw_default = os.getenv("RADAR9_DEFAULT_MIN_MINUTES", "900")
        default_min_minutes = int(raw_default)
        if default_min_minutes < 0:
            raise ValueError("RADAR9_DEFAULT_MIN_MINUTES must be non-negative")
        return cls(
            data_path=Path(raw_path),
            cors_origins=origins,
            default_min_minutes=default_min_minutes,
        )
