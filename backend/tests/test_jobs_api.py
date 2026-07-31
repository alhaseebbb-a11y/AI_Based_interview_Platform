from uuid import uuid4

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_create_and_list_jobs(api_client) -> None:
    create_response = await api_client.post(
        "/api/jobs",
        json={
            "title": "Senior Python Developer",
            "description": "Design and build async FastAPI services for interviews.",
            "match_threshold": 68,
        },
    )
    assert create_response.status_code == 201
    created_job = create_response.json()
    job_id = created_job["id"]
    assert created_job["title"] == "Senior Python Developer"
    assert created_job["match_threshold"] == 68
    assert created_job["interview_url"].endswith(f"/interview/{job_id}")

    list_response = await api_client.get("/api/jobs")
    assert list_response.status_code == 200
    jobs = list_response.json()
    assert len(jobs) >= 1
    assert jobs[0]["id"] == job_id

    get_response = await api_client.get(f"/api/jobs/{job_id}")
    assert get_response.status_code == 200
    fetched_job = get_response.json()
    assert fetched_job["id"] == job_id
    assert fetched_job["title"] == "Senior Python Developer"

    candidates_response = await api_client.get(f"/api/jobs/{job_id}/candidates")
    assert candidates_response.status_code == 200
    candidates = candidates_response.json()
    assert isinstance(candidates, list)


@pytest.mark.asyncio
async def test_get_non_existent_job(api_client) -> None:
    random_id = uuid4()
    response = await api_client.get(f"/api/jobs/{random_id}")
    assert response.status_code == 404

