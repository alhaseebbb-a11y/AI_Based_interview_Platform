import pytest
import uuid
from datetime import datetime
from fastapi.testclient import TestClient

from ai_interview_platform.domain.enums import CandidateStatus, UserRole
from ai_interview_platform.infrastructure.database.models import (
    CandidateModel,
    FeedbackModel,
    JobModel,
    UserModel,
)
from ai_interview_platform.infrastructure.security.auth import hash_password


@pytest.mark.asyncio
async def test_feedback_flow_and_validation(db_session, api_client):
    # 1. Create Job and Candidate with status COMPLETED
    job = JobModel(
        title="Senior Python Architect",
        description="Build scalable distributed systems with Python and async microservices.",
        match_threshold=60,
        num_questions=5,
    )
    db_session.add(job)
    await db_session.flush()

    candidate = CandidateModel(
        job_id=job.id,
        name="Feedback Tester",
        email="feedback.tester@example.com",
        status=CandidateStatus.COMPLETED,
        final_score=0.88,
    )
    db_session.add(candidate)
    await db_session.commit()

    cand_id_str = str(candidate.id)

    # 2. Test getting feedback before submission -> 404
    resp = await api_client.get(f"/api/sessions/{cand_id_str}/feedback")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "No feedback submitted for this candidate session."

    # 3. Test invalid rating: rating = 0 -> 400 Bad Request or 422 Unprocessable Entity
    resp = await api_client.post(
        f"/api/sessions/{cand_id_str}/feedback",
        json={"rating": 0, "comment": "Invalid rating"},
    )
    assert resp.status_code in (400, 422)

    # 4. Test invalid rating: rating = 6 -> 400 Bad Request or 422 Unprocessable Entity
    resp = await api_client.post(
        f"/api/sessions/{cand_id_str}/feedback",
        json={"rating": 6, "comment": "Too high rating"},
    )
    assert resp.status_code in (400, 422)

    # 5. Submit valid feedback -> 201 Created
    resp = await api_client.post(
        f"/api/sessions/{cand_id_str}/feedback",
        json={"rating": 5, "comment": "The technical interview experience was excellent."},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["candidate_id"] == cand_id_str
    assert data["rating"] == 5
    assert data["comment"] == "The technical interview experience was excellent."
    assert "id" in data

    # 6. Test duplicate feedback submission -> 400 Bad Request
    resp_dup = await api_client.post(
        f"/api/sessions/{cand_id_str}/feedback",
        json={"rating": 4, "comment": "Trying to submit second time"},
    )
    assert resp_dup.status_code == 400
    assert "already" in resp_dup.json()["detail"].lower()

    # 7. Test fetching feedback directly -> 200 OK
    resp_get = await api_client.get(f"/api/sessions/{cand_id_str}/feedback")
    assert resp_get.status_code == 200
    assert resp_get.json()["rating"] == 5

    # 8. Test candidate details endpoint -> includes feedback
    resp_details = await api_client.get(f"/api/candidates/{cand_id_str}/details")
    assert resp_details.status_code == 200
    details_data = resp_details.json()
    assert details_data["feedback"] is not None
    assert details_data["feedback"]["rating"] == 5
    assert details_data["feedback"]["comment"] == "The technical interview experience was excellent."
