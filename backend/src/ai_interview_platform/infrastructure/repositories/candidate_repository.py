from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.enums import CandidateStatus, ProctorEventType
from ai_interview_platform.domain.interfaces.candidate_repository import (
    CandidateRepository,
)
from ai_interview_platform.infrastructure.database.models import (
    CandidateModel,
    FeedbackModel,
    JobModel,
    ProctoringEventModel,
    QuestionModel,
    ResponseModel,
)
from ai_interview_platform.infrastructure.repositories.mappers import (
    candidate_model_to_entity,
)


class SqlAlchemyCandidateRepository(CandidateRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        job_id: UUID,
        name: str,
        email: str,
        resume_url: str | None = None,
        status: CandidateStatus = CandidateStatus.PENDING,
    ) -> Candidate:
        model = CandidateModel(
            job_id=job_id,
            name=name,
            email=email,
            resume_url=resume_url,
            status=status,
        )
        self._session.add(model)
        await self._session.flush()
        await self._session.refresh(model)
        return candidate_model_to_entity(model)

    async def get_by_id(self, candidate_id: UUID) -> Candidate | None:
        result = await self._session.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        model = result.scalar_one_or_none()
        if model is None:
            return None
        return candidate_model_to_entity(model)

    async def update_status(
        self, candidate_id: UUID, status: CandidateStatus
    ) -> Candidate:
        result = await self._session.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        model = result.scalar_one()
        model.status = status
        await self._session.flush()
        await self._session.refresh(model)
        return candidate_model_to_entity(model)

    async def save_questions(
        self, job_id: UUID, candidate_id: UUID, questions: list[str]
    ) -> None:
        if hasattr(questions, "questions"):
            questions = getattr(questions, "questions")
        for idx, text in enumerate(questions):
            q_model = QuestionModel(
                job_id=job_id,
                candidate_id=candidate_id,
                question_text=str(text),
                order_index=idx,
            )
            self._session.add(q_model)
        await self._session.flush()


    async def get_questions(self, candidate_id: UUID) -> list[str]:
        result = await self._session.execute(
            select(QuestionModel)
            .where(QuestionModel.candidate_id == candidate_id)
            .order_by(QuestionModel.order_index.asc())
        )
        return [model.question_text for model in result.scalars().all()]

    async def get_questions_with_ids(self, candidate_id: UUID) -> list[dict]:
        result = await self._session.execute(
            select(QuestionModel)
            .where(QuestionModel.candidate_id == candidate_id)
            .order_by(QuestionModel.order_index.asc())
        )
        return [
            {
                "id": model.id,
                "question_text": model.question_text,
                "order_index": model.order_index,
            }
            for model in result.scalars().all()
        ]

    async def log_proctoring_event(
        self, candidate_id: UUID, event_type: ProctorEventType
    ) -> int:
        event = ProctoringEventModel(
            candidate_id=candidate_id,
            event_type=event_type,
        )
        self._session.add(event)
        await self._session.flush()

        count_result = await self._session.execute(
            select(func.count(ProctoringEventModel.id)).where(
                ProctoringEventModel.candidate_id == candidate_id
            )
        )
        return count_result.scalar_one()

    async def save_answer(
        self, candidate_id: UUID, question_id: UUID, answer_text: str
    ) -> None:
        response_model = ResponseModel(
            candidate_id=candidate_id,
            question_id=question_id,
            answer_text=answer_text,
        )
        self._session.add(response_model)
        await self._session.flush()

    async def update_media_url(
        self, candidate_id: UUID, media_url: str
    ) -> Candidate:
        result = await self._session.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        model = result.scalar_one()
        model.media_url = media_url
        await self._session.flush()
        await self._session.refresh(model)
        return candidate_model_to_entity(model)

    async def save_answer_evaluation(

        self, candidate_id: UUID, question_id: UUID, ai_score: float, ai_feedback: str
    ) -> None:
        result = await self._session.execute(
            select(ResponseModel).where(
                ResponseModel.candidate_id == candidate_id,
                ResponseModel.question_id == question_id,
            )
        )
        response_model = result.scalar_one_or_none()
        if response_model:
            response_model.ai_score = ai_score
            response_model.ai_feedback = ai_feedback
            await self._session.flush()

    async def get_candidate_responses(self, candidate_id: UUID) -> list[dict]:
        # Fetch all questions generated for candidate
        q_result = await self._session.execute(
            select(QuestionModel)
            .where(QuestionModel.candidate_id == candidate_id)
            .order_by(QuestionModel.order_index.asc())
        )
        questions = q_result.scalars().all()

        # Fetch all responses saved for candidate
        r_result = await self._session.execute(
            select(ResponseModel).where(ResponseModel.candidate_id == candidate_id)
        )
        responses_map = {r.question_id: r for r in r_result.scalars().all()}

        responses = []
        for q in questions:
            resp_model = responses_map.get(q.id)
            if resp_model and resp_model.answer_text and resp_model.answer_text.strip():
                ans_text = resp_model.answer_text
                score = resp_model.ai_score if resp_model.ai_score is not None else 0.0
                feedback = resp_model.ai_feedback or "Evaluated response."
                created_at = resp_model.created_at
            else:
                ans_text = "[No Answer Submitted]"
                score = 0.0
                feedback = "Candidate did not submit a response for this technical question."
                created_at = datetime.utcnow()

            responses.append({
                "question_id": str(q.id),
                "question_text": q.question_text,
                "answer_text": ans_text,
                "ai_score": round(float(score), 2),
                "ai_feedback": feedback,
                "created_at": str(created_at),
            })
        return responses

    async def finalize_candidate_score(self, candidate_id: UUID) -> float:
        responses = await self.get_candidate_responses(candidate_id)
        total_questions = len(responses)

        if total_questions > 0:
            total_score_sum = sum(r["ai_score"] for r in responses)
            final_score = round(total_score_sum / total_questions, 2)
        else:
            final_score = 0.0

        cand_result = await self._session.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        model = cand_result.scalar_one()
        model.final_score = final_score

        # Check job threshold to set status: COMPLETED (Passed) or REJECTED (Failed)
        job_result = await self._session.execute(
            select(JobModel).where(JobModel.id == model.job_id)
        )
        job = job_result.scalar_one_or_none()
        threshold = job.match_threshold if job else 65.0

        if (final_score * 100.0) >= threshold:
            model.status = CandidateStatus.COMPLETED
        else:
            model.status = CandidateStatus.REJECTED

        await self._session.flush()
        return final_score

    async def save_feedback(
        self, candidate_id: UUID, rating: int, comment: str | None = None
    ) -> dict:
        cand_result = await self._session.execute(
            select(CandidateModel).where(CandidateModel.id == candidate_id)
        )
        cand = cand_result.scalar_one_or_none()
        if cand is None:
            raise ValueError("Candidate session not found.")

        # Ensure candidate status is marked as completed if still pending or passed
        if cand.status in (CandidateStatus.PENDING, CandidateStatus.PASSED):
            cand.status = CandidateStatus.COMPLETED

        if not (1 <= rating <= 5):
            raise ValueError("Rating must be between 1 and 5 stars.")

        # Check for duplicate submission
        existing_res = await self._session.execute(
            select(FeedbackModel).where(FeedbackModel.candidate_id == candidate_id)
        )
        if existing_res.scalar_one_or_none() is not None:
            raise ValueError("Feedback has already been submitted.")

        sanitized_comment = comment.strip() if comment and comment.strip() else None
        if sanitized_comment and len(sanitized_comment) > 1000:
            sanitized_comment = sanitized_comment[:1000]

        feedback_model = FeedbackModel(
            candidate_id=candidate_id,
            rating=rating,
            comment=sanitized_comment,
        )
        self._session.add(feedback_model)
        await self._session.flush()
        await self._session.refresh(feedback_model)

        return {
            "id": str(feedback_model.id),
            "candidate_id": str(feedback_model.candidate_id),
            "rating": feedback_model.rating,
            "comment": feedback_model.comment,
            "created_at": str(feedback_model.created_at),
        }

    async def get_feedback(self, candidate_id: UUID) -> dict | None:
        result = await self._session.execute(
            select(FeedbackModel).where(FeedbackModel.candidate_id == candidate_id)
        )
        feedback_model = result.scalar_one_or_none()
        if feedback_model is None:
            return None
        return {
            "id": str(feedback_model.id),
            "candidate_id": str(feedback_model.candidate_id),
            "rating": feedback_model.rating,
            "comment": feedback_model.comment,
            "created_at": str(feedback_model.created_at),
        }




