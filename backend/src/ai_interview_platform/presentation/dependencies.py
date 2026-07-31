"""FastAPI dependency injection providers for all use cases and repositories."""

from collections.abc import AsyncGenerator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

# ── Domain interfaces ────────────────────────────────────────────────────────
from ai_interview_platform.domain.interfaces.candidate_repository import CandidateRepository
from ai_interview_platform.domain.interfaces.job_repository import JobRepository
from ai_interview_platform.domain.interfaces.llm_service import LLMService
from ai_interview_platform.domain.interfaces.storage import ObjectStorage

# ── Application use cases ────────────────────────────────────────────────────
from ai_interview_platform.application.use_cases.candidates import CandidateApplyUseCase
from ai_interview_platform.application.use_cases.evaluation import (
    EvaluateAnswerUseCase,
    FinalizeCandidateScoreUseCase,
)
from ai_interview_platform.application.use_cases.jobs import (
    CreateJobUseCase,
    GetJobByIdUseCase,
    ListJobCandidatesUseCase,
    ListJobsUseCase,
)
from ai_interview_platform.application.use_cases.proctoring import (
    LogProctoringEventUseCase,
    SubmitAnswerUseCase,
    UploadMediaChunkUseCase,
)

# ── Infrastructure ───────────────────────────────────────────────────────────
from ai_interview_platform.infrastructure.config.settings import Settings
from ai_interview_platform.infrastructure.database.session import get_db_session as _get_db_session
from ai_interview_platform.infrastructure.llm.factory import get_llm_service
from ai_interview_platform.infrastructure.repositories.candidate_repository import (
    SqlAlchemyCandidateRepository,
)
from ai_interview_platform.infrastructure.repositories.job_repository import SqlAlchemyJobRepository


# ---------------------------------------------------------------------------
# Core primitives
# ---------------------------------------------------------------------------

async def get_db_session(request: Request) -> AsyncGenerator[AsyncSession, None]:
    session_factory = request.app.state.session_factory
    async for session in _get_db_session(session_factory):
        yield session


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_storage_provider(request: Request) -> ObjectStorage:
    """Return the pre-initialised storage provider from app state (not recreated per request)."""
    return request.app.state.object_storage


def get_llm_provider_service(
    settings: Settings = Depends(get_settings),
) -> LLMService:
    return get_llm_service(settings)


# ---------------------------------------------------------------------------
# Repository providers
# ---------------------------------------------------------------------------

async def get_job_repository(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[JobRepository, None]:
    yield SqlAlchemyJobRepository(session)


async def get_candidate_repository(
    session: AsyncSession = Depends(get_db_session),
) -> AsyncGenerator[CandidateRepository, None]:
    yield SqlAlchemyCandidateRepository(session)


# ---------------------------------------------------------------------------
# Job use case providers
# ---------------------------------------------------------------------------

async def get_create_job_use_case(
    repository: JobRepository = Depends(get_job_repository),
    settings: Settings = Depends(get_settings),
) -> CreateJobUseCase:
    return CreateJobUseCase(repository, settings.frontend_base_url)


async def get_list_jobs_use_case(
    repository: JobRepository = Depends(get_job_repository),
    settings: Settings = Depends(get_settings),
) -> ListJobsUseCase:
    return ListJobsUseCase(repository, settings.frontend_base_url)


async def get_get_job_by_id_use_case(
    repository: JobRepository = Depends(get_job_repository),
    settings: Settings = Depends(get_settings),
) -> GetJobByIdUseCase:
    return GetJobByIdUseCase(repository, settings.frontend_base_url)


async def get_list_job_candidates_use_case(
    repository: JobRepository = Depends(get_job_repository),
) -> ListJobCandidatesUseCase:
    return ListJobCandidatesUseCase(repository)


# ---------------------------------------------------------------------------
# Candidate use case providers
# ---------------------------------------------------------------------------

async def get_candidate_apply_use_case(
    job_repository: JobRepository = Depends(get_job_repository),
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
    storage: ObjectStorage = Depends(get_storage_provider),
    llm_service: LLMService = Depends(get_llm_provider_service),
) -> CandidateApplyUseCase:
    return CandidateApplyUseCase(
        job_repository=job_repository,
        candidate_repository=candidate_repository,
        storage=storage,
        llm_service=llm_service,
    )


# ---------------------------------------------------------------------------
# Session / proctoring use case providers
# ---------------------------------------------------------------------------

async def get_log_proctoring_event_use_case(
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
) -> LogProctoringEventUseCase:
    return LogProctoringEventUseCase(candidate_repository)


async def get_submit_answer_use_case(
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
    job_repository: JobRepository = Depends(get_job_repository),
    llm_service: LLMService = Depends(get_llm_provider_service),
) -> SubmitAnswerUseCase:
    return SubmitAnswerUseCase(
        candidate_repository=candidate_repository,
        job_repository=job_repository,
        llm_service=llm_service,
    )


async def get_upload_media_chunk_use_case(
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
    storage: ObjectStorage = Depends(get_storage_provider),
) -> UploadMediaChunkUseCase:
    return UploadMediaChunkUseCase(
        candidate_repository=candidate_repository,
        storage=storage,
    )


# ---------------------------------------------------------------------------
# Evaluation use case providers
# ---------------------------------------------------------------------------

async def get_evaluate_answer_use_case(
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
    job_repository: JobRepository = Depends(get_job_repository),
    llm_service: LLMService = Depends(get_llm_provider_service),
) -> EvaluateAnswerUseCase:
    return EvaluateAnswerUseCase(
        candidate_repository=candidate_repository,
        job_repository=job_repository,
        llm_service=llm_service,
    )


async def get_finalize_candidate_score_use_case(
    candidate_repository: CandidateRepository = Depends(get_candidate_repository),
) -> FinalizeCandidateScoreUseCase:
    return FinalizeCandidateScoreUseCase(candidate_repository)
