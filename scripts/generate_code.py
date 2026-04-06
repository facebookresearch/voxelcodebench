# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import gradio as gr
import uvicorn
from pathlib import Path
import os
import boto3
from botocore.exceptions import ClientError
import json
import re
import subprocess
import tempfile
import os
import sys
import time
import asyncio
import argparse
from concurrent.futures import ThreadPoolExecutor
from replace_call_python import process_file, in_place_replace
from runner import run_single_test_async
from config_loader import get_config

# Load configuration
config = get_config()

# Google Gemini imports
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    print("[WARNING] google-generativeai not installed. Gemini models will not be available.")
    print("[WARNING] Install with: pip install google-generativeai")

# OpenAI imports
try:
    from openai import OpenAI, AzureOpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("[WARNING] openai not installed. OpenAI models will not be available.")
    print("[WARNING] Install with: pip install openai")

def read_repo_files(repo_path, max_chars=150000):
    code_context = ""
    for root, _, files in os.walk(repo_path):
        for file in files:
            if file.endswith((".py", ".js", ".ts", ".cpp", ".h", ".java")):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        content = f.read()
                        code_context += f"\n# File: {file_path}\n{content}\n"
                        if len(code_context) > max_chars:
                            return code_context[:max_chars] + "\n# ... truncated ..."
                except Exception as e:
                    print(f"Skipping {file_path}: {e}")
    return code_context

list_apis = ["api_voxelcodebench"]

# Configure the path to the API repository using config
# Priority: 1) VOXEL_API_PATH env var, 2) config file, 3) relative to script's parent dir
if 'VOXEL_API_PATH' in os.environ:
    repo_path = os.environ['VOXEL_API_PATH']
else:
    # Try to get from config
    repo_path = config.get_path('paths.api_path', absolute=True)

    if repo_path is None or not os.path.exists(repo_path):
        # Fallback: relative to script's parent dir
        script_dir = Path(__file__).parent.absolute()
        repo_root = script_dir.parent
        repo_path = str(repo_root / 'api' / 'api_voxelcodebench')

        # Fallback to current directory if the repo path doesn't exist
        if not os.path.exists(repo_path):
            repo_path = './api/api_voxelcodebench/'

print(f"[INFO] Loading API files from: {repo_path}")

# Check if path exists
if not os.path.exists(repo_path):
    print(f"[WARNING] API path does not exist: {repo_path}")
    print(f"[WARNING] The model will not have access to API documentation")
    repo_code = ""
else:
    repo_code = read_repo_files(repo_path)
    print(f"[INFO] Loaded {len(repo_code)} characters from API repository")

def iterate_prompts(json_file_path):
    """
    Iterate through each prompt in the JSON file.

    :param json_file_path: Path to the JSON file containing prompts
    :type json_file_path: str
    :return: Generator yielding each task dictionary
    :rtype: Generator[dict, None, None]
    """
    with open(json_file_path, 'r') as f:
        tasks = json.load(f)

    for task in tasks:
        yield task

app = FastAPI()

# Get the current directory where app.py is located
CURRENT_DIR = Path(__file__).parent.absolute()

# Load system prompt from config
SYSTEM_PROMPT = config.system_prompt

def extract_python_code(markdown_text):
    """
    Extract Python code from Claude's markdown output.

    Handles:
    - Code blocks with ```python
    - Code blocks with ```
    - Multiple code blocks (concatenates them)

    Args:
        markdown_text: String containing markdown output from Claude

    Returns:
        Extracted Python code as a string, or original text if no code blocks found
    """
    # Pattern to match code blocks with optional language specifier
    # Matches ```python\ncode\n``` or ```\ncode\n```
    pattern = r'```(?:python)?\n(.*?)```'

    matches = re.findall(pattern, markdown_text, re.DOTALL)

    if matches:
        # Concatenate all code blocks with newlines
        extracted_code = '\n\n'.join(matches)
        return extracted_code.strip()

    # If no code blocks found, return original text
    return markdown_text

# Configure your AI API
# openai.api_key = "your-api-key"
# Configure your AI API
def generate_code_bedrock_sync(prompt, task_id, model_id, output_dir, max_retries=5):
    """AWS Bedrock implementation"""
    input_length = len(repo_code)
    if input_length < 20000:
        max_tokens = 2048
    elif input_length < 80000:
        max_tokens = 4096
    else:
        max_tokens = 8192

    max_tokens = 8192
    aws_region = os.environ.get('AWS_REGION', 'us-west-2')
    bedrock = boto3.client(service_name="bedrock-runtime", region_name=aws_region)
    print(f"[INFO] [{task_id}] Input length: {input_length} chars | max_tokens set to {max_tokens}")
    OUTPUT_FILE = os.path.join(output_dir, task_id + ".py")
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    print(f"[INFO] [{task_id}] Starting generation...")
    print(f"[PROMPT] [{task_id}] {prompt}")

    body = json.dumps({
        "system": SYSTEM_PROMPT.strip(),
        "messages": [
            {
                "role": "user",
                "content": f"""
                Here are files from the repository:

                {repo_code}

                {prompt.strip()}
                """
            }
        ],
        "max_tokens": max_tokens,
        "anthropic_version": "bedrock-2023-05-31"
    })

    # Retry logic with exponential backoff
    for attempt in range(max_retries):
        try:
            print(f"[INFO] [{task_id}] Invoking Claude model via AWS Bedrock (attempt {attempt + 1}/{max_retries})...")
            # Use model ID directly if it starts with 'arn:', otherwise construct ARN if AWS_ACCOUNT_ID is set
            if model_id.startswith('arn:'):
                model_arn = model_id
            elif 'AWS_ACCOUNT_ID' in os.environ:
                aws_account_id = os.environ['AWS_ACCOUNT_ID']
                model_arn = f"arn:aws:bedrock:{aws_region}:{aws_account_id}:inference-profile/{model_id}"
            else:
                # Use model ID directly (works for cross-region inference profiles)
                model_arn = model_id

            response = bedrock.invoke_model(
                body=body,
                modelId=model_arn
            )

            result = json.loads(response["body"].read())
            output_text = result["content"][0]["text"]

            # Extract Python code from markdown output
            python_code = extract_python_code(output_text)
            python_code = in_place_replace(python_code)

            os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
            with open(OUTPUT_FILE, "w+", encoding="utf-8") as f:
                f.write(python_code)

            print(f"[✅] [{task_id}] Generated script saved to: {OUTPUT_FILE}")
            return python_code

        except ClientError as e:
            error_code = e.response['Error']['Code']

            if error_code == 'ThrottlingException':
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2
                    print(f"[⚠️] [{task_id}] Throttled. Waiting {wait_time}s before retry {attempt + 2}/{max_retries}...")
                    time.sleep(wait_time)
                else:
                    print(f"[❌] [{task_id}] Max retries reached. Throttling error persists.")
                    raise
            else:
                print(f"[❌] [{task_id}] API Error: {error_code} - {e}")
                raise
        except Exception as e:
            print(f"[❌] [{task_id}] Unexpected error: {str(e)}")
            raise

    raise Exception(f"Failed after {max_retries} retries")


def generate_code_gemini_sync(prompt, task_id, model_id, output_dir, api_key, max_retries=5):
    """Google Gemini implementation"""
    if not GEMINI_AVAILABLE:
        raise ImportError("google-generativeai is not installed. Install with: pip install google-generativeai")

    input_length = len(repo_code)
    if input_length < 20000:
        max_tokens = 2048
    elif input_length < 80000:
        max_tokens = 4096
    else:
        max_tokens = 8192

    max_tokens = 8192

    # Configure Gemini API
    genai.configure(api_key=api_key)

    print(f"[INFO] [{task_id}] Input length: {input_length} chars | max_tokens set to {max_tokens}")
    OUTPUT_FILE = os.path.join(output_dir, task_id + ".py")
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    print(f"[INFO] [{task_id}] Starting generation...")
    print(f"[PROMPT] [{task_id}] {prompt}")

    # Create the model with system instruction
    model = genai.GenerativeModel(
        model_name=model_id,
        system_instruction=SYSTEM_PROMPT.strip()
    )

    user_prompt = f"""
    Here are files from the repository:

    {repo_code}

    {prompt.strip()}
    """

    # Retry logic with exponential backoff
    for attempt in range(max_retries):
        try:
            print(f"[INFO] [{task_id}] Invoking Gemini model (attempt {attempt + 1}/{max_retries})...")

            response = model.generate_content(
                user_prompt,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=max_tokens,
                    temperature=1.0,
                )
            )

            output_text = response.text

            # Extract Python code from markdown output
            python_code = extract_python_code(output_text)
            python_code = in_place_replace(python_code)

            os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
            with open(OUTPUT_FILE, "w+", encoding="utf-8") as f:
                f.write(python_code)

            print(f"[✅] [{task_id}] Generated script saved to: {OUTPUT_FILE}")
            return python_code

        except Exception as e:
            error_str = str(e).lower()

            # Check for rate limiting errors
            if '429' in error_str or 'quota' in error_str or 'rate limit' in error_str or 'resource_exhausted' in error_str:
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2
                    print(f"[⚠️] [{task_id}] Rate limited. Waiting {wait_time}s before retry {attempt + 2}/{max_retries}...")
                    time.sleep(wait_time)
                else:
                    print(f"[❌] [{task_id}] Max retries reached. Rate limiting error persists.")
                    raise
            else:
                print(f"[❌] [{task_id}] API Error: {str(e)}")
                raise

    raise Exception(f"Failed after {max_retries} retries")


def generate_code_openai_sync(prompt, task_id, model_id, output_dir, api_key, max_retries=5):
    """OpenAI implementation"""
    if not OPENAI_AVAILABLE:
        raise ImportError("openai is not installed. Install with: pip install openai")

    input_length = len(repo_code)
    if input_length < 20000:
        max_tokens = 2048
    elif input_length < 80000:
        max_tokens = 4096
    else:
        max_tokens = 8192

    max_tokens = 8192

    # Configure OpenAI client
    client = AzureOpenAI(
        api_key=api_key,
        api_version="",
        azure_endpoint="",
    )

    print(f"[INFO] [{task_id}] Input length: {input_length} chars | max_tokens set to {max_tokens}")
    OUTPUT_FILE = os.path.join(output_dir, task_id + ".py")
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

    print(f"[INFO] [{task_id}] Starting generation...")
    print(f"[PROMPT] [{task_id}] {prompt}")

    user_prompt = f"""
    Here are files from the repository:

    {repo_code}

    {prompt.strip()}
    """

    # Retry logic with exponential backoff
    for attempt in range(max_retries):
        try:
            print(f"[INFO] [{task_id}] Invoking OpenAI model {model_id} (attempt {attempt + 1}/{max_retries})...")

            response = client.chat.completions.create(
                model=model_id,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT.strip()},
                    {"role": "user", "content": user_prompt}
                ],
            )

            output_text = response.choices[0].message.content

            # Extract Python code from markdown output
            python_code = extract_python_code(output_text)
            python_code = in_place_replace(python_code)

            os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
            with open(OUTPUT_FILE, "w+", encoding="utf-8") as f:
                f.write(python_code)

            print(f"[✅] [{task_id}] Generated script saved to: {OUTPUT_FILE}")
            return python_code

        except Exception as e:
            error_str = str(e).lower()

            # Check for rate limiting errors
            if '429' in error_str or 'rate' in error_str or 'quota' in error_str:
                if attempt < max_retries - 1:
                    wait_time = (2 ** attempt) * 2
                    print(f"[⚠️] [{task_id}] Rate limited. Waiting {wait_time}s before retry {attempt + 2}/{max_retries}...")
                    time.sleep(wait_time)
                else:
                    print(f"[❌] [{task_id}] Max retries reached. Rate limiting error persists.")
                    raise
            else:
                print(f"[❌] [{task_id}] API Error: {str(e)}")
                raise

    raise Exception(f"Failed after {max_retries} retries")


def generate_code_sync(prompt, task_id, model_id, output_dir, provider, gemini_api_key=None, openai_api_key=None, max_retries=5):
    """Synchronous version of generate_code that routes to the appropriate provider"""
    if provider == "bedrock":
        return generate_code_bedrock_sync(prompt, task_id, model_id, output_dir, max_retries)
    elif provider == "gemini":
        if not gemini_api_key:
            raise ValueError("Gemini API key is required for Gemini provider. Set GEMINI_API_KEY environment variable or use --gemini-api-key")
        return generate_code_gemini_sync(prompt, task_id, model_id, output_dir, gemini_api_key, max_retries)
    elif provider == "openai":
        if not openai_api_key:
            raise ValueError("OpenAI API key is required for OpenAI provider. Set OPENAI_API_KEY environment variable or use --openai-api-key")
        return generate_code_openai_sync(prompt, task_id, model_id, output_dir, openai_api_key, max_retries)
    else:
        raise ValueError(f"Unknown provider: {provider}")

async def generate_code(prompt, task_id, model_id, output_dir, executor, provider, gemini_api_key=None, openai_api_key=None):
    """Async wrapper for generate_code_sync"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(
        executor,
        generate_code_sync,
        prompt, task_id, model_id, output_dir, provider, gemini_api_key, openai_api_key
    )


async def run(model_id, output_dir, provider, task_file='voxelcodebench_final_tasks.json', gemini_api_key=None, openai_api_key=None, max_concurrent=2):
    """Run code generation for all tasks with concurrent API calls"""
    # Collect all tasks first
    tasks = list(iterate_prompts(task_file))

    print(f"[INFO] Total tasks to process: {len(tasks)}")
    print(f"[INFO] Max concurrent requests: {max_concurrent}")
    print(f"[INFO] Provider: {provider}")

    # Create thread pool executor for API calls
    executor = ThreadPoolExecutor(max_workers=max_concurrent)

    # Create a semaphore to limit concurrent executions
    semaphore = asyncio.Semaphore(max_concurrent)

    async def generate_with_semaphore(task):
        async with semaphore:
            task_id = task['id']
            prompt = task['prompt']
            category = task['category']
            try:
                code = await generate_code(prompt, task_id, model_id, output_dir, executor, provider, gemini_api_key, openai_api_key)
                return task_id, True, None
            except Exception as e:
                print(f"[❌] [{task_id}] Error: {str(e)}")
                return task_id, False, str(e)

    # Create all tasks
    generation_tasks = [generate_with_semaphore(task) for task in tasks]

    # Run all tasks concurrently
    print(f"\n[INFO] Starting parallel code generation...")
    start_time = time.time()
    results = await asyncio.gather(*generation_tasks)
    elapsed_time = time.time() - start_time

    # Shutdown executor
    executor.shutdown(wait=True)

    # Print summary
    successful = sum(1 for _, success, _ in results if success)
    failed = len(results) - successful

    print(f"\n{'='*60}")
    print(f"[SUMMARY] Completed in {elapsed_time:.2f} seconds")
    print(f"[SUMMARY] Successful: {successful}/{len(results)}")
    print(f"[SUMMARY] Failed: {failed}/{len(results)}")
    if failed > 0:
        print(f"\n[FAILED TASKS]")
        for task_id, success, error in results:
            if not success:
                print(f"  - {task_id}: {error}")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate code using LLM for VoxelCodeBench tasks')
    parser.add_argument(
        '--provider',
        type=str,
        choices=['bedrock', 'gemini', 'openai'],
        default='bedrock',
        help='LLM provider to use: bedrock (AWS Bedrock/Claude), gemini (Google Gemini), or openai (OpenAI)'
    )
    parser.add_argument(
        '--model-names',
        type=str,
        nargs='+',
        default=None,
        help='Model names/IDs to use for code generation (space-separated list). '
             'For bedrock: e.g., us.anthropic.claude-sonnet-4-5-20250929-v1:0. '
             'For gemini: e.g., gemini-pro-latest, gemini-3-pro-preview, gemini-2.5-pro. '
             'For openai: e.g., gpt-5, gpt-5-chat'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='codes',
        help='Output directory for generated code files (default: codes)'
    )
    parser.add_argument(
        '--max-concurrent',
        type=int,
        default=2,
        help='Maximum number of concurrent API requests (default: 2, recommended: 1-3 to avoid throttling)'
    )
    parser.add_argument(
        '--gemini-api-key',
        type=str,
        default=None,
        help='Google Gemini API key (can also be set via GEMINI_API_KEY environment variable)'
    )
    parser.add_argument(
        '--openai-api-key',
        type=str,
        default=None,
        help='OpenAI API key (can also be set via OPENAI_API_KEY environment variable)'
    )
    parser.add_argument(
        '--task-file',
        type=str,
        default='benchmarks/voxelcodebench_final_tasks.json',
        help='Path to the JSON file containing tasks (default: benchmarks/voxelcodebench_final_tasks.json)'
    )

    args = parser.parse_args()

    # Set default model names based on provider if not specified
    if args.model_names is None:
        if args.provider == 'bedrock':
            args.model_names = ["us.anthropic.claude-sonnet-4-5-20250929-v1:0"]
        elif args.provider == 'gemini':
            args.model_names = ["gemini-pro-latest"]
        elif args.provider == 'openai':
            args.model_names = ["gpt-5"]

    # Get API keys from environment if not provided
    gemini_api_key = args.gemini_api_key or os.environ.get('GEMINI_API_KEY')
    openai_api_key = args.openai_api_key or os.environ.get('OPENAI_API_KEY')

    # Validate provider requirements
    if args.provider == 'gemini':
        if not GEMINI_AVAILABLE:
            print("[ERROR] google-generativeai is not installed.")
            print("[ERROR] Install with: pip install google-generativeai")
            sys.exit(1)
        if not gemini_api_key:
            print("[ERROR] Gemini API key is required for Gemini provider.")
            print("[ERROR] Set GEMINI_API_KEY environment variable or use --gemini-api-key")
            sys.exit(1)
    elif args.provider == 'openai':
        if not OPENAI_AVAILABLE:
            print("[ERROR] openai is not installed.")
            print("[ERROR] Install with: pip install openai")
            sys.exit(1)
        if not openai_api_key:
            print("[ERROR] OpenAI API key is required for OpenAI provider.")
            print("[ERROR] Set OPENAI_API_KEY environment variable or use --openai-api-key")
            sys.exit(1)

    print(f"\n{'='*60}")
    print(f"Provider: {args.provider}")
    print(f"Model(s): {args.model_names}")
    print(f"Base output directory: {args.output_dir}")
    print(f"Max concurrent requests: {args.max_concurrent}")
    print(f"{'='*60}")

    for model_id in args.model_names:
        # Sanitize model name for use as directory name (replace invalid characters)
        sanitized_model_name = re.sub(r'[^\w\-.]', '_', model_id)
        model_output_dir = os.path.join(args.output_dir, sanitized_model_name)

        print(f"\n[INFO] Running with model: {model_id}")
        print(f"[INFO] Output directory: {model_output_dir}")

        os.makedirs(model_output_dir, exist_ok=True)
        asyncio.run(run(model_id, model_output_dir, args.provider, args.task_file, gemini_api_key, openai_api_key, args.max_concurrent))

    print(f"\n{'='*60}\n")
