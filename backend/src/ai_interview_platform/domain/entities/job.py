from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Job:
    id: UUID
    title: str
    description: str
    match_threshold: int
    created_at: datetime
    num_questions: int = 10

