from ai_interview_platform.domain.entities.candidate import Candidate
from ai_interview_platform.domain.entities.job import Job
from ai_interview_platform.infrastructure.database.models import CandidateModel, JobModel


def job_model_to_entity(model: JobModel) -> Job:
    return Job(
        id=model.id,
        title=model.title,
        description=model.description,
        match_threshold=model.match_threshold,
        num_questions=model.num_questions,
        created_at=model.created_at,
    )


def candidate_model_to_entity(model: CandidateModel) -> Candidate:
    return Candidate(
        id=model.id,
        job_id=model.job_id,
        name=model.name,
        email=model.email,
        resume_url=model.resume_url,
        status=model.status,
        final_score=model.final_score,
        media_url=model.media_url,
        created_at=model.created_at,
    )

