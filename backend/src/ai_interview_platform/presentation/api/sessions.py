from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from ai_interview_platform.application.dto.schemas import (
    AnswerSubmit,
    FeedbackCreate,
    ProctorEventCreate,
)
from ai_interview_platform.application.use_cases.proctoring import (
    LogProctoringEventUseCase,
    SubmitAnswerUseCase,
    UploadMediaChunkUseCase,
)
from ai_interview_platform.domain.interfaces.candidate_repository import (
    CandidateRepository,
)
from ai_interview_platform.presentation.dependencies import (
    get_candidate_repository,
    get_log_proctoring_event_use_case,
    get_submit_answer_use_case,
    get_upload_media_chunk_use_case,
)

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("/{candidate_id}/events", status_code=status.HTTP_200_OK)
async def log_proctoring_event(
    candidate_id: UUID,
    payload: ProctorEventCreate,
    use_case: LogProctoringEventUseCase = Depends(get_log_proctoring_event_use_case),
) -> dict[str, str | bool | int]:
    return await use_case.execute(
        candidate_id=candidate_id,
        event_type=payload.event_type,
    )


@router.post("/{candidate_id}/answers", status_code=status.HTTP_200_OK)
async def submit_answer(
    candidate_id: UUID,
    payload: AnswerSubmit,
    use_case: SubmitAnswerUseCase = Depends(get_submit_answer_use_case),
) -> dict[str, str | float]:
    return await use_case.execute(
        candidate_id=candidate_id,
        question_id=payload.question_id,
        answer_text=payload.answer_text,
    )


@router.get("/{candidate_id}/questions", status_code=status.HTTP_200_OK)
async def get_candidate_questions(
    candidate_id: UUID,
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
) -> list[dict]:
    return await candidate_repository.get_questions_with_ids(candidate_id)


@router.post("/{candidate_id}/media-chunk", status_code=status.HTTP_200_OK)
async def upload_media_chunk(
    candidate_id: UUID,
    file: UploadFile,
    use_case: UploadMediaChunkUseCase = Depends(get_upload_media_chunk_use_case),
) -> dict[str, str]:
    chunk_bytes = await file.read()
    return await use_case.execute(
        candidate_id=candidate_id,
        chunk_bytes=chunk_bytes,
    )


@router.post("/{candidate_id}/feedback", status_code=status.HTTP_201_CREATED)
async def submit_candidate_feedback(
    candidate_id: UUID,
    payload: FeedbackCreate,
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
) -> dict:
    try:
        return await candidate_repository.save_feedback(
            candidate_id=candidate_id,
            rating=payload.rating,
            comment=payload.comment,
        )
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(err),
        )


@router.get("/{candidate_id}/feedback", status_code=status.HTTP_200_OK)
async def get_candidate_feedback(
    candidate_id: UUID,
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
) -> dict | None:
    feedback = await candidate_repository.get_feedback(candidate_id)
    if feedback is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No feedback submitted for this candidate session.",
        )
    return feedback

