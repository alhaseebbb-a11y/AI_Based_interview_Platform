from uuid import UUID

from fastapi import HTTPException

from ai_interview_platform.application.dto.schemas import (
    CandidateResponse,
    JobCreate,
    JobResponse,
)
from ai_interview_platform.domain.entities.job import Job
from ai_interview_platform.domain.interfaces.job_repository import JobRepository


class CreateJobUseCase:
    def __init__(self, repository: JobRepository, frontend_base_url: str) -> None:
        self._repository = repository
        self._frontend_base_url = frontend_base_url.rstrip("/")

    async def execute(self, payload: JobCreate) -> JobResponse:
        job = await self._repository.create(
            title=payload.title,
            description=payload.description,
            match_threshold=payload.match_threshold,
            num_questions=payload.num_questions,
        )
        return self._to_response(job)

    def _to_response(self, job: Job) -> JobResponse:
        return JobResponse(
            id=job.id,
            title=job.title,
            description=job.description,
            match_threshold=job.match_threshold,
            num_questions=job.num_questions,
            created_at=job.created_at,
            interview_url=f"{self._frontend_base_url}/interview/{job.id}",
        )


class ListJobsUseCase:
    def __init__(self, repository: JobRepository, frontend_base_url: str) -> None:
        self._repository = repository
        self._frontend_base_url = frontend_base_url.rstrip("/")

    async def execute(self) -> list[JobResponse]:
        jobs = await self._repository.list_all()
        return [self._to_response(job) for job in jobs]

    def _to_response(self, job: Job) -> JobResponse:
        return JobResponse(
            id=job.id,
            title=job.title,
            description=job.description,
            match_threshold=job.match_threshold,
            num_questions=job.num_questions,
            created_at=job.created_at,
            interview_url=f"{self._frontend_base_url}/interview/{job.id}",
        )


class GetJobByIdUseCase:
    def __init__(self, repository: JobRepository, frontend_base_url: str) -> None:
        self._repository = repository
        self._frontend_base_url = frontend_base_url.rstrip("/")

    async def execute(self, job_id: UUID) -> JobResponse:
        job = await self._repository.get_by_id(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return JobResponse(
            id=job.id,
            title=job.title,
            description=job.description,
            match_threshold=job.match_threshold,
            num_questions=job.num_questions,
            created_at=job.created_at,
            interview_url=f"{self._frontend_base_url}/interview/{job.id}",
        )


class ListJobCandidatesUseCase:
    def __init__(self, repository: JobRepository) -> None:
        self._repository = repository

    async def execute(self, job_id: UUID) -> list[CandidateResponse]:
        job = await self._repository.get_by_id(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        candidates = await self._repository.get_candidates_for_job(job_id)
        return [
            CandidateResponse(
                id=c.id,
                job_id=c.job_id,
                name=c.name,
                email=c.email,
                resume_url=c.resume_url,
                status=c.status,
                final_score=c.final_score,
                media_url=c.media_url,
                created_at=c.created_at,
            )
            for c in candidates
        ]
