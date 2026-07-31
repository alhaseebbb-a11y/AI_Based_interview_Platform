import json

from anthropic import AsyncAnthropic

from ai_interview_platform.application.dto.schemas import (
    LLMAnswerEvaluation,
    LLMQuestionGeneration,
    LLMResumeScreening,
)
from ai_interview_platform.domain.interfaces.llm_service import LLMService


class AnthropicLLMService(LLMService):
    def __init__(
        self, api_key: str, model: str = "claude-3-5-sonnet-20241022"
    ) -> None:
        self._client = AsyncAnthropic(api_key=api_key)
        self._model = model

    async def screen_resume(
        self, job_description: str, resume_text: str
    ) -> LLMResumeScreening:
        prompt = (
            "Evaluate candidate resume against Job Description. Output strictly JSON:\n"
            '{"match_score": int (0-100), "reason": "string"}\n\n'
            f"Job Description:\n{job_description}\n\nCandidate Resume:\n{resume_text}"
        )
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        data = json.loads(content)
        return LLMResumeScreening.model_validate(data)

    async def generate_questions(
        self, job_description: str, resume_text: str
    ) -> list[str]:
        prompt = (
            "You are an expert senior technical interviewer. Analyze candidate resume and job description.\n"
            "Generate EXACTLY 10 tailored technical interview questions:\n"
            "- Questions 1, 2, and 3: MUST cover basic fundamental concepts of candidate's skills.\n"
            "- Questions 4 to 10: MUST be of MODERATE difficulty, focusing on scenarios, debugging, and architecture.\n"
            'Output strictly JSON: {"questions": ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10"]}\n\n'
            f"Job Description:\n{job_description}\n\nCandidate Resume:\n{resume_text}"
        )
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        data = json.loads(content)
        parsed = LLMQuestionGeneration.model_validate(data)
        return parsed.questions

    async def evaluate_answer(
        self, job_description: str, question_text: str, answer_text: str
    ) -> LLMAnswerEvaluation:
        prompt = (
            "Evaluate candidate answer. Output strictly JSON:\n"
            '{"score": float (0.0-1.0), "feedback": "string"}\n\n'
            f"Job Description:\n{job_description}\n\n"
            f"Question:\n{question_text}\n\n"
            f"Candidate Answer:\n{answer_text}"
        )
        response = await self._client.messages.create(
            model=self._model,
            max_tokens=500,
            messages=[{"role": "user", "content": prompt}],
        )
        content = response.content[0].text
        data = json.loads(content)
        return LLMAnswerEvaluation.model_validate(data)
