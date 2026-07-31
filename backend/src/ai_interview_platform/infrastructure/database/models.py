import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.types import TypeDecorator, CHAR
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.schema import FetchedValue


from ai_interview_platform.domain.enums import CandidateStatus, ProctorEventType, UserRole
from ai_interview_platform.infrastructure.database.session import Base


# ---------------------------------------------------------------------------
# Cross-database UUID type: uses PostgreSQL's native UUID column when running
# on Postgres, and stores as a CHAR(36) string on SQLite for compatibility.
# ---------------------------------------------------------------------------
class UUIDType(TypeDecorator):
    """Platform-independent UUID type.

    Uses PostgreSQL's native UUID when available; falls back to CHAR(36) for
    SQLite and other databases that lack a native UUID column.
    """

    impl = CHAR(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
        return str(value) if isinstance(value, uuid.UUID) else str(uuid.UUID(str(value)))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(str(value))


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------

class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role"),
        default=UserRole.CANDIDATE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )


class JobModel(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    match_threshold: Mapped[int] = mapped_column(Integer, default=65, nullable=False)
    num_questions: Mapped[int] = mapped_column(
        Integer,
        default=10,
        server_default="10",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    candidates: Mapped[list["CandidateModel"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )
    questions: Mapped[list["QuestionModel"]] = relationship(
        back_populates="job",
        cascade="all, delete-orphan",
    )


class CandidateModel(Base):
    __tablename__ = "candidates"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("jobs.id"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    resume_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    status: Mapped[CandidateStatus] = mapped_column(
        Enum(CandidateStatus, name="candidate_status"),
        default=CandidateStatus.PENDING,
        nullable=False,
    )
    final_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    media_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    job: Mapped[JobModel] = relationship(back_populates="candidates")
    questions: Mapped[list["QuestionModel"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    responses: Mapped[list["ResponseModel"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    events: Mapped[list["ProctoringEventModel"]] = relationship(
        back_populates="candidate",
        cascade="all, delete-orphan",
    )
    feedback: Mapped["FeedbackModel | None"] = relationship(
        back_populates="candidate",
        uselist=False,
        cascade="all, delete-orphan",
    )


class QuestionModel(Base):
    __tablename__ = "questions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("jobs.id"),
        nullable=False,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("candidates.id"),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)

    candidate: Mapped[CandidateModel] = relationship(back_populates="questions")
    job: Mapped[JobModel] = relationship(back_populates="questions")
    response: Mapped["ResponseModel | None"] = relationship(
        back_populates="question",
        uselist=False,
        cascade="all, delete-orphan",
    )


class ResponseModel(Base):
    __tablename__ = "responses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("questions.id"),
        nullable=False,
        unique=True,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("candidates.id"),
        nullable=False,
    )
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    ai_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    question: Mapped[QuestionModel] = relationship(back_populates="response")
    candidate: Mapped[CandidateModel] = relationship(back_populates="responses")


class ProctoringEventModel(Base):
    __tablename__ = "proctoring_events"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("candidates.id"),
        nullable=False,
    )
    event_type: Mapped[ProctorEventType] = mapped_column(
        Enum(ProctorEventType, name="proctor_event_type"),
        nullable=False,
    )
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    candidate: Mapped[CandidateModel] = relationship(back_populates="events")


class FeedbackModel(Base):
    __tablename__ = "feedbacks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("candidates.id"),
        nullable=False,
        unique=True,
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    candidate: Mapped[CandidateModel] = relationship(back_populates="feedback")


class MockInterviewModel(Base):
    __tablename__ = "mock_interviews"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("users.id"),
        nullable=False,
    )
    resume_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    job_role: Mapped[str] = mapped_column(String(200), nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    status: Mapped[CandidateStatus] = mapped_column(
        Enum(CandidateStatus),
        default=CandidateStatus.PENDING,
        nullable=False,
    )
    final_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    strengths: Mapped[str | None] = mapped_column(Text, nullable=True)
    areas_to_improve: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_prep: Mapped[str | None] = mapped_column(Text, nullable=True)
    overall_performance: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=False),
        nullable=True,
    )

    questions: Mapped[list["MockQuestionModel"]] = relationship(
        back_populates="mock_interview", cascade="all, delete-orphan", order_by="MockQuestionModel.question_number"
    )
    feedback: Mapped["MockFeedbackModel | None"] = relationship(
        back_populates="mock_interview", uselist=False, cascade="all, delete-orphan"
    )


class MockQuestionModel(Base):
    __tablename__ = "mock_questions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    mock_interview_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("mock_interviews.id"),
        nullable=False,
    )
    question_number: Mapped[int] = mapped_column(Integer, nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    candidate_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    ai_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    mock_interview: Mapped[MockInterviewModel] = relationship(back_populates="questions")


class MockFeedbackModel(Base):
    __tablename__ = "mock_feedbacks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        primary_key=True,
        default=uuid.uuid4,
    )
    mock_interview_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("mock_interviews.id"),
        nullable=False,
        unique=True,
    )
    candidate_id: Mapped[uuid.UUID] = mapped_column(
        UUIDType,
        ForeignKey("users.id"),
        nullable=False,
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        default=datetime.utcnow,
        nullable=False,
    )

    mock_interview: Mapped[MockInterviewModel] = relationship(back_populates="feedback")


