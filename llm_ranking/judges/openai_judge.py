"""OpenAI vision judge for GPT-4V and GPT-5 models."""

import asyncio
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Any, Optional

try:
    from openai import OpenAI, AzureOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from .base import BaseJudge


class OpenAIJudge(BaseJudge):
    """Judge using OpenAI/Azure GPT models with vision capabilities."""

    # Map friendly names to OpenAI model IDs (deployment names)
    MODEL_MAP = {
        "gpt-5": "gpt-5",
        "gpt-5.2": "gpt-5.2",
        "gpt-5-chat": "gpt-5-chat",
        "gpt-4o": "gpt-4o",
        "gpt-4-vision": "gpt-4-vision-preview",
    }

    # Model-specific API versions (for Azure)
    API_VERSION_MAP = {
        "gpt-5.2": "2025-04-01-preview",
    }

    # Model-specific Azure endpoints
    ENDPOINT_MAP = {
        "gpt-5.2": "https://azure-services-fair-openai1-eastus2n7.azure-api.net",
    }

    # Default API version
    DEFAULT_API_VERSION = "2025-03-01-preview"

    # Default Azure endpoint
    DEFAULT_ENDPOINT = "https://azure-services-fair-openai1-eastus2n3.azure-api.net"

    def __init__(
        self,
        model_id: str = "gpt-5",
        api_key: Optional[str] = None,
        use_azure: bool = True,
        azure_endpoint: Optional[str] = None,
        api_version: Optional[str] = None,
        max_tokens: int = 4096,
        max_retries: int = 5,
    ):
        """Initialize OpenAI vision judge.

        Args:
            model_id: Model ID (friendly name or full model ID)
            api_key: OpenAI/Azure API key
            use_azure: Whether to use Azure OpenAI
            azure_endpoint: Azure endpoint URL
            api_version: Azure API version (auto-detected if not provided)
            max_tokens: Maximum response tokens
            max_retries: Maximum retry attempts
        """
        if not OPENAI_AVAILABLE:
            raise ImportError("openai is required for OpenAIJudge. Install with: pip install openai")

        # Map friendly name to full model ID if needed
        full_model_id = self.MODEL_MAP.get(model_id, model_id)
        super().__init__(full_model_id, max_retries)

        self._friendly_name = model_id
        self.max_tokens = max_tokens

        # Get API key
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY environment variable or api_key parameter required")

        # Determine API version (use model-specific if available)
        if api_version is None:
            api_version = self.API_VERSION_MAP.get(model_id, self.DEFAULT_API_VERSION)

        # Create client
        if use_azure:
            # Use model-specific endpoint if available, otherwise use provided or default
            if azure_endpoint:
                self.azure_endpoint = azure_endpoint
            else:
                self.azure_endpoint = self.ENDPOINT_MAP.get(
                    model_id,
                    os.environ.get("AZURE_OPENAI_ENDPOINT", self.DEFAULT_ENDPOINT)
                )
            self._client = AzureOpenAI(
                api_key=self.api_key,
                api_version=api_version,
                azure_endpoint=self.azure_endpoint,
            )
        else:
            self._client = OpenAI(api_key=self.api_key)

        # Thread pool for async execution
        self._executor = ThreadPoolExecutor(max_workers=5)

    @property
    def judge_name(self) -> str:
        """Return judge identifier."""
        return self._friendly_name

    def _create_image_content(self, images: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Convert image content blocks to OpenAI format.

        Args:
            images: List of image content blocks

        Returns:
            List of OpenAI-compatible content items
        """
        content = []

        for img_block in images:
            if img_block.get("type") == "image":
                source = img_block["source"]
                if source.get("type") == "base64":
                    # Create data URL for OpenAI
                    media_type = source["media_type"]
                    base64_data = source["data"]
                    data_url = f"data:{media_type};base64,{base64_data}"

                    content.append({
                        "type": "image_url",
                        "image_url": {
                            "url": data_url,
                            "detail": "high"
                        }
                    })
            elif img_block.get("type") == "text":
                content.append({
                    "type": "text",
                    "text": img_block["text"]
                })

        return content

    def _invoke_sync(
        self,
        system_prompt: str,
        user_prompt: str,
        image_content: List[Dict[str, Any]],
    ) -> str:
        """Synchronous invoke for use in thread pool."""
        # Build user content: text + images
        user_content = [{"type": "text", "text": user_prompt}] + image_content

        print(f"[OpenAI] Invoking {self.model_id} with {len(image_content)} image blocks...")

        for attempt in range(self.max_retries):
            try:
                # Newer models (GPT-5, o1, etc.) use max_completion_tokens
                # Older models use max_tokens
                use_new_param = any(x in self.model_id.lower() for x in ['gpt-5', 'o1', 'o3'])

                create_kwargs = {
                    "model": self.model_id,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_content}
                    ],
                    "temperature": 0.3,
                }

                if use_new_param:
                    create_kwargs["max_completion_tokens"] = self.max_tokens
                else:
                    create_kwargs["max_tokens"] = self.max_tokens

                print(f"[OpenAI] Sending request (attempt {attempt + 1}/{self.max_retries})...")
                response = self._client.chat.completions.create(**create_kwargs)
                print(f"[OpenAI] Response received")

                return response.choices[0].message.content

            except Exception as e:
                error_str = str(e).lower()

                # Check for rate limiting
                if '429' in error_str or 'rate' in error_str or 'quota' in error_str:
                    if attempt < self.max_retries - 1:
                        wait_time = (2 ** attempt) * 2
                        time.sleep(wait_time)
                    else:
                        raise
                else:
                    raise

        raise Exception(f"Failed after {self.max_retries} retries")

    async def invoke_with_images(
        self,
        system_prompt: str,
        user_prompt: str,
        images: List[Dict[str, Any]],
    ) -> str:
        """Invoke OpenAI with images.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt
            images: List of image content blocks

        Returns:
            Response text
        """
        image_content = self._create_image_content(images)

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self._invoke_sync,
            system_prompt,
            user_prompt,
            image_content,
        )

    def close(self):
        """Cleanup resources."""
        self._executor.shutdown(wait=False)

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        self.close()
