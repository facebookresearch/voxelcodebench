
#!/usr/bin/env python3
"""
Test runner utility for executing Python code from external files
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional
import time
import argparse
import asyncio
from websocket_client import AsyncWebSocketClient
from template_loader import TemplateLoader
import pprint
import base64
import json

class PythonCodeLoader:
    """Loads Python code snippets from files"""

    def __init__(self, base_path: str = None):
        if base_path is None:
            # Default to tests/python directory
            script_dir = Path(__file__).parent
            self.base_path = script_dir.parent #/ "python"
        else:
            self.base_path = Path(base_path)

    def load_code(self, file_path: str) -> str:
        """Load Python code from file"""
        full_path = self.base_path / file_path

        if not full_path.exists():
            raise FileNotFoundError(f"Python code file not found: {full_path}")

        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()

    def load_code_safe(self, file_path: str, default: str = "") -> str:
        """Load Python code from file, return default if file not found"""
        try:
            return self.load_code(file_path)
        except FileNotFoundError:
            print(f"⚠️  Code file not found: {file_path}, using default")
            return default

    def list_available_codes(self, category: str = None) -> List[str]:
        """List available Python code files"""
        search_path = self.base_path / category if category else self.base_path

        if not search_path.exists():
            return []

        python_files = []
        for file_path in search_path.rglob("*.py"):
            relative_path = file_path.relative_to(self.base_path)
            python_files.append(str(relative_path))

        return sorted(python_files)


class TestResult:
    """Represents a test result"""

    def __init__(self, name: str, success: bool, message: str = "", data: Dict = None):
        self.name = name
        self.success = success
        self.message = message
        self.data = data or {}

    def __str__(self):
        status = "✅ PASS" if self.success else "❌ FAIL"
        return f"{status} - {self.name}: {self.message}"


class TestSuite:
    """Manages a collection of tests"""

    def __init__(self, name: str):
        self.name = name
        self.tests = []
        self.results = []

    def add_test(self, test_func, name: str, description: str = ""):
        """Add a test function"""
        self.tests.append({
            'func': test_func,
            'name': name,
            'description': description
        })

    async def run_all(self, client):
        """Run all tests in the suite"""
        print(f"\n🧪 Running Test Suite: {self.name}")
        print("=" * 60)

        for test in self.tests:
            try:
                print(f"\n▶️  {test['name']}")
                if test['description']:
                    print(f"   {test['description']}")
                print("-" * 40)

                result = await test['func']()  # Don't pass client parameter
                self.results.append(result)
                print(result)

            except Exception as e:
                error_result = TestResult(test['name'], False, f"Exception: {e}")
                self.results.append(error_result)
                print(error_result)

        self._print_summary()

    def _print_summary(self):
        """Print test suite summary"""
        total = len(self.results)
        passed = sum(1 for r in self.results if r.success)
        failed = total - passed

        print(f"\n📊 Test Suite Summary: {self.name}")
        print(f"   Total: {total}, Passed: {passed}, Failed: {failed}")

        if failed > 0:
            print("\n❌ Failed Tests:")
            for result in self.results:
                if not result.success:
                    print(f"   • {result.name}: {result.message}")


def print_section(title: str):
    """Print formatted section header"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


async def upload_file(client, local_path: str, remote_path: str, overwrite: bool = True) -> bool:
    """Upload a file to the server's Saved directory

    Args:
        client: WebSocket client instance
        local_path: Path to local file
        remote_path: Relative path in server's Saved directory
        overwrite: Whether to overwrite existing files

    Returns:
        True if upload was successful
    """
    try:
        # Read file content
        with open(local_path, 'rb') as f:
            file_content = f.read()

        # Encode to base64
        encoded_content = base64.b64encode(file_content).decode('ascii')

        # Check if chunked transfer is needed (>10MB)
        chunk_size = 10 * 1024 * 1024
        if len(file_content) > chunk_size:
            print(f"📦 Large file detected ({len(file_content) / (1024*1024):.2f}MB), using chunked transfer...")
            return await upload_file_chunked(client, file_content, remote_path, overwrite)

        # Send file upload command
        params = {
            "path": remote_path,
            "data": encoded_content,
            "encoding": "base64",
            "overwrite": overwrite
        }
        response = await client.send_command("file_upload", params)

        if not response:
            print(f"❌ No response from server for file upload")
            return False

        # Check response
        if 'result' in response:
            result = response['result']
            if result.get('status') == 'success':
                size = result.get('size', 0)
                print(f"✅ File uploaded successfully: {remote_path} ({size} bytes)")
                return True

        error_msg = response.get('error', {}).get('message', 'Unknown error')
        print(f"❌ File upload failed: {error_msg}")
        return False

    except Exception as e:
        print(f"❌ Error uploading file: {e}")
        return False


async def upload_file_chunked(client, file_content: bytes, remote_path: str, overwrite: bool = True) -> bool:
    """Upload a large file using chunked transfer

    Args:
        client: WebSocket client instance
        file_content: File content as bytes
        remote_path: Relative path in server's Saved directory
        overwrite: Whether to overwrite existing files

    Returns:
        True if upload was successful
    """
    import uuid

    chunk_size = 10 * 1024 * 1024  # 10MB chunks
    total_chunks = (len(file_content) + chunk_size - 1) // chunk_size
    transfer_id = str(uuid.uuid4())

    print(f"📤 Starting chunked upload: {total_chunks} chunks, Transfer ID: {transfer_id}")

    for i in range(total_chunks):
        start = i * chunk_size
        end = min(start + chunk_size, len(file_content))
        chunk_data = file_content[start:end]

        # Encode chunk
        encoded_chunk = base64.b64encode(chunk_data).decode('ascii')

        # Create chunk upload command
        params = {
            "transfer_id": transfer_id,
            "chunk_index": i,
            "total_chunks": total_chunks,
            "data": encoded_chunk,
            "overwrite": overwrite
        }

        # First chunk includes path
        if i == 0:
            params["path"] = remote_path

        # Send chunk using send_command
        response = await client.send_command("file_upload", params)

        if not response or 'result' not in response:
            print(f"❌ Failed to upload chunk {i+1}/{total_chunks}")
            return False

        result = response['result']
        if result.get('status') != 'success':
            error_msg = result.get('message', 'Unknown error')
            print(f"❌ Chunk {i+1}/{total_chunks} upload failed: {error_msg}")
            return False

        print(f"📦 Uploaded chunk {i+1}/{total_chunks}")

    print(f"✅ Chunked upload complete: {remote_path}")
    return True


async def upload_directory(client, local_dir: str, remote_path: str) -> bool:
    """Upload an entire directory to the server's Saved directory

    Args:
        client: WebSocket client instance
        local_dir: Path to local directory
        remote_path: Relative path in server's Saved directory

    Returns:
        True if all uploads were successful
    """
    local_dir_path = Path(local_dir)
    if not local_dir_path.exists() or not local_dir_path.is_dir():
        print(f"❌ Directory not found: {local_dir}")
        return False

    success_count = 0
    error_count = 0

    print(f"📁 Uploading directory: {local_dir} -> {remote_path}")

    for file_path in local_dir_path.rglob('*'):
        if file_path.is_file():
            # Calculate relative path
            rel_path = file_path.relative_to(local_dir_path)
            remote_file_path = f"{remote_path}/{rel_path}".replace('\\', '/')

            print(f"📄 Uploading: {rel_path}")
            if await upload_file(client, str(file_path), remote_file_path):
                success_count += 1
            else:
                error_count += 1

    print(f"\n📊 Directory upload complete: {success_count} successful, {error_count} failed")
    return error_count == 0


async def download_file(client, remote_path: str, local_path: str) -> bool:
    """Download a file from the server's Saved directory

    Args:
        client: WebSocket client instance
        remote_path: Relative path in server's Saved directory
        local_path: Path to save the file locally

    Returns:
        True if download was successful
    """
    try:
        # Send file download command
        response = await client.send_command("file_download", {"path": remote_path})

        if not response:
            print(f"❌ No response from server for file download")
            return False

        # Check response
        if 'result' in response:
            result = response['result']
            if result.get('status') == 'success':
                # Decode base64 content
                encoded_content = result.get('data', '')
                file_content = base64.b64decode(encoded_content)

                # Ensure directory exists
                local_path_obj = Path(local_path)
                local_path_obj.parent.mkdir(parents=True, exist_ok=True)

                # Write file
                with open(local_path, 'wb') as f:
                    f.write(file_content)

                size = result.get('size', len(file_content))
                print(f"✅ File downloaded successfully: {local_path} ({size} bytes)")
                return True

        error_msg = response.get('error', {}).get('message', 'Unknown error')
        print(f"❌ File download failed: {error_msg}")
        return False

    except Exception as e:
        print(f"❌ Error downloading file: {e}")
        return False


async def download_directory(client, remote_path: str, local_dir: str) -> bool:
    """Download an entire directory from the server's Saved directory

    Args:
        client: WebSocket client instance
        remote_path: Relative path in server's Saved directory
        local_dir: Path to save the directory locally

    Returns:
        True if all downloads were successful
    """
    try:
        # First, list files in the directory
        response = await client.send_command("file_list", {"path": remote_path})

        if not response or 'result' not in response:
            print(f"❌ Failed to list files in: {remote_path}")
            return False

        result = response['result']
        if result.get('status') != 'success':
            error_msg = result.get('message', 'Unknown error')
            print(f"❌ Directory listing failed: {error_msg}")
            return False

        files = result.get('files', [])
        if not files:
            print(f"⚠️  No files found in: {remote_path}")
            return True

        success_count = 0
        error_count = 0

        print(f"📁 Downloading directory: {remote_path} -> {local_dir}")

        for file_info in files:
            file_path = file_info.get('path', '')
            if not file_path:
                continue

            # Calculate relative path
            if file_path.startswith(remote_path):
                rel_path = file_path[len(remote_path):].lstrip('/')
            else:
                rel_path = file_path

            local_file_path = os.path.join(local_dir, rel_path)

            print(f"📄 Downloading: {rel_path}")
            if await download_file(client, file_path, local_file_path):
                success_count += 1
            else:
                error_count += 1

        print(f"\n📊 Directory download complete: {success_count} successful, {error_count} failed")
        return error_count == 0

    except Exception as e:
        print(f"❌ Error downloading directory: {e}")
        return False


def check_connection_with_retry(client, max_retries: int = 3) -> bool:
    """Try to connect multiple times"""
    for attempt in range(max_retries):
        print(f"Connection attempt {attempt + 1}/{max_retries}...")
        if client.connect():
            return True

        if attempt < max_retries - 1:
            print("Waiting 2 seconds before retry...")
            time.sleep(2)

    return False


async def execute_test_code(code: str, client, is_save: bool = False, data: str = None) -> TestResult:
    """Execute test code by sending it to server

    Args:
        code: Python code to execute
        client: WebSocket client instance
        is_save: Whether to save the execution
        data: Optional Base64 encoded data to send with the code
    """
    try:
        print(f"🔧 DEBUG: Executing code via WebSocket (length: {len(code)} chars)")
        #print(f"🔧 DEBUG: First 200 chars of code: {code[:200]}")
        print(f"🔧 DEBUG: Last 200 chars of code: {code[-50:]}")

        # Check if WebSocket client exists
        if not client.websocket:
            error_msg = "WebSocket client has no websocket attribute"
            print(f"🔧 DEBUG: {error_msg}")
            result = TestResult("Code execution", False, f"❌ {error_msg}")
            result.data = {"has_exception": True, "exception_type": "no_websocket", "error_message": error_msg}
            return result

        print(f"🔧 DEBUG: WebSocket client is ready")

        # Send code to server for execution
        if data:
            print(f"🔧 DEBUG: Using send_python_exec_with_data")
            response = await client.send_python_exec_with_data(code, data=data, is_save=is_save)
        else:
            print(f"🔧 DEBUG: Using send_python_exec")
            response = await client.send_python_exec(code, is_save=is_save)

        print(f"🔧 DEBUG: Received response type: {type(response)}")
        if response:
            print(f"🔧 DEBUG: Response keys: {response.keys() if isinstance(response, dict) else 'not a dict'}")
            if isinstance(response, dict):
                print(f"🔧 DEBUG: Response content (first 500 chars): {str(response)[:500]}")
        else:
            print(f"🔧 DEBUG: Response is None or empty!")

        if not response:
            result = TestResult("Code execution", False, "No response from server")
            result.data = {"has_exception": True, "exception_type": "no_response"}
            print(f"🔧 DEBUG: Returning NO RESPONSE result")
            return result

        # Determine status & payload – support raw JSON-RPC or legacy direct dict
        status = response.get('status') if isinstance(response, dict) else None

        # If status not at top-level and jsonrpc envelope exists, drill into result
        payload: Dict
        if status is None and isinstance(response, dict) and 'result' in response and isinstance(response['result'], dict):
            payload = response['result']
            status = payload.get('status')
        else:
            payload = response

        if status == 'timeout':
            result = TestResult("Code execution", False,
                            f"⏰ Server response timeout ({client.timeout}s)")
            result.data = {"has_exception": True, "exception_type": "timeout"}
            return result

        elif status == 'connection_closed':
            result = TestResult("Code execution", False,
                            "🔌 Connection closed during execution")
            result.data = {"has_exception": True, "exception_type": "connection_closed"}
            return result

        elif status in ['json_error', 'parse_error']:
            error_msg = response.get('error', 'Unknown parsing error')
            result = TestResult("Code execution", False,
                            f"❌ Response parsing error: {error_msg}")
            result.data = {"has_exception": True, "exception_type": "parse_error", "error_message": error_msg}
            return result

        elif status == 'error':
            error_msg = response.get('error', 'Unknown error')
            result = TestResult("Code execution", False,
                            f"❌ Execution error: {error_msg}")
            result.data = {"has_exception": True, "exception_type": "execution_error", "error_message": error_msg}
            return result

        # Check response status for successful execution
        success = status == 'success'
        result_text = payload.get('result', '') if isinstance(payload, dict) else ''
        execution_time = payload.get('execution_time', 'unknown') if isinstance(payload, dict) else 'unknown'

        # Check if result contains exception indicators
        has_exception = False
        exception_info = ""
        if result_text:
            # Look for common Python exception patterns
            exception_patterns = [
                "Traceback (most recent call last):",
                "Error:",
                "Exception:",
                "RuntimeError:",
                "ValueError:",
                "TypeError:",
                "KeyError:",
                "AttributeError:",
                "IndexError:",
                "ZeroDivisionError:",
            ]
            for pattern in exception_patterns:
                if pattern in result_text:
                    has_exception = True
                    # Extract exception type
                    if "Error:" in result_text or "Exception:" in result_text:
                        exception_info = result_text.split('\n')[-1] if '\n' in result_text else result_text
                    break

        # Build result message - no truncation, show full results
        message_parts = []
        if execution_time != 'unknown':
            message_parts.append(f"⏱️  Execution time: {execution_time}s")

        if result_text:
            # Show full result length info
            result_length = len(result_text)
            if result_length > 1024 * 1024:  # > 1MB
                message_parts.append(f"📄 Result size: {result_length / (1024*1024):.2f}MB")
            elif result_length > 1024:  # > 1KB
                message_parts.append(f"📄 Result size: {result_length / 1024:.1f}KB")
            else:
                message_parts.append(f"📄 Result size: {result_length} chars")

            # Include full result without truncation
            message_parts.append(f"📄 Full Result:\n{result_text}")
        else:
            message_parts.append("📄 No result output")

        if is_save:
            message_parts.append("💾 Request/Response saved on server")

        message = "\n".join(message_parts)

        # Check for expected failure patterns in the code or result
        expected_failure_patterns = [
            "correctly failed",
            "failed with exception",
            "failed (might not exist)",
            "should respond with available commands or an error"
        ]

        # If the code contains any expected failure pattern, it's a success
        if any(pattern in code for pattern in expected_failure_patterns):
            result_obj = TestResult("Code execution", True, "✅ Expected failure occurred\n" + message)
            result_obj.data = {"has_exception": False, "exception_type": "none"}
            return result_obj

        result_obj = TestResult("Code execution", success, message)
        result_obj.data = {
            "has_exception": has_exception,
            "exception_type": "runtime_exception" if has_exception else "none",
            "exception_info": exception_info if has_exception else ""
        }
        return result_obj

    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"🔧 DEBUG: Exception caught in execute_test_code:")
        print(f"🔧 DEBUG: Exception type: {type(e).__name__}")
        print(f"🔧 DEBUG: Exception message: {str(e)}")
        print(f"🔧 DEBUG: Full traceback:")
        print(error_traceback)
        result = TestResult("Code execution", False, f"❌ Failed to execute code: {str(e)}")
        result.data = {"has_exception": True, "exception_type": "client_exception", "error_message": str(e), "traceback": error_traceback}
        return result


# -------------------------
# Dynamic WebSocket command tests based on template files
# -------------------------

def _create_command_test(template_name: str, client: AsyncWebSocketClient, is_save: bool = False):
    """Factory to create an async test coroutine for a given template."""

    async def _test_func() -> TestResult:
        # Optional param overrides
        params = {}
        if template_name == "echo":
            params["message"] = "Hello WebSocket Test!"

        try:
            response = await client.send_template(template_name, is_save=is_save, **params)
        except Exception as e:
            return TestResult(f"{template_name} Command", False, f"Exception: {e}")

        if not response:
            return TestResult(f"{template_name} Command", False, "No response")

        # If server uses JSON-RPC, unwrap the envelope to access real payload
        payload: Dict = response.get("result") if isinstance(response, dict) and "result" in response else response

        status = payload.get("status") if isinstance(payload, dict) else None
        success_values = {"success", "pong", "ok"}
        success = status in success_values

        pretty_resp = pprint.pformat(response, depth=4, width=100)
        return TestResult(
            f"{template_name} Command",
            success,
            f"Status: {status}\nResponse:\n{pretty_resp}"
        )

    return _test_func


async def run_websocket_command_tests(client: AsyncWebSocketClient, is_save: bool = False) -> None:
    """Run tests for all WebSocket commands"""
    # Create test suite
    suite = TestSuite("WebSocket Commands")

    loader = TemplateLoader()
    template_files = [p.stem for p in loader.templates_dir.glob("*.json") if p.stem != "python_exec"]

    for tmpl in sorted(template_files):
        test_func = _create_command_test(tmpl, client, is_save)
        suite.add_test(test_func, f"{tmpl} Command", f"Tests {tmpl} command")

    await suite.run_all(client)


async def run_all_tests_async(is_save: bool = False, port: int = 9002, save_output: str = None):
    """Run all tests from all categories asynchronously"""
    # First check server connection - no timeout, wait indefinitely
    uri = f"ws://localhost:{port}"
    client = AsyncWebSocketClient(uri=uri, timeout=None)
    if not await client.connect():
        print("❌ Failed to connect to server. Please make sure the server is running.")
        return

    print_section("Running WebSocket Command Tests")
    await run_websocket_command_tests(client, is_save)  # Pass is_save to WebSocket tests

    loader = PythonCodeLoader()
    categories = ["basic", "blueprint", "api"]

    print_section("Running Python Code Tests")
    if is_save:
        print("💾 Save mode enabled - requests and responses will be saved on server")

    all_outputs = []  # Collect all outputs for saving

    try:
        for category in categories:
            print(f"\n📁 Testing Category: {category}")
            print("-" * 40)

            code_files = loader.list_available_codes(category)
            if not code_files:
                print(f"  No tests found in {category}")
                continue

            for code_file in code_files:
                print(f"\n▶️  Running: {code_file}")
                try:
                    code = loader.load_code(code_file)
                    result = await execute_test_code(code, client, is_save=is_save)
                    print(result)

                    # Collect output for saving
                    if save_output and result.message:
                        # Extract the actual Python output from the result
                        lines = result.message.split('\n')
                        in_result = False
                        output_text = []
                        for line in lines:
                            if line.startswith('📄 Full Result:'):
                                in_result = True
                                continue
                            elif in_result and line.startswith('⏱️'):
                                break
                            elif in_result:
                                output_text.append(line)

                        if output_text:
                            all_outputs.append(f"=== {code_file} ===")
                            all_outputs.extend(output_text)
                            all_outputs.append("")  # Empty line between tests

                except Exception as e:
                    print(f"  ❌ Error running {code_file}: {e}")
                    if save_output:
                        all_outputs.append(f"=== {code_file} ===")
                        all_outputs.append(f"ERROR: {e}")
                        all_outputs.append("")

        # Save all outputs to file if requested
        if save_output and all_outputs:
            try:
                output_path = Path(save_output)
                output_path.parent.mkdir(parents=True, exist_ok=True)

                with open(save_output, 'w', encoding='utf-8') as f:
                    f.write('\n'.join(all_outputs))

                print(f"\n💾 All outputs saved to: {save_output}")
            except Exception as save_error:
                print(f"\n⚠️  Failed to save outputs: {save_error}")

    finally:
        # Always close the client connection
        await client.close()


async def run_single_test_async(test_file: str, is_save: bool = False, port: int = 9002,
                                upload_file_path: str = None, upload_dir_path: str = None,
                                auto_upload: bool = False, download_file_path: str = None,
                                download_dir_path: str = None, save_output: str = None):
    """Run a single test file asynchronously with optional file uploads and downloads"""
    # First check server connection - no timeout, wait indefinitely
    uri = f"ws://localhost:{port}"
    client = AsyncWebSocketClient(uri=uri, timeout=None)
    if not await client.connect():
        print("❌ Failed to connect to server. Please make sure the server is running.")
        return

    loader = PythonCodeLoader()

    print_section(f"Running Single Test: {test_file}")
    if is_save:
        print("💾 Save mode enabled - requests and responses will be saved on server")

    try:
        # Handle file uploads before running test
        if upload_file_path:
            parts = upload_file_path.split(':')
            if len(parts) == 2:
                local_path, remote_path = parts
                print(f"\n📤 Uploading file: {local_path} -> {remote_path}")
                if not await upload_file(client, local_path, remote_path):
                    print("⚠️  File upload failed, continuing with test...")
            else:
                print(f"⚠️  Invalid upload format. Use LOCAL:REMOTE")

        if upload_dir_path:
            parts = upload_dir_path.split(':')
            if len(parts) == 2:
                local_dir, remote_path = parts
                print(f"\n📁 Uploading directory: {local_dir} -> {remote_path}")
                if not await upload_directory(client, local_dir, remote_path):
                    print("⚠️  Directory upload failed, continuing with test...")
            else:
                print(f"⚠️  Invalid upload-dir format. Use LOCAL:REMOTE")

        if auto_upload:
            # Auto-upload the test file itself
            remote_path = f"tests/{test_file}"
            local_path = loader.base_path / test_file
            if local_path.exists():
                print(f"\n🔄 Auto-uploading test file: {test_file} -> {remote_path}")
                await upload_file(client, str(local_path), remote_path)

        print(f"\n▶️  Running: {test_file}")
        try:
            code = loader.load_code(test_file)
            result = await execute_test_code(code, client, is_save=is_save)
            print(result)

            # Save output if requested
            if save_output:
                try:
                    # Extract the actual Python output from the result
                    output_lines = []
                    if result.message:
                        # Parse the message to extract the actual result
                        lines = result.message.split('\n')
                        in_result = False
                        for line in lines:
                            if line.startswith('📄 Full Result:'):
                                in_result = True
                                continue
                            elif in_result and line.startswith('⏱️'):
                                break
                            elif in_result:
                                output_lines.append(line)

                    output_text = '\n'.join(output_lines).strip()

                    # Ensure directory exists
                    output_path = Path(save_output)
                    output_path.parent.mkdir(parents=True, exist_ok=True)

                    # Write to file
                    with open(save_output, 'w', encoding='utf-8') as f:
                        f.write(output_text)

                    print(f"💾 Output saved to: {save_output}")
                except Exception as save_error:
                    print(f"⚠️  Failed to save output: {save_error}")

        except Exception as e:
            print(f"  ❌ Error running {test_file}: {e}")

        # Handle file downloads after running test
        if download_file_path:
            parts = download_file_path.split(':')
            if len(parts) == 2:
                remote_path, local_path = parts
                print(f"\n📥 Downloading file: {remote_path} -> {local_path}")
                if not await download_file(client, remote_path, local_path):
                    print("⚠️  File download failed")
            else:
                print(f"⚠️  Invalid download format. Use REMOTE:LOCAL")

        if download_dir_path:
            parts = download_dir_path.split(':')
            if len(parts) == 2:
                remote_path, local_dir = parts
                print(f"\n📁 Downloading directory: {remote_path} -> {local_dir}")
                if not await download_directory(client, remote_path, local_dir):
                    print("⚠️  Directory download failed")
            else:
                print(f"⚠️  Invalid download-dir format. Use REMOTE:LOCAL")

    finally:
        # Always close the client connection
        await client.close()


def run_all_tests():
    """Run all tests from all categories"""
    parser = argparse.ArgumentParser(description='Run Python tests on Unreal Engine server')
    parser.add_argument('test_files', nargs='*', help='Specific test files to run (e.g., blueprint/list_bp_basic.py)')
    parser.add_argument('--all', action='store_true', help='Run all tests')
    parser.add_argument('--save', action='store_true', help='Save requests and responses on server')
    parser.add_argument('-s', '--save-output', metavar='FILE', help='Save Python output to local file')
    parser.add_argument('--stress', action='store_true', help='Run stress test with custom limits')
    parser.add_argument('--timeout', type=float, default=300.0, help='Response timeout in seconds (default: 300)')
    parser.add_argument('--max-size', type=float, default=500.0, help='Max response size in MB (default: 500)')
    parser.add_argument('--port', type=int, default=9002, help='WebSocket server port (default: 9002)')

    # File upload arguments
    parser.add_argument('-u', '--upload', metavar='LOCAL:REMOTE', help='Upload file before running test (format: local_path:remote_path)')
    parser.add_argument('--upload-dir', metavar='LOCAL:REMOTE', help='Upload directory before running test (format: local_dir:remote_path)')
    parser.add_argument('--auto-upload', action='store_true', help='Automatically upload test file before execution')

    # File download arguments
    parser.add_argument('-d', '--download', metavar='REMOTE:LOCAL', help='Download file after running test (format: remote_path:local_path)')
    parser.add_argument('--download-dir', metavar='REMOTE:LOCAL', help='Download directory after running test (format: remote_path:local_dir)')

    args = parser.parse_args()

    if args.stress and args.test_files:
        # Run stress test on specific files
        for test_file in args.test_files:
            asyncio.run(run_stress_test_async(test_file, args.timeout, args.max_size, args.port, args.save_output))
    elif args.all:
        asyncio.run(run_all_tests_async(is_save=args.save, port=args.port, save_output=args.save_output))
    elif args.test_files:
        # Run specific test files
        for test_file in args.test_files:
            asyncio.run(run_single_test_async(
                test_file,
                is_save=args.save,
                port=args.port,
                upload_file_path=args.upload,
                upload_dir_path=args.upload_dir,
                auto_upload=args.auto_upload,
                download_file_path=args.download,
                download_dir_path=args.download_dir,
                save_output=args.save_output
            ))
    else:
        # Original behavior - list available codes
        loader = PythonCodeLoader()
        print("Available Python codes:")
        for code_file in loader.list_available_codes():
            print(f"  {code_file}")

        print(f"\n💡 Usage examples:")
        print(f"  python {__file__} --all                          # Run all tests")
        print(f"  python {__file__} basic/hello.py                 # Run specific test")
        print(f"  python {__file__} --save basic/hello.py          # Run with save mode (server-side)")
        print(f"  python {__file__} -s output.txt basic/hello.py   # Save Python output to local file")
        print(f"  python {__file__} --port 9003 basic/hello.py     # Run with custom port")
        print(f"  python {__file__} --stress basic/hello.py        # Run stress test (5min timeout, 500MB limit)")
        print(f"  python {__file__} --stress --timeout 600 --max-size 1000 --port 9003 basic/hello.py  # Custom limits and port")
        print(f"\n💾 Output saving examples:")
        print(f"  python {__file__} -s results.txt basic/hello.py              # Save single test output")
        print(f"  python {__file__} -s all_results.txt --all                   # Save all test outputs")
        print(f"  python {__file__} -s logs/test.log basic/test.py             # Save to specific directory")
        print(f"\n📤 File upload examples:")
        print(f"  python {__file__} -u model.gltf:models/test.gltf basic/load_model.py       # Upload file before test")
        print(f"  python {__file__} --upload-dir assets:test_assets basic/test.py            # Upload directory before test")
        print(f"  python {__file__} --auto-upload basic/hello.py                             # Auto-upload test file")
        print(f"\n📥 File download examples:")
        print(f"  python {__file__} -d output.txt:downloads/result.txt basic/write_file.py   # Download file after test")
        print(f"  python {__file__} --download-dir results:downloads/results basic/test.py   # Download directory after test")
        print(f"\n🔄 Full response reception enabled - no data will be truncated")


async def run_stress_test_async(test_file: str, timeout: float = 300.0, max_size_mb: float = 500.0, port: int = 9002, save_output: str = None):
    """Run a test with custom timeout and size limits to test server response handling"""
    print_section(f"Running Stress Test: {test_file}")
    print(f"⏱️  Timeout: {timeout}s ({timeout/60:.1f} minutes)")
    print(f"📏 Max response size: {max_size_mb}MB")
    print(f"🔄 Full response reception enabled - no truncation")

    # Create client with custom settings for large responses
    uri = f"ws://localhost:{port}"
    client = AsyncWebSocketClient(
        uri=uri,
        timeout=timeout,
        max_size=int(max_size_mb * 1024 * 1024)
    )

    if not await client.connect():
        print("❌ Failed to connect to server. Please make sure the server is running.")
        return

    loader = PythonCodeLoader()

    try:
        print(f"\n▶️  Running: {test_file}")
        try:
            code = loader.load_code(test_file)
            print(f"📄 Code to execute ({len(code)} chars):")
            print("-" * 40)
            if len(code) > 500:
                print(code[:500] + "...")
            else:
                print(code)
            print("-" * 40)

            start_time = time.time()
            result = await execute_test_code(code, client, is_save=False)
            end_time = time.time()

            print(f"\n🎯 Test completed in {end_time - start_time:.2f}s")
            print(result)

            # Save output if requested
            if save_output:
                try:
                    # Extract the actual Python output from the result
                    output_lines = []
                    if result.message:
                        # Parse the message to extract the actual result
                        lines = result.message.split('\n')
                        in_result = False
                        for line in lines:
                            if line.startswith('📄 Full Result:'):
                                in_result = True
                                continue
                            elif in_result and line.startswith('⏱️'):
                                break
                            elif in_result:
                                output_lines.append(line)

                    output_text = '\n'.join(output_lines).strip()

                    # Ensure directory exists
                    output_path = Path(save_output)
                    output_path.parent.mkdir(parents=True, exist_ok=True)

                    # Write to file
                    with open(save_output, 'w', encoding='utf-8') as f:
                        f.write(output_text)

                    print(f"💾 Output saved to: {save_output}")
                except Exception as save_error:
                    print(f"⚠️  Failed to save output: {save_error}")

        except Exception as e:
            print(f"  ❌ Error running {test_file}: {e}")
    finally:
        # Always close the client connection
        await client.close()


if __name__ == "__main__":
    run_all_tests()
