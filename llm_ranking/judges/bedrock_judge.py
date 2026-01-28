"""AWS Bedrock vision judge for Claude models."""

import asyncio
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Any, Optional

try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

from .base import BaseJudge


class BedrockVisionJudge(BaseJudge):
    """Judge using Claude via AWS Bedrock with vision capabilities."""

    # Map friendly names to Bedrock model IDs
    MODEL_MAP = {
        "claude-sonnet-4": "us.anthropic.claude-sonnet-4-20250514-v1:0",
        "claude-sonnet-4-5": "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
        "claude-opus-4": "us.anthropic.claude-opus-4-20250514-v1:0",
        "claude-opus-4-5": "us.anthropic.claude-opus-4-5-20251101-v1:0",
    }

    def __init__(
        self,
        model_id: str = "claude-sonnet-4",
        region: Optional[str] = None,
        max_tokens: int = 8192,
        max_retries: int = 5,
    ):
        """Initialize Bedrock vision judge.

        Args:
            model_id: Model ID (friendly name or full Bedrock ID)
            region: AWS region
            max_tokens: Maximum response tokens
            max_retries: Maximum retry attempts
        """
        if not BOTO3_AVAILABLE:
            raise ImportError("boto3 is required for BedrockVisionJudge. Install with: pip install boto3")

        # Map friendly name to full model ID if needed
        full_model_id = self.MODEL_MAP.get(model_id, model_id)
        super().__init__(full_model_id, max_retries)

        self._friendly_name = model_id
        self.region = region or os.environ.get("AWS_REGION", "us-west-2")
        self.max_tokens = max_tokens

        # Create boto3 client
        self._client = boto3.client(
            service_name="bedrock-runtime",
            region_name=self.region,
        )

        # Thread pool for running sync boto3 calls
        self._executor = ThreadPoolExecutor(max_workers=5)

    @property
    def judge_name(self) -> str:
        """Return judge identifier."""
        return self._friendly_name

    def _get_model_arn(self) -> str:
        """Construct model ARN if needed."""
        if self.model_id.startswith("arn:"):
            return self.model_id

        # Check if AWS_ACCOUNT_ID is set for constructing inference profile ARN
        if "AWS_ACCOUNT_ID" in os.environ:
            aws_account_id = os.environ["AWS_ACCOUNT_ID"]
            return f"arn:aws:bedrock:{self.region}:{aws_account_id}:inference-profile/{self.model_id}"

        # Use model ID directly (works for cross-region inference profiles)
        return self.model_id

    def _invoke_sync(
        self,
        system_prompt: str,
        user_content: List[Dict[str, Any]],
    ) -> str:
        """Synchronous invoke for use in thread pool."""
        body = {
            "messages": [{"role": "user", "content": user_content}],
            "max_tokens": self.max_tokens,
            "anthropic_version": "bedrock-2023-05-31",
        }

        if system_prompt:
            body["system"] = system_prompt.strip()

        for attempt in range(self.max_retries):
            try:
                response = self._client.invoke_model(
                    body=json.dumps(body),
                    modelId=self._get_model_arn(),
                )
                result = json.loads(response["body"].read())
                return result["content"][0]["text"]

            except ClientError as e:
                error_code = e.response["Error"]["Code"]

                if error_code == "ThrottlingException" and attempt < self.max_retries - 1:
                    wait_time = (2 ** attempt) * 2
                    time.sleep(wait_time)
                else:
                    raise

        raise Exception(f"Failed after {self.max_retries} retries")

    async def invoke_with_images(
        self,
        system_prompt: str,
        user_prompt: str,
        images: List[Dict[str, Any]],
    ) -> str:
        """Invoke Claude with images.

        Args:
            system_prompt: System prompt
            user_prompt: User prompt
            images: List of image content blocks (already formatted for Anthropic API)

        Returns:
            Response text
        """
        # Build content array: text prompt + images
        user_content = [{"type": "text", "text": user_prompt}]

        # Add image content
        for img_block in images:
            if img_block.get("type") == "image":
                user_content.append({
                    "type": "image",
                    "source": img_block["source"]
                })
            elif img_block.get("type") == "text":
                user_content.append(img_block)

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            self._executor,
            self._invoke_sync,
            system_prompt,
            user_content,
        )

    def close(self):
        """Cleanup resources."""
        self._executor.shutdown(wait=False)

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        self.close()
