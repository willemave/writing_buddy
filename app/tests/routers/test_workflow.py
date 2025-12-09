"""Tests for workflow router endpoints."""

import pytest
from fastapi.testclient import TestClient


class TestWorkflowRouter:
    """Tests for workflow API endpoints."""

    @pytest.fixture
    def session_with_notes(self, client: TestClient) -> str:
        """Create a session with notes content."""
        response = client.post(
            "/api/v1/sessions",
            json={
                "title": "Notes Session",
                "original_content": "- Point one\n- Point two\n- Point three",
                "content_type": "notes",
            },
        )
        return response.json()["id"]

    @pytest.fixture
    def session_with_existing(self, client: TestClient) -> str:
        """Create a session with existing writing."""
        response = client.post(
            "/api/v1/sessions",
            json={
                "title": "Existing Writing Session",
                "original_content": "This is existing prose that needs critique.",
                "content_type": "existing",
            },
        )
        return response.json()["id"]

    @pytest.fixture
    def session_with_draft(self, client: TestClient) -> tuple[str, str]:
        """Create a session with a draft."""
        session_response = client.post(
            "/api/v1/sessions",
            json={"title": "Session with Draft"},
        )
        session_id = session_response.json()["id"]

        draft_response = client.post(
            f"/api/v1/sessions/{session_id}/drafts",
            json={"content": "This is a draft that can be critiqued."},
        )
        draft_id = draft_response.json()["id"]

        return session_id, draft_id

    def test_expand_notes(self, client: TestClient, session_with_notes: str):
        """Test expanding notes into prose."""
        response = client.post(
            "/api/v1/workflow/expand",
            json={"session_id": session_with_notes},
        )

        assert response.status_code == 200
        data = response.json()
        assert "job_ids" in data
        assert len(data["job_ids"]) == 1
        assert "message" in data

    def test_expand_no_content(self, client: TestClient):
        """Test expanding a session with no content."""
        # Create session without content
        session_response = client.post(
            "/api/v1/sessions",
            json={"title": "Empty Session"},
        )
        session_id = session_response.json()["id"]

        response = client.post(
            "/api/v1/workflow/expand",
            json={"session_id": session_id},
        )

        assert response.status_code == 400

    def test_expand_session_not_found(self, client: TestClient):
        """Test expanding non-existent session."""
        response = client.post(
            "/api/v1/workflow/expand",
            json={"session_id": "non-existent"},
        )

        assert response.status_code == 404

    def test_critique_draft(self, client: TestClient, session_with_draft: tuple[str, str]):
        """Test critiquing a draft."""
        session_id, draft_id = session_with_draft

        response = client.post(
            "/api/v1/workflow/critique",
            json={
                "session_id": session_id,
                "draft_id": draft_id,
                "agent_types": ["critic_ai", "critic_zinsser"],
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["job_ids"]) == 2  # Two critics requested

    def test_critique_current_draft(self, client: TestClient, session_with_draft: tuple[str, str]):
        """Test critiquing without specifying draft (uses current)."""
        session_id, _ = session_with_draft

        response = client.post(
            "/api/v1/workflow/critique",
            json={"session_id": session_id},
        )

        assert response.status_code == 200
        data = response.json()
        # Default is 3 critics
        assert len(data["job_ids"]) == 3

    def test_critique_no_draft(self, client: TestClient):
        """Test critiquing session with no drafts."""
        session_response = client.post(
            "/api/v1/sessions",
            json={"title": "No Drafts"},
        )
        session_id = session_response.json()["id"]

        response = client.post(
            "/api/v1/workflow/critique",
            json={"session_id": session_id},
        )

        assert response.status_code == 404

    def test_expand_and_critique(self, client: TestClient, session_with_notes: str):
        """Test combined expand and critique workflow."""
        response = client.post(
            "/api/v1/workflow/expand-and-critique",
            json={"session_id": session_with_notes},
        )

        assert response.status_code == 200
        data = response.json()
        # 1 expander + 3 critics = 4 jobs
        assert len(data["job_ids"]) == 4

    def test_iterate_with_feedback(self, client: TestClient, session_with_draft: tuple[str, str]):
        """Test iterating on a draft with selected feedback."""
        session_id, draft_id = session_with_draft

        response = client.post(
            "/api/v1/workflow/iterate",
            json={
                "session_id": session_id,
                "draft_id": draft_id,
                "selected_feedback": ["feedback-1", "feedback-2"],
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["job_ids"]) == 1  # Planner job

    def test_iterate_no_feedback(self, client: TestClient, session_with_draft: tuple[str, str]):
        """Test iterating with no feedback selected."""
        session_id, draft_id = session_with_draft

        response = client.post(
            "/api/v1/workflow/iterate",
            json={
                "session_id": session_id,
                "draft_id": draft_id,
                "selected_feedback": [],
            },
        )

        assert response.status_code == 400
