import logging
from uuid import UUID, uuid4

from fastapi import HTTPException, status

from ai_interview_platform.application.dto.schemas import CandidateApplyResponse
from ai_interview_platform.domain.enums import CandidateStatus
from ai_interview_platform.domain.interfaces.candidate_repository import (
    CandidateRepository,
)
from ai_interview_platform.domain.interfaces.job_repository import JobRepository
from ai_interview_platform.domain.interfaces.llm_service import LLMService
from ai_interview_platform.domain.interfaces.storage import ObjectStorage
from ai_interview_platform.infrastructure.parsers.resume_parser import (
    PyMuPDFResumeParser,
)

logger = logging.getLogger(__name__)


class CandidateApplyUseCase:
    def __init__(
        self,
        job_repository: JobRepository,
        candidate_repository: CandidateRepository,
        storage: ObjectStorage,
        llm_service: LLMService,
        resume_parser: PyMuPDFResumeParser | None = None,
    ) -> None:
        self._job_repository = job_repository
        self._candidate_repository = candidate_repository
        self._storage = storage
        self._llm_service = llm_service
        self._resume_parser = resume_parser or PyMuPDFResumeParser()

    async def execute(
        self,
        job_id: UUID,
        name: str,
        email: str,
        file_bytes: bytes,
        filename: str,
    ) -> CandidateApplyResponse:
        logger.info("Processing application for candidate '%s' (%s) for job_id=%s", name, email, job_id)
        job = await self._job_repository.get_by_id(job_id)
        if job is None:
            logger.warning("Job posting %s not found.", job_id)
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job posting not found.")

        # 1. Extract text from PDF bytes
        try:
            raw_text = self._resume_parser.parse_pdf(file_bytes)
            if hasattr(raw_text, "__await__"):
                resume_text = await raw_text
            else:
                resume_text = str(raw_text)
            logger.info("Extracted %d characters from PDF resume '%s'", len(resume_text), filename)
        except ValueError as err:
            logger.error("PDF resume parsing failed for candidate '%s': %s", name, err)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err)) from err

        # 2. Upload resume to Cloud/Local Blob Storage
        file_key = f"resumes/{uuid4()}_{filename}"
        content_type = "application/pdf"
        resume_url = await self._storage.upload(file_key, file_bytes, content_type)

        # 3. Create initial candidate record
        candidate = await self._candidate_repository.create(
            job_id=job_id,
            name=name,
            email=email,
            resume_url=resume_url,
            status=CandidateStatus.PENDING,
        )

        # 4. LLM Resume Screening
        logger.info("Requesting LLM resume screening for candidate %s...", candidate.id)
        try:
            screening = await self._llm_service.screen_resume(
                job_description=job.description,
                resume_text=resume_text,
            )
        except Exception as err:
            logger.error("LLM resume screening failed for candidate %s: %s", candidate.id, err)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"The AI Evaluator is currently unavailable to screen your resume: {err}",
            ) from err

        logger.info(
            "Screening complete for candidate %s. Score: %d / Threshold: %d",
            candidate.id,
            screening.match_score,
            job.match_threshold,
        )

        # 5. Branching logic based on threshold
        if screening.match_score < job.match_threshold:
            updated_candidate = await self._candidate_repository.update_status(
                candidate_id=candidate.id,
                status=CandidateStatus.REJECTED,
            )
            return CandidateApplyResponse(
                candidate_id=updated_candidate.id,
                status=CandidateStatus.REJECTED,
                match_score=screening.match_score,
                reason=screening.reason,
                questions=[],
            )

        # 6. Candidate passed screening -> Generate technical interview questions
        logger.info(
            "Candidate %s passed screening. Generating %d technical questions via LLM...",
            candidate.id,
            job.num_questions,
        )
        try:
            raw_questions = await self._llm_service.generate_questions(
                job_description=job.description,
                resume_text=resume_text,
                num_questions=job.num_questions,
            )
            if hasattr(raw_questions, "questions"):
                questions = getattr(raw_questions, "questions")
            else:
                questions = raw_questions

            if not questions or len(questions) == 0:
                raise ValueError("LLM returned 0 questions.")
        except Exception as err:
            logger.error("LLM question generation failed for candidate %s: %s", candidate.id, err)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Unable to generate technical interview questions from AI Evaluator: {err}",
            ) from err

        updated_candidate = await self._candidate_repository.update_status(
            candidate_id=candidate.id,
            status=CandidateStatus.PASSED,
        )

        await self._candidate_repository.save_questions(
            job_id=job.id,
            candidate_id=candidate.id,
            questions=questions,
        )

        logger.info(
            "Successfully saved %d questions for candidate %s. Ready for interview.",
            len(questions),
            candidate.id,
        )

        return CandidateApplyResponse(
            candidate_id=updated_candidate.id,
            status=CandidateStatus.PASSED,
            match_score=screening.match_score,
            reason=screening.reason,
            questions=questions,
        )
