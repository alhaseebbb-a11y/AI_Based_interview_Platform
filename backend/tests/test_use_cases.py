from datetime import datetime, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from ai_interview_platform.application.dto.schemas import JobCreate
from ai_interview_platform.application.use_cases.jobs import (
    CreateJobUseCase,
    GetJobByIdUseCase,
    ListJobCandidatesUseCase,
    ListJobsUseCase,
)
from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.entities.job import Job
from ai_interview_platform.domain.enums import CandidateStatus


@pytest.mark.asyncio
async def test_create_job_use_case_returns_interview_url() -> None:
    job_id = uuid4()
    repository = AsyncMock()
    repository.create.return_value = Job(
        id=job_id,
        title="Backend Engineer",
        description="Build APIs",
        match_threshold=70,
        created_at=datetime.now(timezone.utc).replace(tzinfo=None),
    )
    use_case = CreateJobUseCase(repository, "http://localhost:3000")

    response = await use_case.execute(
        JobCreate(
            title="Backend Engineer",
            description="Build APIs for the platform.",
            match_threshold=70,
        )
    )

    assert response.id == job_id
    assert response.interview_url == f"http://localhost:3000/interview/{job_id}"
    repository.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_list_jobs_use_case_returns_sorted_responses() -> None:
    job_one = Job(
        id=uuid4(),
        title="Role A",
        description="Description A for role",
        match_threshold=65,
        created_at=datetime(2026, 1, 1),
    )
    job_two = Job(
        id=uuid4(),
        title="Role B",
        description="Description B for role",
        match_threshold=75,
        created_at=datetime(2026, 1, 2),
    )
    repository = AsyncMock()
    repository.list_all.return_value = [job_two, job_one]
    use_case = ListJobsUseCase(repository, "http://localhost:3000")

    responses = await use_case.execute()

    assert len(responses) == 2
    assert all("/interview/" in item.interview_url for item in responses)


@pytest.mark.asyncio
async def test_get_job_by_id_use_case_success_and_not_found() -> None:
    job_id = uuid4()
    job = Job(
        id=job_id,
        title="Full Stack Engineer",
        description="Build frontend and backend",
        match_threshold=65,
        created_at=datetime(2026, 1, 1),
    )
    repository = AsyncMock()
    repository.get_by_id.side_effect = lambda jid: job if jid == job_id else None
    use_case = GetJobByIdUseCase(repository, "http://localhost:3000")

    res = await use_case.execute(job_id)
    assert res.id == job_id
    assert res.title == "Full Stack Engineer"

    with pytest.raises(HTTPException) as exc_info:
        await use_case.execute(uuid4())
    assert exc_info.value.status_code == 404


@pytest.mark.asyncio
async def test_list_job_candidates_use_case() -> None:
    job_id = uuid4()
    job = Job(
        id=job_id,
        title="Data Engineer",
        description="Build pipelines",
        match_threshold=70,
        created_at=datetime(2026, 1, 1),
    )
    candidate = Candidate(
        id=uuid4(),
        job_id=job_id,
        name="John Doe",
        email="john@example.com",
        resume_url="https://s3.amazonaws.com/resumes/john.pdf",
        status=CandidateStatus.COMPLETED,
        final_score=0.88,
        media_url="https://s3.amazonaws.com/media/john.webm",
        created_at=datetime(2026, 1, 2),
    )
    repository = AsyncMock()
    repository.get_by_id.return_value = job
    repository.get_candidates_for_job.return_value = [candidate]

    use_case = ListJobCandidatesUseCase(repository)
    candidates = await use_case.execute(job_id)

    assert len(candidates) == 1
    assert candidates[0].name == "John Doe"
    assert candidates[0].status == CandidateStatus.COMPLETED
    assert candidates[0].final_score == 0.88

