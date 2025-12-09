"""Tests for draft router endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestDraftsRouter:
    """Tests for drafts API endpoints."""

    @pytest.fixture
    def session_id(self, client: TestClient) -> str:
        """Create a test session and return its ID."""
        response = client.post(
            "/api/v1/sessions",
            json={
                "title": "Test Session for Drafts",
                "original_content": "Test content",
            },
        )
        return response.json()["id"]

    def test_create_draft(self, client: TestClient, session_id: str):
        """Test creating a new draft."""
        response = client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={
                "content": "This is my first draft content.",
                "source_type": "user",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["content"] == "This is my first draft content."
        assert data["source_type"] == "user"
        assert data["version"] == 1
        assert data["is_current"] is True
        assert data["session_id"] == session_id

    def test_create_multiple_drafts_versions(self, client: TestClient, session_id: str):
        """Test that creating drafts increments version and updates is_current."""
        # Create first draft
        response1 = client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "Draft 1"},
        )
        draft1_id = response1.json()["id"]
        assert response1.json()["version"] == 1
        assert response1.json()["is_current"] is True

        # Create second draft
        response2 = client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "Draft 2"},
        )
        draft2_id = response2.json()["id"]
        assert response2.json()["version"] == 2
        assert response2.json()["is_current"] is True

        # Verify first draft is no longer current
        get_response = client.get(f"/api/v1/sessions/{session_id}/drafts/{draft1_id}")
        assert get_response.json()["is_current"] is False

    def test_list_drafts(self, client: TestClient, session_id: str):
        """Test listing drafts for a session."""
        # Create some drafts
        for i in range(3):
            client.post(
                f"/api/v1/sessions/{session_id}/drafts",
                json={"content": f"Draft {i}"},
            )

        response = client.get(f"/api/v1/sessions/{session_id}/drafts")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        # Should be ordered by version descending
        assert data[0]["version"] == 3
        assert data[2]["version"] == 1

    def test_get_current_draft(self, client: TestClient, session_id: str):
        """Test getting the current draft."""
        # Create drafts
        client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "First draft"},
        )
        client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "Current draft"},
        )

        response = client.get(f"/api/v1/sessions/{session_id}/drafts/current")

        assert response.status_code == 200
        data = response.json()
        assert data["content"] == "Current draft"
        assert data["is_current"] is True

    def test_get_current_draft_none(self, client: TestClient, session_id: str):
        """Test getting current draft when none exists."""
        response = client.get(f"/api/v1/sessions/{session_id}/drafts/current")

        assert response.status_code == 404

    def test_get_specific_draft(self, client: TestClient, session_id: str):
        """Test getting a specific draft by ID."""
        create_response = client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "Specific draft"},
        )
        draft_id = create_response.json()["id"]

        response = client.get(f"/api/v1/sessions/{session_id}/drafts/{draft_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == draft_id
        assert data["content"] == "Specific draft"

    def test_set_current_draft(self, client: TestClient, session_id: str):
        """Test setting a specific draft as current."""
        # Create drafts
        response1 = client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "Draft 1"},
        )
        draft1_id = response1.json()["id"]

        client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "Draft 2"},
        )

        # Set draft 1 as current
        response = client.post(
            f"/api/v1/sessions/{session_id}/drafts/{draft1_id}/set-current"
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == draft1_id
        assert data["is_current"] is True

        # Verify via current endpoint
        current_response = client.get(f"/api/v1/sessions/{session_id}/drafts/current")
        assert current_response.json()["id"] == draft1_id

    def test_draft_session_not_found(self, client: TestClient):
        """Test draft operations with non-existent session."""
        response = client.post(
            "/api/v1/sessions/non-existent/drafts",
            json={"content": "Test"},
        )
        assert response.status_code == 404

        response = client.get("/api/v1/sessions/non-existent/drafts")
        assert response.status_code == 404
