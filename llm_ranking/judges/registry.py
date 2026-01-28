"""Judge registry and factory for creating LLM judges."""

from typing import Dict, List, Optional, Type, Any

from .base import BaseJudge
from .bedrock_judge import BedrockVisionJudge
from .gemini_judge import GeminiJudge
from .openai_judge import OpenAIJudge


class JudgeRegistry:
    """Registry for LLM judge implementations."""

    _judges: Dict[str, Type[BaseJudge]] = {
        # Bedrock/Claude judges
        "claude-sonnet-4": BedrockVisionJudge,
        "claude-sonnet-4-5": BedrockVisionJudge,
        "claude-opus-4": BedrockVisionJudge,
        "claude-opus-4-5": BedrockVisionJudge,

        # Gemini judges
        "gemini-3-pro": GeminiJudge,
        "gemini-3-flash": GeminiJudge,
        "gemini-2-pro": GeminiJudge,
        "gemini-pro-latest": GeminiJudge,

        # OpenAI judges
        "gpt-5": OpenAIJudge,
        "gpt-5.2": OpenAIJudge,
        "gpt-5-chat": OpenAIJudge,
        "gpt-4o": OpenAIJudge,
    }

    @classmethod
    def list_available(cls) -> List[str]:
        """List all available judge names.

        Returns:
            List of judge identifier strings
        """
        return list(cls._judges.keys())

    @classmethod
    def get_judge_class(cls, judge_name: str) -> Type[BaseJudge]:
        """Get the judge class for a given name.

        Args:
            judge_name: Judge identifier

        Returns:
            Judge class

        Raises:
            ValueError: If judge name is not found
        """
        if judge_name not in cls._judges:
            raise ValueError(
                f"Unknown judge: {judge_name}. Available: {cls.list_available()}"
            )
        return cls._judges[judge_name]

    @classmethod
    def create_judge(
        cls,
        judge_name: str,
        **kwargs
    ) -> BaseJudge:
        """Create a judge instance.

        Args:
            judge_name: Judge identifier
            **kwargs: Additional arguments passed to judge constructor

        Returns:
            Configured judge instance
        """
        judge_class = cls.get_judge_class(judge_name)
        return judge_class(model_id=judge_name, **kwargs)

    @classmethod
    def register(cls, name: str, judge_class: Type[BaseJudge]):
        """Register a new judge type.

        Args:
            name: Judge identifier
            judge_class: Judge class to register
        """
        cls._judges[name] = judge_class


def get_judge(
    judge_name: str,
    **kwargs
) -> BaseJudge:
    """Convenience function to get a judge by name.

    Args:
        judge_name: Judge identifier
        **kwargs: Additional arguments

    Returns:
        Configured judge instance
    """
    return JudgeRegistry.create_judge(judge_name, **kwargs)


def create_judges(
    judge_names: List[str],
    gemini_api_key: Optional[str] = None,
    openai_api_key: Optional[str] = None,
    **kwargs
) -> List[BaseJudge]:
    """Create multiple judge instances.

    Args:
        judge_names: List of judge identifiers
        gemini_api_key: API key for Gemini judges
        openai_api_key: API key for OpenAI judges
        **kwargs: Additional arguments passed to all judges

    Returns:
        List of configured judge instances
    """
    judges = []

    for name in judge_names:
        try:
            judge_class = JudgeRegistry.get_judge_class(name)

            # Add appropriate API key based on judge type
            judge_kwargs = dict(kwargs)
            if judge_class == GeminiJudge and gemini_api_key:
                judge_kwargs["api_key"] = gemini_api_key
            elif judge_class == OpenAIJudge and openai_api_key:
                judge_kwargs["api_key"] = openai_api_key

            judge = judge_class(model_id=name, **judge_kwargs)
            judges.append(judge)

        except ImportError as e:
            print(f"[WARNING] Could not create judge '{name}': {e}")
        except Exception as e:
            print(f"[WARNING] Error creating judge '{name}': {e}")

    return judges
