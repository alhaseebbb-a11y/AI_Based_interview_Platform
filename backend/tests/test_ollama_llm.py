from unittest.mock import AsyncMock, patch

import httpx
import pytest

from ai_interview_platform.application.dto.schemas import (
    LLMAnswerEvaluation,
    LLMResumeScreening,
)
from ai_interview_platform.domain.enums import LLMProvider
from ai_interview_platform.infrastructure.config.settings import Settings
from ai_interview_platform.infrastructure.llm.factory import get_llm_service
from ai_interview_platform.infrastructure.llm.ollama_llm import (
    OllamaLLMService,
    parse_questions_from_raw_output,
)
from ai_interview_platform.infrastructure.llm.openai_llm import OpenAILLMService


def test_parse_questions_string_array() -> None:
    raw = '{"questions": ["What is FastAPI?", "Explain async in Python"]}'
    res = parse_questions_from_raw_output(raw, num_questions=2)
    assert res == ["What is FastAPI?", "Explain async in Python"]


def test_parse_questions_object_array() -> None:
    raw = '{"questions": [{"question": "What is React?"}, {"question_text": "What is SQL?"}]}'
    res = parse_questions_from_raw_output(raw, num_questions=2)
    assert res == ["What is React?", "What is SQL?"]


def test_parse_questions_line_delimited_list() -> None:
    raw = "1. What is Docker containerization?\n2. Describe clean architecture in FastAPI."
    res = parse_questions_from_raw_output(raw, num_questions=2)
    assert len(res) == 2
    assert "Docker" in res[0]
    assert "clean architecture" in res[1]


@pytest.mark.asyncio
async def test_ollama_llm_healthcheck_unreachable() -> None:
    service = OllamaLLMService(base_url="http://localhost:11434", model="llama3")
    async with httpx.AsyncClient() as client:
        with patch.object(client, "get", side_effect=httpx.ConnectError("Connection refused")):
            with pytest.raises(RuntimeError) as exc_info:
                await service._check_ollama_health(client)
            assert "Cannot connect to Ollama server" in str(exc_info.value)


@pytest.mark.asyncio
async def test_ollama_llm_screen_resume_success() -> None:
    service = OllamaLLMService(base_url="http://localhost:11434", model="llama3")

    mock_chat_response = {
        "message": {
            "role": "assistant",
            "content": '{"match_score": 85, "reason": "Strong Python and FastAPI background matches requirements."}',
        }
    }
    dummy_req = httpx.Request("POST", "http://localhost:11434/api/chat")

    with patch.object(service, "_check_ollama_health", return_value=None):
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.return_value = httpx.Response(200, json=mock_chat_response, request=dummy_req)

            res = await service.screen_resume(
                job_description="FastAPI Backend Engineer",
                resume_text="Experienced Python FastAPI developer",
            )
            assert isinstance(res, LLMResumeScreening)
            assert res.match_score == 85
            assert "FastAPI" in res.reason


@pytest.mark.asyncio
async def test_ollama_llm_generate_questions_success() -> None:
    service = OllamaLLMService(base_url="http://localhost:11434", model="llama3")

    mock_chat_response = {
        "message": {
            "role": "assistant",
            "content": '{"questions": ["Q1: What is FastAPI?", "Q2: How does async working in Python?"]}',
        }
    }
    dummy_req = httpx.Request("POST", "http://localhost:11434/api/chat")

    with patch.object(service, "_check_ollama_health", return_value=None):
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.return_value = httpx.Response(200, json=mock_chat_response, request=dummy_req)

            questions = await service.generate_questions(
                job_description="Python Dev",
                resume_text="Python",
                num_questions=2,
            )
            assert len(questions) == 2
            assert questions[0] == "Q1: What is FastAPI?"


@pytest.mark.asyncio
async def test_ollama_llm_evaluate_answer_success() -> None:
    service = OllamaLLMService(base_url="http://localhost:11434", model="llama3")

    mock_chat_response = {
        "message": {
            "role": "assistant",
            "content": '{"score": 0.9, "feedback": "Excellent technical response."}',
        }
    }
    dummy_req = httpx.Request("POST", "http://localhost:11434/api/chat")

    with patch.object(service, "_check_ollama_health", return_value=None):
        with patch("httpx.AsyncClient.post") as mock_post:
            mock_post.return_value = httpx.Response(200, json=mock_chat_response, request=dummy_req)

            eval_res = await service.evaluate_answer(
                job_description="Python Dev",
                question_text="What is async?",
                answer_text="Async allows non-blocking execution via event loop.",
            )
            assert isinstance(eval_res, LLMAnswerEvaluation)
            assert eval_res.score == 0.9
            assert "Excellent" in eval_res.feedback


def test_factory_ollama_provider() -> None:
    settings = Settings(
        LLM_PROVIDER=LLMProvider.OLLAMA,
        OLLAMA_BASE_URL="http://localhost:11434",
        OLLAMA_MODEL="llama3",
    )
    llm = get_llm_service(settings)
    assert isinstance(llm, OllamaLLMService)
    assert llm._model == "llama3"


def test_factory_api_provider_valid_key() -> None:
    settings = Settings(
        LLM_PROVIDER=LLMProvider.API,
        LLM_API_KEY="sk-real-valid-api-key-test-12345",
        LLM_MODEL="gpt-4o",
    )
    llm = get_llm_service(settings)
    assert isinstance(llm, OpenAILLMService)


def test_factory_api_provider_missing_key_raises_error() -> None:
    settings = Settings(
        LLM_PROVIDER=LLMProvider.API,
        LLM_API_KEY="",
        OPENAI_API_KEY="",
    )
    with pytest.raises(ValueError) as exc_info:
        get_llm_service(settings)
    assert "missing or invalid" in str(exc_info.value)
