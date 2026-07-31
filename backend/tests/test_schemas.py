import pytest
from pydantic import ValidationError

from ai_interview_platform.application.dto.schemas import (
    AnswerSubmit,
    JobCreate,
    LLMAnswerEvaluation,
    LLMQuestionGeneration,
    LLMResumeScreening,
    ProctorEventCreate,
)
from ai_interview_platform.domain.enums import ProctorEventType


def test_job_create_sanitizes_title() -> None:
    payload = JobCreate(
        title="  Senior <script>Engineer  ",
        description="Build scalable backend systems for interviews.",
        match_threshold=70,
    )
    assert payload.title == "Senior &lt;script&gt;Engineer"
    assert "<script>" not in payload.title


def test_job_create_rejects_short_description() -> None:
    with pytest.raises(ValidationError):
        JobCreate(title="Engineer", description="Too short", match_threshold=65)


def test_job_create_num_questions_validation() -> None:
    # Valid range: 1 to 50
    valid_job = JobCreate(
        title="Valid Job",
        description="Detailed description for the job position.",
        match_threshold=70,
        num_questions=15,
    )
    assert valid_job.num_questions == 15

    # Rejects 0 or negative
    with pytest.raises(ValidationError):
        JobCreate(title="Job", description="Valid description here", num_questions=0)

    # Rejects > 50
    with pytest.raises(ValidationError):
        JobCreate(title="Job", description="Valid description here", num_questions=51)



def test_answer_submit_requires_minimum_length() -> None:
    with pytest.raises(ValidationError):
        AnswerSubmit(question_id="550e8400-e29b-41d4-a716-446655440000", answer_text="abc")


def test_llm_schemas_define_expected_fields() -> None:
    screening = LLMResumeScreening(match_score=82, reason="Strong Python experience.")
    questions = LLMQuestionGeneration(questions=["Q1", "Q2", "Q3"])
    evaluation = LLMAnswerEvaluation(score=0.85, feedback="Solid explanation.")

    assert screening.match_score == 82
    assert len(questions.questions) == 3
    assert evaluation.score == 0.85


def test_proctor_event_create_accepts_enum() -> None:
    payload = ProctorEventCreate(event_type=ProctorEventType.TAB_SWITCH)
    assert payload.event_type == ProctorEventType.TAB_SWITCH
