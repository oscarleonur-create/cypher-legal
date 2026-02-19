from __future__ import annotations

import hashlib
import shutil
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

from app.config import settings


class BaseStorageService(ABC):
    @abstractmethod
    async def save_file(
        self, file_content: bytes, contractor_id: uuid.UUID, filename: str
    ) -> tuple[str, str]:
        """Save file, return (stored_filename, file_path)."""
        ...

    @abstractmethod
    async def get_file_path(self, file_path: str) -> Path:
        """Return absolute path to stored file."""
        ...

    @abstractmethod
    async def delete_file(self, file_path: str) -> None:
        """Delete a stored file."""
        ...

    @staticmethod
    def compute_hash(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()


class LocalStorageService(BaseStorageService):
    def __init__(self, root: Path | None = None):
        self.root = root or settings.STORAGE_ROOT

    async def save_file(
        self, file_content: bytes, contractor_id: uuid.UUID, filename: str
    ) -> tuple[str, str]:
        contractor_dir = self.root / str(contractor_id)
        contractor_dir.mkdir(parents=True, exist_ok=True)

        ext = Path(filename).suffix
        stored_filename = f"{uuid.uuid4().hex}{ext}"
        file_path = contractor_dir / stored_filename

        file_path.write_bytes(file_content)

        # Return relative path from storage root
        relative_path = str(file_path.relative_to(self.root))
        return stored_filename, relative_path

    async def get_file_path(self, file_path: str) -> Path:
        full_path = self.root / file_path
        if not full_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        return full_path

    async def delete_file(self, file_path: str) -> None:
        full_path = self.root / file_path
        if full_path.exists():
            full_path.unlink()


def get_storage_service() -> BaseStorageService:
    return LocalStorageService()
