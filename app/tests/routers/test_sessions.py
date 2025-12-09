"""Tests for session router endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestSessionsRouter:
    """Tests for sessions API endpoints."""

    def test_create_session(self, client: TestClient):
        """Test creating a new session."""
        response = client.post(
            "/api/v1/sessions",
            json={
                "title": "Test Session",
                "description": "A test writing session",
                "original_content": "- Point one\n- Point two",
                "content_type": "notes",
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Test Session"
        assert data["description"] == "A test writing session"
        assert data["original_content"] == "- Point one\n- Point two"
        assert data["content_type"] == "notes"
        assert data["status"] == "active"
        assert "id" in data

    def test_create_session_minimal(self, client: TestClient):
        """Test creating a session with minimal data."""
        response = client.post(
            "/api/v1/sessions",
            json={"title": "Minimal Session"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == "Minimal Session"
        assert data["description"] is None
        assert data["content_type"] == "notes"

    def test_create_session_invalid(self, client: TestClient):
        """Test creating a session with invalid data."""
        response = client.post(
            "/api/v1/sessions",
            json={"title": ""},  # Empty title
        )

        assert response.status_code == 422

    def test_list_sessions(self, client: TestClient):
        """Test listing sessions."""
        # Create some sessions
        for i in range(3):
            client.post("/api/v1/sessions", json={"title": f"Session {i}"})

        response = client.get("/api/v1/sessions")

        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        assert "total" in data
        assert data["total"] >= 3
        assert len(data["sessions"]) >= 3

    def test_list_sessions_with_filter(self, client: TestClient):
        """Test listing sessions with status filter."""
        response = client.get("/api/v1/sessions?status=active")

        assert response.status_code == 200
        data = response.json()
        for session in data["sessions"]:
            assert session["status"] == "active"

    def test_get_session(self, client: TestClient):
        """Test getting a specific session."""
        # Create a session
        create_response = client.post(
            "/api/v1/sessions",
            json={"title": "Test Get Session"},
        )
        session_id = create_response.json()["id"]

        # Get the session
        response = client.get(f"/api/v1/sessions/{session_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == session_id
        assert data["title"] == "Test Get Session"
        assert "drafts" in data
        assert "jobs" in data

    def test_get_session_not_found(self, client: TestClient):
        """Test getting a non-existent session."""
        response = client.get("/api/v1/sessions/non-existent-id")

        assert response.status_code == 404

    def test_update_session(self, client: TestClient):
        """Test updating a session."""
        # Create a session
        create_response = client.post(
            "/api/v1/sessions",
            json={"title": "Original Title"},
        )
        session_id = create_response.json()["id"]

        # Update the session
        response = client.patch(
            f"/api/v1/sessions/{session_id}",
            json={"title": "Updated Title", "description": "New description"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Title"
        assert data["description"] == "New description"

    def test_update_session_status(self, client: TestClient):
        """Test archiving a session."""
        # Create a session
        create_response = client.post(
            "/api/v1/sessions",
            json={"title": "To Archive"},
        )
        session_id = create_response.json()["id"]

        # Archive the session
        response = client.patch(
            f"/api/v1/sessions/{session_id}",
            json={"status": "archived"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "archived"

    def test_delete_session(self, client: TestClient):
        """Test deleting a session."""
        # Create a session
        create_response = client.post(
            "/api/v1/sessions",
            json={"title": "To Delete"},
        )
        session_id = create_response.json()["id"]

        # Delete the session
        response = client.delete(f"/api/v1/sessions/{session_id}")
        assert response.status_code == 204

        # Verify it's gone
        get_response = client.get(f"/api/v1/sessions/{session_id}")
        assert get_response.status_code == 404

    def test_delete_session_not_found(self, client: TestClient):
        """Test deleting a non-existent session."""
        response = client.delete("/api/v1/sessions/non-existent-id")
        assert response.status_code == 404
