from uuid import UUID

from fastapi import HTTPException

from ai_interview_platform.domain.enums import CandidateStatus, ProctorEventType
from ai_interview_platform.domain.interfaces.candidate_repository import (
    CandidateRepository,
)
from ai_interview_platform.domain.interfaces.job_repository import JobRepository
from ai_interview_platform.domain.interfaces.llm_service import LLMService
from ai_interview_platform.domain.interfaces.storage import ObjectStorage


class LogProctoringEventUseCase:
    def __init__(self, candidate_repository: CandidateRepository) -> None:
        self._candidate_repository = candidate_repository

    async def execute(
        self, candidate_id: UUID, event_type: ProctorEventType
    ) -> dict[str, str | bool | int]:
        candidate = await self._candidate_repository.get_by_id(candidate_id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")

        if candidate.status == CandidateStatus.DISQUALIFIED:
            return {
                "status": "disqualified",
                "session_active": False,
                "warning_count": 2,
            }

        count = await self._candidate_repository.log_proctoring_event(
            candidate_id=candidate_id,
            event_type=event_type,
        )

        if count >= 2:
            await self._candidate_repository.update_status(
                candidate_id=candidate_id,
                status=CandidateStatus.DISQUALIFIED,
            )
            return {
                "status": "disqualified",
                "session_active": False,
                "warning_count": count,
            }

        return {
            "status": "warning_logged",
            "session_active": True,
            "warning_count": count,
        }


class SubmitAnswerUseCase:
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
        self, candidate_id: UUID, question_id: UUID, answer_text: str
    ) -> dict[str, str | float]:
        candidate = await self._candidate_repository.get_by_id(candidate_id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")

        if candidate.status == CandidateStatus.DISQUALIFIED:
            raise HTTPException(
                status_code=403,
                detail="Session has been terminated due to proctoring violation.",
            )

        # 1. Save answer text to database
        await self._candidate_repository.save_answer(
            candidate_id=candidate_id,
            question_id=question_id,
            answer_text=answer_text,
        )

        # 2. Evaluate answer quality with LLM
        job = await self._job_repository.get_by_id(candidate.job_id)
        job_desc = job.description if job else ""
        questions_with_ids = await self._candidate_repository.get_questions_with_ids(candidate_id)
        matched_q = next((q for q in questions_with_ids if str(q["id"]) == str(question_id)), None)
        q_text = matched_q["question_text"] if matched_q else "Technical Question"

        evaluation = await self._llm_service.evaluate_answer(
            job_description=job_desc,
            question_text=q_text,
            answer_text=answer_text,
        )

        # 3. Save score & feedback to database
        await self._candidate_repository.save_answer_evaluation(
            candidate_id=candidate_id,
            question_id=question_id,
            ai_score=evaluation.score,
            ai_feedback=evaluation.feedback,
        )

        return {
            "status": "saved",
            "ai_score": evaluation.score,
            "ai_feedback": evaluation.feedback,
        }



class UploadMediaChunkUseCase:
    def __init__(
        self,
        candidate_repository: CandidateRepository,
        storage: ObjectStorage,
    ) -> None:
        self._candidate_repository = candidate_repository
        self._storage = storage

    async def execute(
        self, candidate_id: UUID, chunk_bytes: bytes
    ) -> dict[str, str]:
        candidate = await self._candidate_repository.get_by_id(candidate_id)
        if candidate is None:
            raise HTTPException(status_code=404, detail="Candidate not found.")

        file_key = f"recordings/{candidate_id}_session.webm"
        media_url = await self._storage.append_bytes(
            file_key, chunk_bytes, "video/webm"
        )
        await self._candidate_repository.update_media_url(candidate_id, media_url)

        return {"status": "uploaded", "media_url": media_url}

