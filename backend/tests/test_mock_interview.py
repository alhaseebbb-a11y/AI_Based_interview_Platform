import pytest
from httpx import AsyncClient
from ai_interview_platform.domain.enums import UserRole
from ai_interview_platform.infrastructure.security.auth import AuthenticatedUser as User, create_access_token, hash_password
from ai_interview_platform.infrastructure.database.models import UserModel


@pytest.mark.asyncio
async def test_mock_interview_full_flow_and_isolation(db_session, api_client: AsyncClient):
    # 1. Create Candidate User
    cand_user = UserModel(
        name="Mock Candidate Tester",
        email="mock.candidate@example.com",
        hashed_password=hash_password("candidate123"),
        role=UserRole.CANDIDATE,
    )
    db_session.add(cand_user)
    await db_session.commit()
    await db_session.refresh(cand_user)

    # Generate Auth Token
    token = create_access_token(user_id=str(cand_user.id), email=cand_user.email, role="CANDIDATE", name=cand_user.name)
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create Mock Interview
    resp = await api_client.post(
        "/api/candidate/mock-interviews",
        data={"job_role": "Python Developer", "question_count": 5},
        headers=headers,
    )
    assert resp.status_code == 201
    mock_data = resp.json()
    mock_id = mock_data["id"]
    assert mock_data["job_role"] == "Python Developer"
    assert mock_data["question_count"] == 5
    assert mock_data["candidate_id"] == str(cand_user.id)

    # 3. Generate Questions (Triggers Ollama / Real LLM or mock fallback in test)
    gen_resp = await api_client.post(
        f"/api/candidate/mock-interviews/{mock_id}/generate",
        headers=headers,
    )
    assert gen_resp.status_code == 200
    questions = gen_resp.json()
    assert len(questions) == 5
    q1_id = questions[0]["id"]

    # 4. Submit Answer for Question 1
    ans_resp = await api_client.post(
        f"/api/candidate/mock-interviews/{mock_id}/questions/{q1_id}/answer",
        json={"answer_text": "A list is mutable whereas a tuple is immutable in Python."},
        headers=headers,
    )
    assert ans_resp.status_code == 200
    q1_eval = ans_resp.json()
    assert q1_eval["candidate_answer"] == "A list is mutable whereas a tuple is immutable in Python."
    assert q1_eval["expected_answer"] is not None
    assert q1_eval["ai_score"] is not None
    assert 0.0 <= q1_eval["ai_score"] <= 10.0

    # 5. Complete Mock Interview
    complete_resp = await api_client.post(
        f"/api/candidate/mock-interviews/{mock_id}/complete",
        headers=headers,
    )
    assert complete_resp.status_code == 200
    final_detail = complete_resp.json()
    assert final_detail["status"] == "COMPLETED"
    assert final_detail["final_score"] is not None
    assert 0.0 <= final_detail["final_score"] <= 10.0

    # 6. Submit Mock Feedback
    fb_resp = await api_client.post(
        f"/api/candidate/mock-interviews/{mock_id}/feedback",
        json={"rating": 5, "comment": "Great mock interview practice experience!"},
        headers=headers,
    )
    assert fb_resp.status_code == 201
    fb_data = fb_resp.json()
    assert fb_data["rating"] == 5
    assert fb_data["comment"] == "Great mock interview practice experience!"

    # 7. Security Isolation Check: Other Candidate cannot view Candidate A's mock interview
    cand_b = UserModel(
        name="Candidate B",
        email="candidate.b@example.com",
        hashed_password=hash_password("password123"),
        role=UserRole.CANDIDATE,
    )
    db_session.add(cand_b)
    await db_session.commit()
    await db_session.refresh(cand_b)

    token_b = create_access_token(user_id=str(cand_b.id), email=cand_b.email, role="CANDIDATE", name=cand_b.name)
    headers_b = {"Authorization": f"Bearer {token_b}"}

    resp_b = await api_client.get(
        f"/api/candidate/mock-interviews/{mock_id}",
        headers=headers_b,
    )
    assert resp_b.status_code == 404
