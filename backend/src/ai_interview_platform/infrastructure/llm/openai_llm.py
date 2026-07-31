from typing import Any
from openai import AsyncOpenAI

from ai_interview_platform.application.dto.schemas import (
    LLMAnswerEvaluation,
    LLMQuestionGeneration,
    LLMResumeScreening,
)
from ai_interview_platform.domain.interfaces.llm_service import LLMService


class OpenAILLMService(LLMService):
    def __init__(self, api_key: str, model: str = "gpt-4o") -> None:
        self._client = AsyncOpenAI(api_key=api_key)
        self._model = model

    async def screen_resume(
        self, job_description: str, resume_text: str
    ) -> LLMResumeScreening:
        response = await self._client.beta.chat.completions.parse(
            model=self._model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert technical recruiter. Evaluate the candidate's resume "
                        "against the job description and output a match_score (0-100) and reason."
                    ),
                },
                {
                    "role": "user",
                    "content": f"Job Description:\n{job_description}\n\nCandidate Resume:\n{resume_text}",
                },
            ],
            response_format=LLMResumeScreening,
        )
        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValueError("Failed to parse LLM resume screening response.")
        return parsed

    async def generate_questions(
        self, job_description: str, resume_text: str, num_questions: int = 10
    ) -> list[str]:
        basic_count = max(1, round(num_questions * 0.3))   # ~30% basic
        moderate_count = num_questions - basic_count        # ~70% moderate
        response = await self._client.beta.chat.completions.parse(
            model=self._model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are an expert senior technical interviewer. Carefully analyze the candidate's resume text "
                        "and extract their specific programming languages, core frameworks, tools, and technical projects. "
                        "Cross-reference them with the Job Description requirements.\n\n"
                        f"You MUST generate EXACTLY {num_questions} tailored technical interview questions based strictly on the candidate's "
                        "claimed resume skills and job requirements:\n"
                        f"- Questions 1 to {basic_count}: MUST focus on basic fundamental concepts, core syntax, and primary principles of the candidate's technical skills.\n"
                        f"- Questions {basic_count + 1} through {num_questions}: MUST be of MODERATE difficulty, focusing on scenario-based problem solving, real-world debugging, system design, and practical architecture choices.\n\n"
                        f"Ensure all {num_questions} questions are unique, highly relevant to the candidate's resume, and ordered logically from basic to moderate."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Target Job Description:\n{job_description}\n\n"
                        f"Candidate Resume Extracted Content:\n{resume_text}"
                    ),
                },
            ],
            response_format=LLMQuestionGeneration,
        )
        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValueError("Failed to parse LLM question generation response.")
        # Enforce exact count even if LLM over/under-generates
        return parsed.questions[:num_questions]


    async def evaluate_answer(
        self, job_description: str, question_text: str, answer_text: str
    ) -> LLMAnswerEvaluation:
        response = await self._client.beta.chat.completions.parse(
            model=self._model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a strict technical evaluator. Analyze the candidate's answer against the specific question.\n"
                        "Determine whether the answer is technically accurate, complete, and relevant:\n"
                        "- If the candidate's answer is incorrect, off-topic, evasive, or uninformative: Assign a low score (0.0 to 0.40).\n"
                        "- If the candidate's answer is partially correct or lacks technical depth: Assign a moderate score (0.41 to 0.69).\n"
                        "- If the candidate's answer is accurate, detailed, and demonstrates solid technical understanding: Assign a high score (0.70 to 1.0).\n\n"
                        "Provide 1-3 sentences of clear, objective technical feedback explaining the score."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Target Job Context:\n{job_description}\n\n"
                        f"Technical Question:\n{question_text}\n\n"
                        f"Candidate Submitted Answer:\n{answer_text}"
                    ),
                },
            ],
            response_format=LLMAnswerEvaluation,
        )
        parsed = response.choices[0].message.parsed
        if parsed is None:
            raise ValueError("Failed to parse LLM answer evaluation response.")
        return parsed

    async def generate_mock_questions(
        self, job_role: str, resume_text: str, num_questions: int = 5
    ) -> list[str]:
        return await self.generate_questions(f"Job Role: {job_role}", resume_text, num_questions)

    async def evaluate_mock_answer(
        self, job_role: str, question_text: str, answer_text: str
    ) -> dict[str, Any]:
        eval_res = await self.evaluate_answer(f"Role: {job_role}", question_text, answer_text)
        score_10 = round(eval_res.score * 10.0, 1)
        return {
            "score": max(0.0, min(10.0, score_10)),
            "expected_answer": f"Standard technical solution for {question_text}.",
            "feedback": eval_res.feedback,
        }

    async def generate_mock_overall_analysis(
        self, job_role: str, q_and_a_list: list[dict[str, Any]]
    ) -> dict[str, Any]:
        return {
            "strengths": "Demonstrated solid technical understanding across answered questions.",
            "areas_to_improve": "Focus on system architecture depth and performance optimization.",
            "recommended_prep": "Review advanced framework patterns and data structure algorithms.",
            "overall_performance": "Good",
        }

