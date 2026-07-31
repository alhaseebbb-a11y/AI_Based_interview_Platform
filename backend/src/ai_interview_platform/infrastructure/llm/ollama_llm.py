import json
import logging
import re
from typing import Any

import httpx

from ai_interview_platform.application.dto.schemas import (
    LLMAnswerEvaluation,
    LLMQuestionGeneration,
    LLMResumeScreening,
)
from ai_interview_platform.domain.interfaces.llm_service import LLMService

logger = logging.getLogger(__name__)


def parse_questions_from_raw_output(raw_text: str, num_questions: int = 10) -> list[str]:
    """Parse string questions from any JSON structure or text output returned by LLM models."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

    questions: list[str] = []

    # 1. Attempt Pydantic model validation
    try:
        parsed = LLMQuestionGeneration.model_validate_json(cleaned)
        if parsed.questions and len(parsed.questions) > 0:
            return [str(q).strip() for q in parsed.questions if str(q).strip()][:num_questions]
    except Exception:
        pass

    # 2. Attempt generic JSON parsing
    try:
        data = json.loads(cleaned)
        if isinstance(data, dict):
            # Check common keys: 'questions', 'interview_questions', 'data', 'items'
            raw_list = (
                data.get("questions")
                or data.get("interview_questions")
                or data.get("items")
                or data.get("data")
            )
            if isinstance(raw_list, list):
                for item in raw_list:
                    if isinstance(item, str) and item.strip():
                        questions.append(item.strip())
                    elif isinstance(item, dict):
                        q_str = item.get("question") or item.get("question_text") or item.get("text") or item.get("content")
                        if q_str and str(q_str).strip():
                            questions.append(str(q_str).strip())
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, str) and item.strip():
                    questions.append(item.strip())
                elif isinstance(item, dict):
                    q_str = item.get("question") or item.get("question_text") or item.get("text")
                    if q_str and str(q_str).strip():
                        questions.append(str(q_str).strip())
    except Exception:
        pass

    if questions:
        return questions[:num_questions]

    # 3. Fallback: Parse line-by-line numbered list (e.g., "1. What is Python?\n2. What is React?")
    lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
    for line in lines:
        cleaned_line = re.sub(r"^(?:\d+[\.\)]|[\-\*])\s*", "", line).strip()
        if len(cleaned_line) > 10 and not cleaned_line.startswith("{") and not cleaned_line.startswith("}"):
            questions.append(cleaned_line)

    return questions[:num_questions]


class OllamaLLMService(LLMService):
    """Local LLM service powered by Ollama REST API."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "llama3",
        timeout: float = 90.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout = timeout

    async def _check_ollama_health(self, client: httpx.AsyncClient) -> None:
        """Verify that the Ollama server is running, accessible, and has installed models."""
        tags_url = f"{self._base_url}/api/tags"
        try:
            response = await client.get(tags_url, timeout=5.0)
            if response.status_code != 200:
                raise RuntimeError(
                    f"Ollama server at {self._base_url} returned HTTP {response.status_code}."
                )
            data = response.json()
            raw_models = data.get("models", [])
            installed_names = [m.get("name", "") for m in raw_models if m.get("name")]

            if not installed_names:
                raise RuntimeError(
                    f"Ollama server is running at {self._base_url}, but no local models are installed. "
                    f"Please run 'ollama pull {self._model}' in your terminal."
                )

            # Direct match
            if self._model in installed_names:
                return

            # Fuzzy match e.g. "llama3.2" -> "llama3.2:latest" or "llama3" -> "llama3.2:latest"
            matched = next(
                (name for name in installed_names if self._model in name or name.split(":")[0] == self._model.split(":")[0]),
                None,
            )
            if matched:
                logger.info("Auto-matched requested model '%s' to installed model '%s'", self._model, matched)
                self._model = matched
                return

            # Fallback to the first available model if single model installed
            if len(installed_names) == 1:
                logger.warning(
                    "Configured model '%s' not found, defaulting to single installed model '%s'",
                    self._model,
                    installed_names[0],
                )
                self._model = installed_names[0]
                return

            raise RuntimeError(
                f"Configured model '{self._model}' is not installed in Ollama. "
                f"Available models: {installed_names}. Please run 'ollama pull {self._model}'."
            )
        except httpx.ConnectError as exc:
            raise RuntimeError(
                f"Cannot connect to Ollama server at {self._base_url}. "
                "Please ensure Ollama service is installed and running ('ollama serve')."
            ) from exc
        except httpx.TimeoutException as exc:
            raise RuntimeError(
                f"Connection to Ollama server at {self._base_url} timed out."
            ) from exc
        except Exception as exc:
            if isinstance(exc, RuntimeError):
                raise
            raise RuntimeError(f"Ollama health check failed: {exc}") from exc

    async def _chat_completion(
        self, client: httpx.AsyncClient, system_prompt: str, user_prompt: str
    ) -> str:
        """Send a chat completion request to Ollama and return assistant text response."""
        await self._check_ollama_health(client)

        chat_url = f"{self._base_url}/api/chat"
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "format": "json",
        }

        logger.info("Sending chat completion request to Ollama at %s (model: %s)", chat_url, self._model)
        try:
            response = await client.post(chat_url, json=payload, timeout=self._timeout)
            response.raise_for_status()
            data = response.json()
            content = data.get("message", {}).get("content", "")
            if not content:
                raise ValueError("Ollama returned an empty response.")
            logger.info("Received chat completion response from Ollama (length: %d chars)", len(content))
            return content
        except httpx.HTTPStatusError as exc:
            logger.error("Ollama HTTP status error: %s", exc)
            raise RuntimeError(
                f"Ollama API request failed with status code {exc.response.status_code}: {exc.response.text}"
            ) from exc
        except httpx.TimeoutException as exc:
            logger.error("Ollama request timeout for model %s", self._model)
            raise RuntimeError(
                f"Ollama API request timed out after {self._timeout} seconds. "
                "The model might still be loading or generating."
            ) from exc
        except Exception as exc:
            if isinstance(exc, (RuntimeError, ValueError)):
                raise
            logger.error("Unexpected error during Ollama chat completion: %s", exc)
            raise RuntimeError(f"Failed to communicate with Ollama: {exc}") from exc

    def _clean_json_response(self, text: str) -> str:
        """Extract clean JSON content if wrapped in markdown formatting."""
        text = text.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)
        return text.strip()

    async def screen_resume(
        self, job_description: str, resume_text: str
    ) -> LLMResumeScreening:
        logger.info("Initiating LLM resume screening with Ollama (model: %s)...", self._model)
        system_prompt = (
            "You are an expert technical recruiter evaluating candidate resumes against job descriptions. "
            "Analyze the candidate resume against the target job description. "
            "Return strictly a JSON object with two fields:\n"
            '- "match_score": an integer between 0 and 100 representing suitability match.\n'
            '- "reason": a concise summary explaining the match score.\n'
            "Return valid JSON ONLY."
        )
        user_prompt = f"Job Description:\n{job_description}\n\nCandidate Resume:\n{resume_text}"

        async with httpx.AsyncClient() as client:
            raw_response = await self._chat_completion(client, system_prompt, user_prompt)

        clean_json = self._clean_json_response(raw_response)
        try:
            res = LLMResumeScreening.model_validate_json(clean_json)
            logger.info("Ollama resume screening complete. Match score: %d", res.match_score)
            return res
        except Exception as exc:
            logger.error("Failed to parse Ollama resume screening output: %s", clean_json)
            raise ValueError(
                f"Ollama output could not be parsed into LLMResumeScreening schema: {exc}"
            ) from exc

    async def generate_questions(
        self, job_description: str, resume_text: str, num_questions: int = 10
    ) -> list[str]:
        logger.info(
            "Initiating LLM question generation with Ollama for %d questions (model: %s)...",
            num_questions,
            self._model,
        )
        basic_count = max(1, round(num_questions * 0.3))
        system_prompt = (
            "You are an expert senior technical interviewer. "
            f"Analyze the job description and candidate resume. Generate EXACTLY {num_questions} technical interview questions.\n"
            f"- Questions 1 to {basic_count}: Basic fundamental concepts.\n"
            f"- Questions {basic_count + 1} to {num_questions}: Moderate difficulty scenario and system design questions.\n"
            'Return strictly a JSON object formatted as: {"questions": ["Question 1", "Question 2", ...]}\n'
            "Return valid JSON ONLY."
        )
        user_prompt = f"Target Job Description:\n{job_description}\n\nCandidate Resume Extracted Content:\n{resume_text}"

        async with httpx.AsyncClient() as client:
            raw_response = await self._chat_completion(client, system_prompt, user_prompt)

        questions = parse_questions_from_raw_output(raw_response, num_questions=num_questions)
        if not questions:
            logger.error("Ollama generated 0 questions from response: %s", raw_response)
            raise RuntimeError(
                f"Ollama model '{self._model}' returned an unparseable response with 0 questions."
            )

        logger.info("Ollama successfully generated %d interview questions.", len(questions))
        return questions

    async def evaluate_answer(
        self, job_description: str, question_text: str, answer_text: str
    ) -> LLMAnswerEvaluation:
        logger.info("Initiating LLM answer evaluation with Ollama (model: %s)...", self._model)
        system_prompt = (
            "You are a strict technical evaluator. Analyze the candidate's answer against the specific technical question.\n"
            "Assign a score between 0.0 and 1.0 (float) and concise feedback.\n"
            'Return strictly a JSON object formatted as: {"score": float, "feedback": "string"}\n'
            "Return valid JSON ONLY."
        )
        user_prompt = (
            f"Target Job Context:\n{job_description}\n\n"
            f"Technical Question:\n{question_text}\n\n"
            f"Candidate Submitted Answer:\n{answer_text}"
        )

        async with httpx.AsyncClient() as client:
            raw_response = await self._chat_completion(client, system_prompt, user_prompt)

        clean_json = self._clean_json_response(raw_response)
        try:
            res = LLMAnswerEvaluation.model_validate_json(clean_json)
            logger.info("Ollama answer evaluation complete. Score: %.2f", res.score)
            return res
        except Exception as exc:
            logger.error("Failed to parse Ollama answer evaluation output: %s", clean_json)
            raise ValueError(
                f"Ollama output could not be parsed into LLMAnswerEvaluation schema: {exc}"
            ) from exc

    async def generate_mock_questions(
        self, job_role: str, resume_text: str, num_questions: int = 5
    ) -> list[str]:
        logger.info("Initiating mock question generation for role '%s' (%d questions)...", job_role, num_questions)
        system_prompt = (
            f"You are an expert technical interviewer for the role of {job_role}.\n"
            f"Generate exactly {num_questions} technical interview questions tailored specifically to the candidate's background and resume skills.\n"
            "Order the questions logically progressing from basic to intermediate and advanced topics.\n"
            f'Return strictly a JSON object with a key "questions" containing a list of {num_questions} question strings.\n'
            'Example: {"questions": ["Question 1...", "Question 2..."]}\n'
            "Return valid JSON ONLY."
        )
        user_prompt = f"Target Role: {job_role}\n\nCandidate Resume Content:\n{resume_text}"

        async with httpx.AsyncClient() as client:
            raw_response = await self._chat_completion(client, system_prompt, user_prompt)

        questions = parse_questions_from_raw_output(raw_response, num_questions=num_questions)
        if not questions:
            logger.error("Ollama generated 0 mock questions from response: %s", raw_response)
            raise RuntimeError(
                f"Ollama model '{self._model}' returned an unparseable response for mock questions."
            )
        return questions

    async def evaluate_mock_answer(
        self, job_role: str, question_text: str, answer_text: str
    ) -> dict[str, Any]:
        logger.info("Initiating mock answer evaluation for role '%s'...", job_role)
        system_prompt = (
            f"You are an authoritative technical interviewer evaluating a {job_role} candidate's answer.\n"
            "1. Generate an independent, complete, technically correct reference expected answer. Do NOT simply rewrite or edit the candidate's answer.\n"
            "2. Evaluate the candidate's answer against the question and technical correctness.\n"
            "3. Assign a score between 0.0 and 10.0 (float/int).\n"
            'Return strictly a JSON object formatted as:\n'
            '{\n'
            '  "score": 8.0,\n'
            '  "expected_answer": "An independent, comprehensive technical answer...",\n'
            '  "feedback": "Detailed feedback on what the candidate got right or missed..."\n'
            '}\n'
            "Return valid JSON ONLY."
        )
        user_prompt = (
            f"Role: {job_role}\n\n"
            f"Question:\n{question_text}\n\n"
            f"Candidate Answer:\n{answer_text}"
        )

        async with httpx.AsyncClient() as client:
            raw_response = await self._chat_completion(client, system_prompt, user_prompt)

        clean_json = self._clean_json_response(raw_response)
        try:
            parsed = json.loads(clean_json)
            score = float(parsed.get("score", 5.0))
            score = max(0.0, min(10.0, score))
            expected_answer = str(parsed.get("expected_answer", "Standard technical solution.")).strip()
            feedback = str(parsed.get("feedback", "No detailed evaluation provided.")).strip()
            return {
                "score": round(score, 1),
                "expected_answer": expected_answer,
                "feedback": feedback,
            }
        except Exception as exc:
            logger.error("Failed to parse Ollama mock evaluation response: %s", clean_json)
            return {
                "score": 5.0,
                "expected_answer": "Complete technical reference answer.",
                "feedback": f"Evaluation processed: {exc}",
            }

    async def generate_mock_overall_analysis(
        self, job_role: str, q_and_a_list: list[dict[str, Any]]
    ) -> dict[str, Any]:
        logger.info("Generating overall mock interview analysis...")
        system_prompt = (
            f"You are a senior technical hiring manager reviewing a candidate's completed mock interview for {job_role}.\n"
            "Review the list of questions, candidate answers, and scores.\n"
            "Generate overall feedback summarizing strengths, areas to improve, recommended preparation topics, and overall performance rating ('Excellent', 'Good', 'Satisfactory', or 'Needs Preparation').\n"
            'Return strictly a JSON object formatted as:\n'
            '{\n'
            '  "strengths": "Bullet points or paragraph of candidate strengths...",\n'
            '  "areas_to_improve": "Bullet points or paragraph of areas needing improvement...",\n'
            '  "recommended_prep": "Specific topics and technologies to study...",\n'
            '  "overall_performance": "Good"\n'
            '}\n'
            "Return valid JSON ONLY."
        )
        user_prompt = f"Role: {job_role}\n\nQ&A Record:\n{json.dumps(q_and_a_list, indent=2)}"

        async with httpx.AsyncClient() as client:
            raw_response = await self._chat_completion(client, system_prompt, user_prompt)

        clean_json = self._clean_json_response(raw_response)
        try:
            parsed = json.loads(clean_json)
            return {
                "strengths": str(parsed.get("strengths", "Demonstrated solid fundamental knowledge.")),
                "areas_to_improve": str(parsed.get("areas_to_improve", "Focus on depth and edge cases.")),
                "recommended_prep": str(parsed.get("recommended_prep", "Review core system design and frameworks.")),
                "overall_performance": str(parsed.get("overall_performance", "Good")),
            }
        except Exception as exc:
            logger.error("Failed to parse Ollama overall analysis response: %s", clean_json)
            return {
                "strengths": "Completed all technical questions.",
                "areas_to_improve": "Continue practicing technical interviewing.",
                "recommended_prep": "Review key computer science fundamentals.",
                "overall_performance": "Good",
            }
