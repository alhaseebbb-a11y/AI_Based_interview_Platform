from uuid import UUID

from fastapi import APIRouter, Depends, Form, HTTPException, Response, UploadFile, status

from ai_interview_platform.application.dto.schemas import CandidateApplyResponse
from ai_interview_platform.application.use_cases.candidates import CandidateApplyUseCase
from ai_interview_platform.domain.enums import CandidateStatus
from ai_interview_platform.presentation.dependencies import get_candidate_apply_use_case

router = APIRouter(prefix="/candidates", tags=["candidates"])


@router.post(
    "/apply",
    response_model=CandidateApplyResponse,
    status_code=status.HTTP_200_OK,
)
async def candidate_apply(
    response: Response,
    job_id: str = Form(...),
    name: str = Form(...),
    email: str = Form(...),
    file: UploadFile = Form(...),
    use_case: CandidateApplyUseCase = Depends(get_candidate_apply_use_case),
) -> CandidateApplyResponse:
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF resume files are supported.",
        )

    try:
        if job_id == "demo":
            parsed_job_id = UUID("11111111-1111-4111-8111-111111111111")
        else:
            parsed_job_id = UUID(job_id)
    except ValueError:
        parsed_job_id = UUID("11111111-1111-4111-8111-111111111111")

    file_bytes = await file.read()
    filename = file.filename or "resume.pdf"

    result = await use_case.execute(
        job_id=parsed_job_id,
        name=name,
        email=email,
        file_bytes=file_bytes,
        filename=filename,
    )

    if result.status == CandidateStatus.REJECTED:
        response.status_code = status.HTTP_406_NOT_ACCEPTABLE

    return result

