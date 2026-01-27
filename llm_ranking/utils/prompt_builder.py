"""Prompt building utilities for LLM ranking."""

from typing import Dict, List, Optional, Tuple


class PromptBuilder:
    """Build prompts for LLM-based screenshot ranking."""

    RANKING_SYSTEM_PROMPT = """You are an expert evaluator of 3D voxel renderings. Your task is to rank screenshots from different AI models based on how well they match a given prompt.

You will be shown screenshots from multiple models (each model may have 4 different viewing angles: front, side, back, and top-down views). Evaluate each model's output based on:

1. **Quality** (50%): Rendering clarity, proper proportions, no visual artifacts, correct materials/colors
2. **Faithfulness** (50%): How accurately the output matches what was requested in the prompt

Important guidelines:
- A blank/empty screenshot indicates the code failed to produce any output - rank these last
- Consider all 4 angles together when evaluating a model's output
- If outputs are very similar, consider subtle differences in quality
- Be consistent in your evaluation criteria across all models

Respond with a JSON object containing your ranking and analysis."""

    RANKING_USER_PROMPT_TEMPLATE = """## Task Prompt
The AI models were asked to generate voxel code to create:
"{prompt}"

## Model Screenshots
Below are the screenshots from {num_models} different models. Each model has {num_angles} viewing angle(s).

{model_descriptions}

## Your Task
Rank all {num_models} models from BEST to WORST based on quality and faithfulness to the prompt.

Respond with a JSON object in this exact format:
```json
{{
    "ranking": ["model_name_1", "model_name_2", ...],
    "quality_scores": {{"model_name": 0.0-1.0, ...}},
    "faithfulness_scores": {{"model_name": 0.0-1.0, ...}},
    "confidence": 0.0-1.0,
    "reasoning": "Brief explanation of your ranking decisions"
}}
```

The ranking should list models from best (first) to worst (last). Scores should be between 0.0 and 1.0."""

    def __init__(self):
        """Initialize prompt builder."""
        pass

    def build_system_prompt(self) -> str:
        """Get the system prompt for ranking.

        Returns:
            System prompt string
        """
        return self.RANKING_SYSTEM_PROMPT

    def build_ranking_prompt(
        self,
        task_prompt: str,
        models: List[str],
        num_angles_per_model: int = 4
    ) -> str:
        """Build the user prompt for ranking.

        Args:
            task_prompt: The original task prompt
            models: List of model names being evaluated
            num_angles_per_model: Number of viewing angles per model

        Returns:
            User prompt string
        """
        model_descriptions = []
        for i, model in enumerate(models, 1):
            model_descriptions.append(f"**Model {i}: {model}**")
            if num_angles_per_model > 1:
                model_descriptions.append(f"(Images {i}.1 through {i}.{num_angles_per_model} show different viewing angles)")
            model_descriptions.append("")

        return self.RANKING_USER_PROMPT_TEMPLATE.format(
            prompt=task_prompt,
            num_models=len(models),
            num_angles=num_angles_per_model,
            model_descriptions="\n".join(model_descriptions)
        )

    def build_vision_content(
        self,
        model_images: Dict[str, List[Tuple[str, str]]],
        models_order: List[str]
    ) -> List[Dict]:
        """Build the content array with text and images for vision API.

        Args:
            model_images: Dict mapping model_name -> list of (base64_data, media_type)
            models_order: Ordered list of model names

        Returns:
            List of content blocks for vision API
        """
        content = []

        for i, model_name in enumerate(models_order, 1):
            images = model_images.get(model_name, [])

            # Add model header as text
            content.append({
                "type": "text",
                "text": f"\n--- Model {i}: {model_name} ---\n"
            })

            # Add images for this model
            for j, (base64_data, media_type) in enumerate(images, 1):
                content.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": base64_data,
                    }
                })

            if not images:
                content.append({
                    "type": "text",
                    "text": "(No images available for this model)"
                })

        return content


def build_ranking_prompt(
    task_prompt: str,
    models: List[str],
    num_angles: int = 4
) -> Tuple[str, str]:
    """Convenience function to build ranking prompts.

    Args:
        task_prompt: The original task prompt
        models: List of model names
        num_angles: Number of angles per model

    Returns:
        Tuple of (system_prompt, user_prompt)
    """
    builder = PromptBuilder()
    return builder.build_system_prompt(), builder.build_ranking_prompt(task_prompt, models, num_angles)
