"""
Base AI client interface — all providers (Groq) implement this.
Callers program to this interface; model_router decides which concrete client to return.
"""
from abc import ABC, abstractmethod


# Appended to user-facing LLM system prompts: the app is a wellness tool, not a medical device.
WELLNESS_GUARDRAIL = (
    "This is a general wellness and fitness app, NOT a medical device. Never diagnose, and never give "
    "condition-specific treatment or diet-for-disease advice. If the user mentions a condition or injury, "
    "only add a short safety caution (e.g. check with your doctor before this exercise) and avoid risky "
    "exercises; otherwise stay with general fitness and nutrition guidance."
)


class AIError(RuntimeError):
    """Raised when an AI provider fails after all retry attempts."""


class BaseAIClient(ABC):

    @abstractmethod
    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        contents: list | None = None,
        temperature: float = 0.2,
    ) -> dict:
        """
        Call the AI provider and return a parsed JSON dict.

        Args:
            system_prompt: Role/context instructions for the model.
            user_prompt:   The actual request text.
            contents:      Optional multimodal content (images, PDFs) as
                           [{"mime_type": "image/jpeg", "data": <bytes>}].
            temperature:   Sampling temperature (0.1 = deterministic, 0.5 = creative).

        Returns:
            Parsed dict from the model's JSON response.

        Raises:
            AIError: If the provider fails after all retries or returns unparseable JSON.
        """

    @abstractmethod
    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        contents: list | None = None,
    ) -> str:
        """
        Call the AI provider and return plain text.

        Raises:
            AIError: On provider failure.
        """
