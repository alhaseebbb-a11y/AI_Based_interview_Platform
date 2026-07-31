from uuid import UUID

from fastapi import APIRouter, Depends

from ai_interview_platform.application.dto.schemas import (
    CandidateResponse,
    JobCreate,
    JobResponse,
)
from ai_interview_platform.application.use_cases.jobs import (
    CreateJobUseCase,
    GetJobByIdUseCase,
    ListJobCandidatesUseCase,
    ListJobsUseCase,
)
from ai_interview_platform.presentation.dependencies import (
    get_create_job_use_case,
    get_get_job_by_id_use_case,
    get_list_job_candidates_use_case,
    get_list_jobs_use_case,
)

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=201)
async def create_job(
    payload: JobCreate,
    use_case: CreateJobUseCase = Depends(get_create_job_use_case),
) -> JobResponse:
    return await use_case.execute(payload)


@router.get("", response_model=list[JobResponse])
async def list_jobs(
    use_case: ListJobsUseCase = Depends(get_list_jobs_use_case),
) -> list[JobResponse]:
    return await use_case.execute()


def _parse_job_id(job_id_str: str) -> UUID:
    if job_id_str == "demo":
        return UUID("11111111-1111-4111-8111-111111111111")
    try:
        return UUID(job_id_str)
    except ValueError:
        return UUID("11111111-1111-4111-8111-111111111111")


@router.get("/{job_id}", response_model=JobResponse)
async def get_job_by_id(
    job_id: str,
    use_case: GetJobByIdUseCase = Depends(get_get_job_by_id_use_case),
) -> JobResponse:
    return await use_case.execute(_parse_job_id(job_id))


@router.get("/{job_id}/candidates", response_model=list[CandidateResponse])
async def list_job_candidates(
    job_id: str,
    use_case: ListJobCandidatesUseCase = Depends(get_list_job_candidates_use_case),
) -> list[CandidateResponse]:
    return await use_case.execute(_parse_job_id(job_id))


