"""LLM service factory: selects provider based on settings."""

import logging

from ai_interview_platform.domain.enums import LLMProvider
from ai_interview_platform.domain.interfaces.llm_service import LLMService
from ai_interview_platform.infrastructure.config.settings import Settings
from ai_interview_platform.infrastructure.llm.ollama_llm import OllamaLLMService

logger = logging.getLogger(__name__)

# Keys that look configured but aren't real
_PLACEHOLDER_PATTERNS = {
    "your-openai-api-key-here",
    "your-anthropic-api-key-here",
    "sk-placeholder",
    "placeholder",
    "changeme",
    "",
}


def _is_placeholder(key: str | None) -> bool:
    if not key:
        return True
    return key.strip().lower() in _PLACEHOLDER_PATTERNS


def get_llm_service(settings: Settings) -> LLMService:
    """Factory function to build the LLM provider service based on settings."""

    # 1. Ollama (Local Development / Testing)
    if settings.llm_provider == LLMProvider.OLLAMA:
        logger.info(
            "LLM provider set to Ollama. Base URL: %s, Model: %s",
            settings.ollama_base_url,
            settings.ollama_model,
        )
        return OllamaLLMService(
            base_url=settings.ollama_base_url,
            model=settings.ollama_model,
        )

    # 2. Anthropic API
    if settings.llm_provider == LLMProvider.ANTHROPIC or (
        settings.llm_provider == LLMProvider.API
        and settings.llm_api_provider.lower() == "anthropic"
    ):
        api_key = settings.llm_api_key or settings.anthropic_api_key
        model = settings.llm_model if settings.llm_model != "gpt-4o" else settings.anthropic_model
        if _is_placeholder(api_key):
            raise ValueError(
                "ANTHROPIC_API_KEY / LLM_API_KEY is missing or invalid. "
                "Please configure a valid API key in .env or environment variables."
            )
        from ai_interview_platform.infrastructure.llm.anthropic_llm import AnthropicLLMService
        return AnthropicLLMService(
            api_key=api_key,
            model=model,
        )

    # 3. Paid API / OpenAI (Default for production)
    if settings.llm_provider in (LLMProvider.API, LLMProvider.OPENAI):
        api_key = settings.llm_api_key or settings.openai_api_key
        model = settings.llm_model or settings.openai_model
        if _is_placeholder(api_key):
            raise ValueError(
                "OPENAI_API_KEY / LLM_API_KEY is missing or invalid. "
                "Please configure a valid API key in .env or environment variables."
            )
        from ai_interview_platform.infrastructure.llm.openai_llm import OpenAILLMService
        return OpenAILLMService(
            api_key=api_key,
            model=model,
        )

    raise ValueError(f"Unsupported LLM provider: '{settings.llm_provider}'")
