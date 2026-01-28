"""Google Gemini vision judge using the new google.genai package."""

import asyncio
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Any, Optional
import base64

try:
    from google import genai
    from google.genai import types
    GEMINI_AVAILABLE = True
except ImportError:
    try:
        # Fallback to old package for backwards compatibility
        import google.generativeai as genai_old
        from google.generativeai.types import HarmCategory, HarmBlockThreshold
        GEMINI_AVAILABLE = True
        USE_OLD_PACKAGE = True
    except ImportError:
        GEMINI_AVAILABLE = False
        USE_OLD_PACKAGE = False
else:
    USE_OLD_PACKAGE = False

from .base import BaseJudge


class GeminiJudge(BaseJudge):
    """Judge using Google Gemini with vision capabilities."""

    # Map friendly names to Gemini model IDs
    MODEL_MAP = {
        "gemini-3-pro": "gemini-2.5-pro",
        "gemini-3-flash": "gemini-2.5-flash",
        "gemini-2-pro": "gemini-2.0-pro-exp",
        "gemini-pro": "gemini-pro-vision",
        "gemini-pro-latest": "gemini-2.5-pro-preview-05-06",
    }

    def __init__(
        self,
        model_id: str = "gemini-3-pro",
        api_key: Optional[str] = None,
        max_tokens: int = 8192,
        max_retries: int = 5,
    ):
        """Initialize Gemini vision judge.

        Args:
            model_id: Model ID (friendly name or full Gemini ID)
            api_key: Google API key
            max_tokens: Maximum response tokens
            max_retries: Maximum retry attempts
        """
        if not GEMINI_AVAILABLE:
            raise ImportError("google-genai is required for GeminiJudge. Install with: pip install google-genai")

        # Map friendly name to full model ID if needed
        full_model_id = self.MODEL_MAP.get(model_id, model_id)
        super().__init__(full_model_id, max_retries)

        self._friendly_name = model_id
        self.max_tokens = max_tokens

        # Configure API
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable or api_key parameter required")

        if USE_OLD_PACKAGE:
            # Use old google.generativeai package
            genai_old.configure(api_key=self.api_key)
            self._model = genai_old.GenerativeModel(model_name=self.model_id)
            self._client = None
        else:
            # Use new google.genai package
            self._client = genai.Client(api_key=self.api_key)
            self._model = None

        # Thread pool for async execution
        self._executor = ThreadPoolExecutor(max_workers=5)

    @property
    def judge_name(self) -> str:
        """Return judge identifier."""
        return self._friendly_name

    def _create_image_parts_new(self, images: List[Dict[str, Any]]) -> List[Any]:
        """Convert image content blocks to new Gemini format.

        Args:
            images: List of image content blocks

        Returns:
            List of Gemini-compatible content parts
        """
        parts = []

        for img_block in images:
            if img_block.get("type") == "image":
                source = img_block["source"]
                if source.get("type") == "base64":
                    # Create Part with inline data for new API
                    parts.append(types.Part.from_bytes(
                        data=base64.b64decode(source["data"]),
                        mime_type=source["media_type"]
                    ))
            elif img_block.get("type") == "text":
                parts.append(types.Part.from_text(img_block["text"]))

        return parts

    def _create_image_parts_old(self, images: List[Dict[str, Any]]) -> List[Any]:
        """Convert image content blocks to old Gemini format.

        Args:
            images: List of image content blocks

        Returns:
            List of Gemini-compatible image parts
        """
        parts = []

        for img_block in images:
            if img_block.get("type") == "image":
                source = img_block["source"]
                if source.get("type") == "base64":
                    parts.append({
                        "inline_data": {
                            "mime_type": source["media_type"],
                            "data": source["data"]
                        }
                    })
            elif img_block.get("type") == "text":
                parts.append(img_block["text"])

        return parts

    def _invoke_sync_new(
        self,
        system_prompt: str,
        user_prompt: str,
        image_parts: List[Any],
    ) -> str:
        """Synchronous invoke using new google.genai package."""
        import re

        # Build contents with text and images
        contents = [types.Part.from_text(f"{system_prompt}\n\n{user_prompt}")] + image_parts

        for attempt in range(self.max_retries):
            try:
                response = self._client.models.generate_content(
                    model=self.model_id,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        max_output_tokens=self.max_tokens,
                        temperature=0.3,
                    ),
                )

                return response.text

            except Exception as e:
                error_str = str(e).lower()

                # Check for retryable errors (rate limits and transient auth errors)
                is_rate_limit = '429' in error_str or 'quota' in error_str or 'rate' in error_str or 'resource_exhausted' in error_str
                is_transient_auth = '400' in error_str and ('api key' in error_str or 'api_key' in error_str)

                if (is_rate_limit or is_transient_auth) and attempt < self.max_retries - 1:
                    wait_time = self._parse_retry_delay(str(e))
                    if wait_time is None:
                        wait_time = (2 ** attempt) * 10
                    wait_time = min(wait_time + 2, 120)
                    error_type = "Rate limited" if is_rate_limit else "Transient API error"
                    print(f"[Gemini] {error_type}. Waiting {wait_time:.1f}s before retry {attempt + 2}/{self.max_retries}...")
                    time.sleep(wait_time)
                else:
                    raise

        raise Exception(f"Failed after {self.max_retries} retries")

    def _invoke_sync_old(
        self,
        system_prompt: str,
        user_prompt: str,
        image_parts: List[Any],
    ) -> str:
        """Synchronous invoke using old google.generativeai package."""
        import re

        # Combine system prompt with user prompt
        full_prompt = f"{system_prompt}\n\n{user_prompt}"
        content = [full_prompt] + image_parts

        for attempt in range(self.max_retries):
            try:
                response = self._model.generate_content(
                    content,
                    generation_config=genai_old.types.GenerationConfig(
                        max_output_tokens=self.max_tokens,
                        temperature=0.3,
                    ),
                    safety_settings={
                        HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
                        HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
                        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
                        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
                    }
                )

                return response.text

            except Exception as e:
                error_str = str(e).lower()

                # Check for retryable errors (rate limits and transient auth errors)
                is_rate_limit = '429' in error_str or 'quota' in error_str or 'rate' in error_str or 'resource_exhausted' in error_str
                is_transient_auth = '400' in error_str and ('api key' in error_str or 'api_key' in error_str)

                if (is_rate_limit or is_transient_auth) and attempt < self.max_retries - 1:
                    wait_time = self._parse_retry_delay(str(e))
                    if wait_time is None:
                        wait_time = (2 ** attempt) * 10
                    wait_time = min(wait_time + 2, 120)
                    error_type = "Rate limited" if is_rate_limit else "Transient API error"
                    print(f"[Gemini] {error_type}. Waiting {wait_time:.1f}s before retry {attempt + 2}/{self.max_retries}...")
                    time.sleep(wait_time)
                else:
                    raise

        raise Exception(f"Failed after {self.max_retries} retries")

    def _parse_retry_delay(self, error_message: str) -> Optional[float]:
        """Parse retry delay from Gemini error message.

        Args:
            error_message: The error message string

        Returns:
            Retry delay in seconds, or None if not found
        """
        import re

        # Try to find "retry in X.XXs" or "retry in Xs" pattern
        match = re.search(r'retry in (\d+\.?\d*)\s*s', error_message.lower())
        if match:
            return float(match.group(1))

        # Try to find "retry_delay { seconds: X }" pattern
        match = re.search(r'retry_delay\s*\{\s*seconds:\s*(\d+)', error_message)
        if match:
            return float(match.group(1))

        return None

    async def invoke_with_images(
        self,
        system_prompt: str,
        user_prompt: str,
        images: List[Dict[str, Any]],
    ) -> str:
        """Invoke Gemini with images.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt
            images: List of image content blocks

        Returns:
            Response text
        """
        loop = asyncio.get_event_loop()

        if USE_OLD_PACKAGE:
            image_parts = self._create_image_parts_old(images)
            return await loop.run_in_executor(
                self._executor,
                self._invoke_sync_old,
                system_prompt,
                user_prompt,
                image_parts,
            )
        else:
            image_parts = self._create_image_parts_new(images)
            return await loop.run_in_executor(
                self._executor,
                self._invoke_sync_new,
                system_prompt,
                user_prompt,
                image_parts,
            )

    def close(self):
        """Cleanup resources."""
        self._executor.shutdown(wait=False)

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        self.close()
