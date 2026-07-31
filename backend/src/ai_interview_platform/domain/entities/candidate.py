from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from ai_interview_platform.domain.enums import CandidateStatus


@dataclass(frozen=True, slots=True)
class Candidate:
    id: UUID
    job_id: UUID
    name: str
    email: str
    resume_url: str | None
    status: CandidateStatus
    final_score: float | None
    media_url: str | None
    created_at: datetime
