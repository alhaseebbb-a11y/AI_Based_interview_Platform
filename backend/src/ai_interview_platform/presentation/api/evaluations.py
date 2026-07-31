from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from ai_interview_platform.application.use_cases.evaluation import (
    FinalizeCandidateScoreUseCase,
)
from ai_interview_platform.domain.interfaces.candidate_repository import (
    CandidateRepository,
)
from ai_interview_platform.presentation.dependencies import (
    get_candidate_repository,
    get_finalize_candidate_score_use_case,
)

router = APIRouter(prefix="", tags=["evaluations"])


@router.post(
    "/sessions/{candidate_id}/evaluate-final", status_code=status.HTTP_200_OK
)
async def finalize_candidate_score(
    candidate_id: UUID,
    use_case: FinalizeCandidateScoreUseCase = Depends(
        get_finalize_candidate_score_use_case
    ),
) -> dict[str, str | float]:
    return await use_case.execute(candidate_id)


@router.get("/candidates/{candidate_id}/details", status_code=status.HTTP_200_OK)
async def get_candidate_details(
    candidate_id: UUID,
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
) -> dict:
    candidate = await candidate_repository.get_by_id(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidate not found.")

    responses = await candidate_repository.get_candidate_responses(candidate_id)
    feedback = await candidate_repository.get_feedback(candidate_id)

    return {
        "id": candidate.id,
        "job_id": candidate.job_id,
        "name": candidate.name,
        "email": candidate.email,
        "resume_url": candidate.resume_url,
        "status": candidate.status,
        "final_score": candidate.final_score,
        "media_url": candidate.media_url,
        "created_at": candidate.created_at,
        "responses": responses,
        "feedback": feedback,
    }
