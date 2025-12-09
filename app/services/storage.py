"""File storage service for session content."""

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.core.settings import get_settings


class StorageService:
    """Service for storing and retrieving session content files."""

    def __init__(self, base_path: Path | None = None):
        """Initialize storage service.

        Args:
            base_path: Base path for storage. Defaults to settings.storage_path.
        """
        self._base_path = base_path

    @property
    def base_path(self) -> Path:
        """Get the base storage path."""
        if self._base_path is None:
            self._base_path = get_settings().storage_path
        return self._base_path

    def _session_path(self, session_id: str) -> Path:
        """Get the storage path for a session."""
        return self.base_path / "sessions" / session_id

    def _ensure_session_dir(self, session_id: str) -> Path:
        """Ensure session directory exists and return path."""
        path = self._session_path(session_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_draft(self, session_id: str, draft_id: str, content: str) -> Path:
        """Save draft content to file.

        Args:
            session_id: Session ID.
            draft_id: Draft ID.
            content: Draft content.

        Returns:
            Path to saved file.
        """
        session_dir = self._ensure_session_dir(session_id)
        drafts_dir = session_dir / "drafts"
        drafts_dir.mkdir(exist_ok=True)

        file_path = drafts_dir / f"{draft_id}.md"
        file_path.write_text(content, encoding="utf-8")
        return file_path

    def load_draft(self, session_id: str, draft_id: str) -> str | None:
        """Load draft content from file.

        Args:
            session_id: Session ID.
            draft_id: Draft ID.

        Returns:
            Draft content or None if not found.
        """
        file_path = self._session_path(session_id) / "drafts" / f"{draft_id}.md"
        if file_path.exists():
            return file_path.read_text(encoding="utf-8")
        return None

    def save_agent_output(
        self, session_id: str, job_id: str, output_id: str, output_type: str, content: str
    ) -> Path:
        """Save agent output to file.

        Args:
            session_id: Session ID.
            job_id: Job ID.
            output_id: Output ID.
            output_type: Type of output (critique, expanded_text, etc.).
            content: Output content.

        Returns:
            Path to saved file.
        """
        session_dir = self._ensure_session_dir(session_id)
        outputs_dir = session_dir / "outputs" / job_id
        outputs_dir.mkdir(parents=True, exist_ok=True)

        file_path = outputs_dir / f"{output_id}_{output_type}.json"
        file_path.write_text(content, encoding="utf-8")
        return file_path

    def save_session_metadata(self, session_id: str, metadata: dict[str, Any]) -> Path:
        """Save session metadata to file.

        Args:
            session_id: Session ID.
            metadata: Metadata dictionary.

        Returns:
            Path to saved file.
        """
        session_dir = self._ensure_session_dir(session_id)
        file_path = session_dir / "metadata.json"

        # Add timestamp
        metadata["last_updated"] = datetime.utcnow().isoformat()

        file_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        return file_path

    def load_session_metadata(self, session_id: str) -> dict[str, Any] | None:
        """Load session metadata from file.

        Args:
            session_id: Session ID.

        Returns:
            Metadata dictionary or None if not found.
        """
        file_path = self._session_path(session_id) / "metadata.json"
        if file_path.exists():
            return json.loads(file_path.read_text(encoding="utf-8"))
        return None

    def delete_session_files(self, session_id: str) -> bool:
        """Delete all files for a session.

        Args:
            session_id: Session ID.

        Returns:
            True if deleted, False if not found.
        """
        import shutil

        session_dir = self._session_path(session_id)
        if session_dir.exists():
            shutil.rmtree(session_dir)
            return True
        return False

    def list_session_drafts(self, session_id: str) -> list[str]:
        """List all draft IDs for a session.

        Args:
            session_id: Session ID.

        Returns:
            List of draft IDs.
        """
        drafts_dir = self._session_path(session_id) / "drafts"
        if not drafts_dir.exists():
            return []
        return [f.stem for f in drafts_dir.glob("*.md")]


# Singleton instance
_storage_service: StorageService | None = None


def get_storage_service() -> StorageService:
    """Get the storage service singleton."""
    global _storage_service
    if _storage_service is None:
        _storage_service = StorageService()
    return _storage_service
