from uuid import UUID

from fastapi import HTTPException

from ai_interview_platform.domain.interfaces.candidate_repository import (
    CandidateRepository,
)
from ai_interview_platform.domain.interfaces.job_repository import JobRepository
from ai_interview_platform.domain.interfaces.llm_service import LLMService


class EvaluateAnswerUseCase:
    def __init__(
        self,
        candidate_repository: CandidateRepository,
        job_repository: JobRepository,
        llm_service: LLMService,
    ) -> None:
        self._candidate_repository = candidate_repository
        self._job_repository = job_repository
        self._llm_service = llm_service

    async def execute(
        self, candidate_id: UUID, question_id: UUID, question_text: str, answer_text: str
    ) -> dict[str, float | str]:
        candidate = await self._candidate_repository.get_by_id(candidate_id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")

        job = await self._job_repository.get_by_id(candidate.job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job posting not found.")

        evaluation = await self._llm_service.evaluate_answer(
            job_description=job.description,
            question_text=question_text,
            answer_text=answer_text,
        )

        await self._candidate_repository.save_answer_evaluation(
            candidate_id=candidate_id,
            question_id=question_id,
            ai_score=evaluation.score,
            ai_feedback=evaluation.feedback,
        )

        return {
            "score": evaluation.score,
            "feedback": evaluation.feedback,
        }


class FinalizeCandidateScoreUseCase:
    def __init__(self, candidate_repository: CandidateRepository) -> None:
        self._candidate_repository = candidate_repository

    async def execute(self, candidate_id: UUID) -> dict[str, str | float]:
        candidate = await self._candidate_repository.get_by_id(candidate_id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")

        final_score = await self._candidate_repository.finalize_candidate_score(
            candidate_id
        )

        # Fetch the updated candidate to get the actual status set by finalize_candidate_score
        updated_candidate = await self._candidate_repository.get_by_id(candidate_id)
        actual_status = updated_candidate.status.value if updated_candidate else "COMPLETED"

        return {
            "candidate_id": str(candidate_id),
            "final_score": final_score,
            "status": actual_status,
        }

