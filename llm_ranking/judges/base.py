"""Base class for LLM judges."""

import json
import re
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple, Any

from ..schemas.ranking import JudgeRanking
from ..utils.prompt_builder import PromptBuilder


class BaseJudge(ABC):
    """Abstract base class for LLM judges."""

    def __init__(
        self,
        model_id: str,
        max_retries: int = 3,
        timeout: int = 120,
    ):
        """Initialize base judge.

        Args:
            model_id: Model identifier for the LLM
            max_retries: Maximum retry attempts
            timeout: Request timeout in seconds
        """
        self.model_id = model_id
        self.max_retries = max_retries
        self.timeout = timeout
        self.prompt_builder = PromptBuilder()

    @property
    @abstractmethod
    def judge_name(self) -> str:
        """Return a unique identifier for this judge.

        Returns:
            String identifier (e.g., 'claude-sonnet-4', 'gemini-3-pro')
        """
        pass

    @abstractmethod
    async def invoke_with_images(
        self,
        system_prompt: str,
        user_prompt: str,
        images: List[Dict[str, Any]],
    ) -> str:
        """Invoke the LLM with images.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt
            images: List of image content blocks

        Returns:
            Raw response text from the LLM
        """
        pass

    async def rank_screenshots(
        self,
        task_prompt: str,
        model_images: Dict[str, List[Tuple[str, str]]],
    ) -> JudgeRanking:
        """Rank screenshots from multiple models.

        Args:
            task_prompt: The original task prompt
            model_images: Dict mapping model_name -> list of (base64_data, media_type)

        Returns:
            JudgeRanking with the evaluation results
        """
        models_order = sorted(model_images.keys())

        if not models_order:
            return JudgeRanking(
                judge_name=self.judge_name,
                ranking=[],
                confidence=0.0,
                reasoning="No models to evaluate",
                error="No model images provided",
            )

        # Build prompts
        system_prompt = self.prompt_builder.build_system_prompt()
        num_angles = max(len(imgs) for imgs in model_images.values()) if model_images else 1
        user_prompt = self.prompt_builder.build_ranking_prompt(
            task_prompt, models_order, num_angles
        )

        # Build image content
        image_content = self.prompt_builder.build_vision_content(
            model_images, models_order
        )

        try:
            response = await self.invoke_with_images(
                system_prompt, user_prompt, image_content
            )

            # Parse the JSON response
            result = self._parse_response(response, models_order)
            return result

        except Exception as e:
            return JudgeRanking(
                judge_name=self.judge_name,
                ranking=models_order,  # Default to alphabetical order on error
                confidence=0.0,
                reasoning=f"Error during evaluation: {str(e)}",
                error=str(e),
            )

    def _parse_response(
        self,
        response: str,
        expected_models: List[str]
    ) -> JudgeRanking:
        """Parse the LLM response into a JudgeRanking.

        Args:
            response: Raw response text
            expected_models: List of expected model names

        Returns:
            Parsed JudgeRanking
        """
        try:
            # Extract JSON from response
            json_str = self._extract_json(response)
            data = json.loads(json_str)

            ranking = data.get("ranking", [])
            confidence = float(data.get("confidence", 0.5))
            reasoning = data.get("reasoning", "No reasoning provided")
            quality_scores = data.get("quality_scores", {})
            faithfulness_scores = data.get("faithfulness_scores", {})

            # Validate ranking contains expected models
            ranking = [m for m in ranking if m in expected_models]

            # Add any missing models at the end
            for model in expected_models:
                if model not in ranking:
                    ranking.append(model)

            return JudgeRanking(
                judge_name=self.judge_name,
                ranking=ranking,
                confidence=min(1.0, max(0.0, confidence)),
                reasoning=reasoning,
                quality_scores={k: float(v) for k, v in quality_scores.items()},
                faithfulness_scores={k: float(v) for k, v in faithfulness_scores.items()},
            )

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # Try to extract ranking from truncated response
            extracted_ranking = self._extract_ranking_from_truncated(response)
            if extracted_ranking:
                # Filter to only expected models
                ranking = [m for m in extracted_ranking if m in expected_models]
                # Add missing models
                for model in expected_models:
                    if model not in ranking:
                        ranking.append(model)

                return JudgeRanking(
                    judge_name=self.judge_name,
                    ranking=ranking,
                    confidence=0.3,  # Low confidence due to truncation
                    reasoning=f"Extracted from truncated response (found {len(extracted_ranking)} models)",
                    error=f"Parse error (recovered): {str(e)}",
                )

            return JudgeRanking(
                judge_name=self.judge_name,
                ranking=expected_models,
                confidence=0.0,
                reasoning=f"Failed to parse response: {response[:500]}",
                error=f"Parse error: {str(e)}",
            )

    def _extract_json(self, text: str) -> str:
        """Extract JSON from text that may contain markdown code blocks.

        Args:
            text: Text possibly containing JSON in code blocks

        Returns:
            Extracted JSON string
        """
        # Try to find JSON in code blocks
        if "```json" in text:
            match = re.search(r'```json\s*([\s\S]*?)\s*```', text)
            if match:
                return match.group(1).strip()

        if "```" in text:
            match = re.search(r'```\s*([\s\S]*?)\s*```', text)
            if match:
                return match.group(1).strip()

        # Try to find raw JSON (starting with {)
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            return match.group(0)

        # If no closing brace found, try to get incomplete JSON
        match = re.search(r'\{[\s\S]*', text)
        if match:
            return match.group(0)

        return text

    def _extract_ranking_from_truncated(self, text: str) -> List[str]:
        """Try to extract ranking list from truncated JSON response.

        Args:
            text: Possibly truncated JSON text

        Returns:
            List of model names found in ranking, or empty list
        """
        # Try to find the ranking array
        match = re.search(r'"ranking"\s*:\s*\[([\s\S]*?)(?:\]|$)', text)
        if match:
            ranking_content = match.group(1)
            # Extract quoted strings
            models = re.findall(r'"([^"]+)"', ranking_content)
            return models
        return []

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        pass
