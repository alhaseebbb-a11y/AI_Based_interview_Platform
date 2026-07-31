from datetime import datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from ai_interview_platform.application.use_cases.proctoring import (
    LogProctoringEventUseCase,
    SubmitAnswerUseCase,
)
from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.enums import CandidateStatus, ProctorEventType


@pytest.mark.asyncio
async def test_log_proctoring_event_first_offense_warning() -> None:
    candidate_id = uuid4()
    candidate = Candidate(
        id=candidate_id,
        job_id=uuid4(),
        name="Test Candidate",
        email="test@example.com",
        resume_url=None,
        status=CandidateStatus.PASSED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    repo = AsyncMock()
    repo.get_by_id.return_value = candidate
    repo.log_proctoring_event.return_value = 1

    use_case = LogProctoringEventUseCase(repo)
    result = await use_case.execute(candidate_id, ProctorEventType.TAB_SWITCH)

    assert result["status"] == "warning_logged"
    assert result["session_active"] is True
    assert result["warning_count"] == 1
    repo.update_status.assert_not_called()


@pytest.mark.asyncio
async def test_log_proctoring_event_second_offense_disqualifies() -> None:
    candidate_id = uuid4()
    candidate = Candidate(
        id=candidate_id,
        job_id=uuid4(),
        name="Test Candidate",
        email="test@example.com",
        resume_url=None,
        status=CandidateStatus.PASSED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    repo = AsyncMock()
    repo.get_by_id.return_value = candidate
    repo.log_proctoring_event.return_value = 2

    use_case = LogProctoringEventUseCase(repo)
    result = await use_case.execute(candidate_id, ProctorEventType.FOCUS_LOST)

    assert result["status"] == "disqualified"
    assert result["session_active"] is False
    assert result["warning_count"] == 2
    repo.update_status.assert_awaited_once_with(
        candidate_id=candidate_id,
        status=CandidateStatus.DISQUALIFIED,
    )


@pytest.mark.asyncio
async def test_submit_answer_use_case() -> None:
    candidate_id = uuid4()
    question_id = uuid4()
    candidate = Candidate(
        id=candidate_id,
        job_id=uuid4(),
        name="Test Candidate",
        email="test@example.com",
        resume_url=None,
        status=CandidateStatus.PASSED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    cand_repo = AsyncMock()
    cand_repo.get_by_id.return_value = candidate
    job_repo = AsyncMock()
    llm = AsyncMock()

    use_case = SubmitAnswerUseCase(cand_repo, job_repo, llm)
    res = await use_case.execute(candidate_id, question_id, "This is my detailed technical answer.")

    assert res["status"] == "saved"
    assert "ai_score" in res
    assert "ai_feedback" in res

    cand_repo.save_answer.assert_awaited_once_with(
        candidate_id=candidate_id,
        question_id=question_id,
        answer_text="This is my detailed technical answer.",
    )


@pytest.mark.asyncio
async def test_submit_answer_blocks_disqualified_candidate() -> None:
    candidate_id = uuid4()
    disqualified_candidate = Candidate(
        id=candidate_id,
        job_id=uuid4(),
        name="Test Candidate",
        email="test@example.com",
        resume_url=None,
        status=CandidateStatus.DISQUALIFIED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    cand_repo = AsyncMock()
    cand_repo.get_by_id.return_value = disqualified_candidate
    job_repo = AsyncMock()
    llm = AsyncMock()

    use_case = SubmitAnswerUseCase(cand_repo, job_repo, llm)
    with pytest.raises(HTTPException) as exc_info:
        await use_case.execute(candidate_id, uuid4(), "Answer attempt")

    assert exc_info.value.status_code == 403
