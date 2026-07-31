import os
from typing import Annotated
from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from ai_interview_platform.application.dto.mock_schemas import (
    MockAnswerSubmit,
    MockFeedbackCreate,
    MockFeedbackResponse,
    MockInterviewDetailResponse,
    MockInterviewResponse,
    MockQuestionResponse,
)
from ai_interview_platform.infrastructure.config.settings import get_settings
from ai_interview_platform.infrastructure.database.models import CandidateStatus
from ai_interview_platform.infrastructure.llm.factory import get_llm_service
from ai_interview_platform.infrastructure.parsers.resume_parser import PyMuPDFResumeParser
from ai_interview_platform.infrastructure.repositories.mock_interview_repository import (
    SqlAlchemyMockInterviewRepository,
)
from ai_interview_platform.infrastructure.security.auth import AuthenticatedUser as User, get_current_user
from ai_interview_platform.infrastructure.storage.local_storage import LocalStorage
from ai_interview_platform.presentation.dependencies import get_db_session

router = APIRouter(prefix="/candidate/mock-interviews", tags=["Candidate Mock Interviews"])


@router.post("", response_model=MockInterviewResponse, status_code=status.HTTP_201_CREATED)
async def create_mock_interview(
    job_role: Annotated[str, Form(...)],
    question_count: Annotated[int, Form(...)] = 5,
    file: UploadFile = File(None),
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    if current_user.role.upper() not in ("CANDIDATE", "RECRUITER"):
        raise HTTPException(status_code=403, detail="Unauthorized access.")

    if question_count not in (5, 10, 15, 20):
        question_count = 5

    resume_url = None
    if file:
        file_ext = os.path.splitext(file.filename or "")[1].lower()
        if file_ext not in (".pdf", ".docx", ".doc", ".txt"):
            raise HTTPException(status_code=400, detail="Unsupported resume format. Please upload PDF or DOCX.")
        content = await file.read()
        storage = LocalStorage()
        resume_url = await storage.save_file(content, file.filename or "resume.pdf", "resumes")

    repo = SqlAlchemyMockInterviewRepository(session)
    mock = await repo.create_mock_interview(
        candidate_id=current_user.id,
        job_role=job_role.strip(),
        question_count=question_count,
        resume_url=resume_url,
    )
    await session.commit()
    await session.refresh(mock)
    return mock


@router.post("/{mock_id}/generate", response_model=list[MockQuestionResponse])
async def generate_mock_questions_endpoint(
    mock_id: UUID,
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    repo = SqlAlchemyMockInterviewRepository(session)
    mock = await repo.get_mock_interview(mock_id, current_user.id)
    if not mock:
        raise HTTPException(status_code=404, detail="Mock interview session not found.")

    if mock.questions:
        return mock.questions

    # Extract resume text if available
    resume_text = ""
    if mock.resume_url:
        local_path = mock.resume_url
        if "storage/" in local_path:
            local_path = os.path.join("storage", local_path.split("storage/")[-1])
        if os.path.exists(local_path):
            try:
                with open(local_path, "rb") as f:
                    resume_text = PyMuPDFResumeParser().parse_pdf(f.read())
            except Exception:
                resume_text = ""

    if not resume_text:
        resume_text = f"Candidate interested in {mock.job_role} with strong foundational skills."

    llm = get_llm_service(get_settings())
    question_texts = await llm.generate_mock_questions(
        job_role=mock.job_role,
        resume_text=resume_text,
        num_questions=mock.question_count,
    )

    questions = await repo.save_mock_questions(mock_id, question_texts)
    await session.commit()
    return questions


@router.get("", response_model=list[MockInterviewResponse])
async def list_candidate_mock_interviews(
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    repo = SqlAlchemyMockInterviewRepository(session)
    return await repo.get_candidate_mock_interviews(current_user.id)


@router.get("/{mock_id}", response_model=MockInterviewDetailResponse)
async def get_mock_interview_detail(
    mock_id: UUID,
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    repo = SqlAlchemyMockInterviewRepository(session)
    mock = await repo.get_mock_interview(mock_id, current_user.id)
    if not mock:
        raise HTTPException(status_code=404, detail="Mock interview session not found.")
    return mock


@router.post("/{mock_id}/questions/{question_id}/answer", response_model=MockQuestionResponse)
async def submit_mock_question_answer(
    mock_id: UUID,
    question_id: UUID,
    body: MockAnswerSubmit,
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    repo = SqlAlchemyMockInterviewRepository(session)
    mock = await repo.get_mock_interview(mock_id, current_user.id)
    if not mock:
        raise HTTPException(status_code=404, detail="Mock interview session not found.")

    target_q = next((q for q in mock.questions if q.id == question_id), None)
    if not target_q:
        raise HTTPException(status_code=404, detail="Question not found in this mock session.")

    llm = get_llm_service(get_settings())
    eval_res = await llm.evaluate_mock_answer(
        job_role=mock.job_role,
        question_text=target_q.question_text,
        answer_text=body.answer_text.strip(),
    )

    updated_q = await repo.save_mock_answer_and_evaluate(
        mock_id=mock_id,
        question_id=question_id,
        candidate_answer=body.answer_text.strip(),
        expected_answer=eval_res["expected_answer"],
        score=eval_res["score"],
        feedback=eval_res["feedback"],
    )
    await session.commit()
    await session.refresh(updated_q)
    return updated_q


@router.post("/{mock_id}/complete", response_model=MockInterviewDetailResponse)
async def complete_mock_interview(
    mock_id: UUID,
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    repo = SqlAlchemyMockInterviewRepository(session)
    mock = await repo.get_mock_interview(mock_id, current_user.id)
    if not mock:
        raise HTTPException(status_code=404, detail="Mock interview session not found.")

    q_and_a_list = [
        {
            "question": q.question_text,
            "candidate_answer": q.candidate_answer or "No response",
            "score": q.ai_score or 0.0,
            "feedback": q.ai_feedback or "",
        }
        for q in mock.questions
    ]

    llm = get_llm_service(get_settings())
    overall_analysis = await llm.generate_mock_overall_analysis(
        job_role=mock.job_role,
        q_and_a_list=q_and_a_list,
    )

    finalized = await repo.finalize_mock_interview(mock_id, overall_analysis)
    await session.commit()
    await session.refresh(finalized)
    return finalized


@router.post("/{mock_id}/feedback", response_model=MockFeedbackResponse, status_code=status.HTTP_201_CREATED)
async def submit_mock_feedback(
    mock_id: UUID,
    body: MockFeedbackCreate,
    current_user: User = Depends(get_current_user),
    session=Depends(get_db_session),
):
    repo = SqlAlchemyMockInterviewRepository(session)
    mock = await repo.get_mock_interview(mock_id, current_user.id)
    if not mock:
        raise HTTPException(status_code=404, detail="Mock interview session not found.")

    try:
        feedback = await repo.save_mock_feedback(
            mock_id=mock_id,
            candidate_id=current_user.id,
            rating=body.rating,
            comment=body.comment,
        )
        await session.commit()
        await session.refresh(feedback)
        return feedback
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
