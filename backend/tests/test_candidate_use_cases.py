from datetime import datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from ai_interview_platform.application.dto.schemas import (
    LLMResumeScreening,
)
from ai_interview_platform.application.use_cases.candidates import (
    CandidateApplyUseCase,
)
from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.entities.job import Job
from ai_interview_platform.domain.enums import CandidateStatus


@pytest.mark.asyncio
async def test_candidate_apply_use_case_pass_threshold() -> None:
    job_id = uuid4()
    candidate_id = uuid4()

    job = Job(
        id=job_id,
        title="Python Engineer",
        description="Build FastAPI microservices.",
        match_threshold=65,
        created_at=datetime(2026, 1, 1),
    )
    initial_candidate = Candidate(
        id=candidate_id,
        job_id=job_id,
        name="Alice Smith",
        email="alice@example.com",
        resume_url="https://s3.amazonaws.com/resumes/alice.pdf",
        status=CandidateStatus.PENDING,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )
    passed_candidate = Candidate(
        id=candidate_id,
        job_id=job_id,
        name="Alice Smith",
        email="alice@example.com",
        resume_url="https://s3.amazonaws.com/resumes/alice.pdf",
        status=CandidateStatus.PASSED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    job_repo = AsyncMock()
    job_repo.get_by_id.return_value = job

    cand_repo = AsyncMock()
    cand_repo.create.return_value = initial_candidate
    cand_repo.update_status.return_value = passed_candidate

    storage = AsyncMock()
    storage.upload.return_value = "https://s3.amazonaws.com/resumes/alice.pdf"

    llm = AsyncMock()
    llm.screen_resume.return_value = LLMResumeScreening(
        match_score=85,
        reason="Strong Python and FastAPI background.",
    )
    llm.generate_questions.return_value = [
        "Explain async/await in FastAPI.",
        "How do you optimize SQLAlchemy queries?",
        "Describe your experience with WebRTC.",
    ]

    parser = AsyncMock()
    parser.parse_pdf.return_value = "Alice Smith resume text with FastAPI experience."

    use_case = CandidateApplyUseCase(
        job_repository=job_repo,
        candidate_repository=cand_repo,
        storage=storage,
        llm_service=llm,
        resume_parser=parser,
    )

    result = await use_case.execute(
        job_id=job_id,
        name="Alice Smith",
        email="alice@example.com",
        file_bytes=b"%PDF-test",
        filename="alice.pdf",
    )

    assert result.candidate_id == candidate_id
    assert result.status == CandidateStatus.PASSED
    assert result.match_score == 85
    assert len(result.questions) == 3
    cand_repo.save_questions.assert_awaited_once_with(
        job_id=job_id,
        candidate_id=candidate_id,
        questions=result.questions,
    )


@pytest.mark.asyncio
async def test_candidate_apply_use_case_rejected_below_threshold() -> None:
    job_id = uuid4()
    candidate_id = uuid4()

    job = Job(
        id=job_id,
        title="Senior Python Architect",
        description="Lead backend architecture.",
        match_threshold=70,
        created_at=datetime(2026, 1, 1),
    )
    initial_candidate = Candidate(
        id=candidate_id,
        job_id=job_id,
        name="Bob Junior",
        email="bob@example.com",
        resume_url="https://s3.amazonaws.com/resumes/bob.pdf",
        status=CandidateStatus.PENDING,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )
    rejected_candidate = Candidate(
        id=candidate_id,
        job_id=job_id,
        name="Bob Junior",
        email="bob@example.com",
        resume_url="https://s3.amazonaws.com/resumes/bob.pdf",
        status=CandidateStatus.REJECTED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    job_repo = AsyncMock()
    job_repo.get_by_id.return_value = job

    cand_repo = AsyncMock()
    cand_repo.create.return_value = initial_candidate
    cand_repo.update_status.return_value = rejected_candidate

    storage = AsyncMock()
    storage.upload.return_value = "https://s3.amazonaws.com/resumes/bob.pdf"

    llm = AsyncMock()
    llm.screen_resume.return_value = LLMResumeScreening(
        match_score=45,
        reason="Does not meet minimum experience requirements.",
    )

    parser = AsyncMock()
    parser.parse_pdf.return_value = "Bob Junior resume text."

    use_case = CandidateApplyUseCase(
        job_repository=job_repo,
        candidate_repository=cand_repo,
        storage=storage,
        llm_service=llm,
        resume_parser=parser,
    )

    result = await use_case.execute(
        job_id=job_id,
        name="Bob Junior",
        email="bob@example.com",
        file_bytes=b"%PDF-test",
        filename="bob.pdf",
    )

    assert result.candidate_id == candidate_id
    assert result.status == CandidateStatus.REJECTED
    assert result.match_score == 45
    assert result.questions == []
    cand_repo.save_questions.assert_not_called()
