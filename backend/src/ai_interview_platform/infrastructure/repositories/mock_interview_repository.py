from datetime import datetime
from typing import Any
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ai_interview_platform.domain.enums import CandidateStatus
from ai_interview_platform.domain.interfaces.mock_interview_repository import (
    MockInterviewRepository,
)
from ai_interview_platform.infrastructure.database.models import (
    MockFeedbackModel,
    MockInterviewModel,
    MockQuestionModel,
)


class SqlAlchemyMockInterviewRepository(MockInterviewRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_mock_interview(
        self, candidate_id: UUID, job_role: str, question_count: int, resume_url: str | None = None
    ) -> MockInterviewModel:
        mock = MockInterviewModel(
            candidate_id=candidate_id,
            job_role=job_role,
            question_count=question_count,
            resume_url=resume_url,
            status=CandidateStatus.PENDING,
        )
        self._session.add(mock)
        await self._session.flush()
        return mock

    async def get_candidate_mock_interviews(
        self, candidate_id: UUID
    ) -> list[MockInterviewModel]:
        stmt = (
            select(MockInterviewModel)
            .where(MockInterviewModel.candidate_id == candidate_id)
            .order_by(MockInterviewModel.created_at.desc())
        )
        res = await self._session.execute(stmt)
        return list(res.scalars().all())

    async def get_mock_interview(
        self, mock_id: UUID, candidate_id: UUID
    ) -> MockInterviewModel | None:
        stmt = (
            select(MockInterviewModel)
            .options(
                selectinload(MockInterviewModel.questions),
                selectinload(MockInterviewModel.feedback),
            )
            .where(
                MockInterviewModel.id == mock_id,
                MockInterviewModel.candidate_id == candidate_id,
            )
        )
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def save_mock_questions(
        self, mock_id: UUID, question_texts: list[str]
    ) -> list[MockQuestionModel]:
        saved_questions: list[MockQuestionModel] = []
        for idx, q_text in enumerate(question_texts, start=1):
            q = MockQuestionModel(
                mock_interview_id=mock_id,
                question_number=idx,
                question_text=q_text,
            )
            self._session.add(q)
            saved_questions.append(q)
        await self._session.flush()
        return saved_questions

    async def save_mock_answer_and_evaluate(
        self,
        mock_id: UUID,
        question_id: UUID,
        candidate_answer: str,
        expected_answer: str,
        score: float,
        feedback: str,
    ) -> MockQuestionModel:
        stmt = select(MockQuestionModel).where(
            MockQuestionModel.id == question_id,
            MockQuestionModel.mock_interview_id == mock_id,
        )
        res = await self._session.execute(stmt)
        q = res.scalar_one_or_none()
        if q is None:
            raise ValueError("Mock question not found.")

        q.candidate_answer = candidate_answer
        q.expected_answer = expected_answer
        q.ai_score = round(max(0.0, min(10.0, float(score))), 1)
        q.ai_feedback = feedback
        await self._session.flush()
        return q

    async def finalize_mock_interview(
        self, mock_id: UUID, overall_analysis: dict[str, Any]
    ) -> MockInterviewModel:
        stmt = (
            select(MockInterviewModel)
            .options(selectinload(MockInterviewModel.questions))
            .where(MockInterviewModel.id == mock_id)
        )
        res = await self._session.execute(stmt)
        mock = res.scalar_one_or_none()
        if mock is None:
            raise ValueError("Mock interview session not found.")

        # Calculate backend average final score out of 10
        scores = [q.ai_score for q in mock.questions if q.ai_score is not None]
        if scores:
            final_score = round(sum(scores) / len(scores), 1)
        else:
            final_score = 0.0

        mock.final_score = final_score
        mock.strengths = overall_analysis.get("strengths")
        mock.areas_to_improve = overall_analysis.get("areas_to_improve")
        mock.recommended_prep = overall_analysis.get("recommended_prep")
        mock.overall_performance = overall_analysis.get("overall_performance", "Completed")
        mock.status = CandidateStatus.COMPLETED
        mock.completed_at = datetime.utcnow()

        await self._session.flush()
        return mock

    async def save_mock_feedback(
        self, mock_id: UUID, candidate_id: UUID, rating: int, comment: str | None = None
    ) -> MockFeedbackModel:
        if not (1 <= rating <= 5):
            raise ValueError("Rating must be between 1 and 5 stars.")

        # Check existing
        existing_res = await self._session.execute(
            select(MockFeedbackModel).where(MockFeedbackModel.mock_interview_id == mock_id)
        )
        if existing_res.scalar_one_or_none() is not None:
            raise ValueError("Feedback has already been submitted for this mock interview.")

        sanitized_comment = comment.strip() if comment and comment.strip() else None
        if sanitized_comment and len(sanitized_comment) > 1000:
            sanitized_comment = sanitized_comment[:1000]

        feedback = MockFeedbackModel(
            mock_interview_id=mock_id,
            candidate_id=candidate_id,
            rating=rating,
            comment=sanitized_comment,
        )
        self._session.add(feedback)
        await self._session.flush()
        return feedback
