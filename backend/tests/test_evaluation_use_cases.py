from datetime import datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from ai_interview_platform.application.dto.schemas import LLMAnswerEvaluation
from ai_interview_platform.application.use_cases.evaluation import (
    EvaluateAnswerUseCase,
    FinalizeCandidateScoreUseCase,
)
from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.entities.job import Job
from ai_interview_platform.domain.enums import CandidateStatus


@pytest.mark.asyncio
async def test_evaluate_answer_use_case() -> None:
    candidate_id = uuid4()
    job_id = uuid4()
    question_id = uuid4()

    candidate = Candidate(
        id=candidate_id,
        job_id=job_id,
        name="Alice Tester",
        email="alice@example.com",
        resume_url=None,
        status=CandidateStatus.PASSED,
        final_score=None,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )
    job = Job(
        id=job_id,
        title="Python Dev",
        description="FastAPI role",
        match_threshold=70,
        created_at=datetime(2026, 1, 1),
    )

    cand_repo = AsyncMock()
    cand_repo.get_by_id.return_value = candidate
    job_repo = AsyncMock()
    job_repo.get_by_id.return_value = job

    llm = AsyncMock()
    llm.evaluate_answer.return_value = LLMAnswerEvaluation(
        score=0.92,
        feedback="Excellent understanding of async DB sessions.",
    )

    use_case = EvaluateAnswerUseCase(cand_repo, job_repo, llm)
    result = await use_case.execute(
        candidate_id=candidate_id,
        question_id=question_id,
        question_text="Explain async sessions in SQLAlchemy 2.0.",
        answer_text="Async sessions allow non-blocking queries using asyncpg.",
    )

    assert result["score"] == 0.92
    assert result["feedback"] == "Excellent understanding of async DB sessions."
    cand_repo.save_answer_evaluation.assert_awaited_once_with(
        candidate_id=candidate_id,
        question_id=question_id,
        ai_score=0.92,
        ai_feedback="Excellent understanding of async DB sessions.",
    )


@pytest.mark.asyncio
async def test_finalize_candidate_score_use_case() -> None:
    candidate_id = uuid4()
    # The mock get_by_id simulates candidate after finalize sets status to COMPLETED
    candidate_after_finalize = Candidate(
        id=candidate_id,
        job_id=uuid4(),
        name="Bob Tester",
        email="bob@example.com",
        resume_url=None,
        status=CandidateStatus.COMPLETED,
        final_score=0.88,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    cand_repo = AsyncMock()
    # First call (initial check) and second call (post-finalize fetch) both return updated candidate
    cand_repo.get_by_id.return_value = candidate_after_finalize
    cand_repo.finalize_candidate_score.return_value = 0.88

    use_case = FinalizeCandidateScoreUseCase(cand_repo)
    res = await use_case.execute(candidate_id)

    assert res["final_score"] == 0.88
    # Status should be the actual status from the candidate entity (COMPLETED in this scenario)
    assert res["status"] == "COMPLETED"
    cand_repo.finalize_candidate_score.assert_awaited_once_with(candidate_id)


@pytest.mark.asyncio
async def test_finalize_candidate_score_use_case_rejected() -> None:
    candidate_id = uuid4()
    # Simulate a candidate who scored below the threshold and was set to REJECTED
    candidate_after_finalize = Candidate(
        id=candidate_id,
        job_id=uuid4(),
        name="Carol Tester",
        email="carol@example.com",
        resume_url=None,
        status=CandidateStatus.REJECTED,
        final_score=0.30,
        media_url=None,
        created_at=datetime(2026, 1, 1),
    )

    cand_repo = AsyncMock()
    cand_repo.get_by_id.return_value = candidate_after_finalize
    cand_repo.finalize_candidate_score.return_value = 0.30

    use_case = FinalizeCandidateScoreUseCase(cand_repo)
    res = await use_case.execute(candidate_id)

    assert res["final_score"] == 0.30
    # Status must reflect rejection, not hardcoded COMPLETED
    assert res["status"] == "REJECTED"
