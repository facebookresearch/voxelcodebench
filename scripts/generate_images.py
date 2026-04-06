# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

import sys
import os
import time
import asyncio
import json
import argparse
import glob
import subprocess
import signal
from pathlib import Path

# Add scripts directory to path for imports
scripts_dir = Path(__file__).parent.absolute()
sys.path.insert(0, str(scripts_dir))

from config_loader import get_config
from runner import run_single_test_async, execute_test_code
from websocket_client import AsyncWebSocketClient
from VoxelCodeBench_Sampling import clean_level, execute_with_subprocess

# Load configuration
config = get_config()

def parse_args():
    parser = argparse.ArgumentParser(description='Generate images from code files')
    parser.add_argument('--scripts-dir', required=False, help='Path to scripts directory (optional, uses config if not provided)')
    parser.add_argument('--model-id', required=False, help='Model ID (optional, uses config if not provided)')
    parser.add_argument('--generated-code-dir', required=True, help='Path to generated code directory')
    parser.add_argument('--file-list-path', required=False, default='', help='Path to file list (optional, if empty reads all .py files from generated-code-dir)')
    parser.add_argument('--gpu-id', type=int, required=True, help='GPU ID')
    parser.add_argument('--port', type=int, required=True, help='GPU ID')
    parser.add_argument('--screenshot-dir', required=True, help='Path to screenshot directory')
    return parser.parse_args()


args = parse_args()

# Use config values with command-line overrides
# MODEL_ID = args.model_id or config.get('model.model_id')
SCRIPTS_DIR = args.scripts_dir or str(scripts_dir)

# Configuration from arguments
GENERATED_CODE_DIR = Path(args.generated_code_dir)
FILE_LIST_PATH = args.file_list_path
GPU_ID = args.gpu_id
SCREENSHOT_DIR = args.screenshot_dir
CSB_DB_PATH = f"{SCREENSHOT_DIR}/sampling_results_gpu_{GPU_ID:02d}.json"

# Get execution timing from config
POST_EXECUTION_WAIT = config.get('execution.post_execution_wait', 3)
POST_SCREENSHOT_WAIT = config.get('execution.post_screenshot_wait', 3)
POST_CLEAN_WAIT = config.get('execution.post_clean_wait', 3)
WEBSOCKET_PORT = args.port

# Sila process management configuration
MAX_WEBSOCKET_RETRIES = 10
SILA_DIR = os.environ.get('SILA_DIR', '/home/ubuntu/Linux')
PIXELSTREAMING_BASE_PORT = 8555
SILA_INIT_WAIT = 120  # seconds to wait for Sila to initialize

# Global variable to track Sila process
sila_process = None


def kill_sila_process():
    """Kill any existing Sila process on the current WebSocket port."""
    global sila_process

    print(f"[Sila] Attempting to kill Sila process...")

    # Kill tracked process if exists
    if sila_process is not None:
        try:
            os.kill(sila_process.pid, signal.SIGKILL)
            sila_process.wait(timeout=10)
            print(f"[Sila] Killed tracked Sila process (PID: {sila_process.pid})")
        except Exception as e:
            print(f"[Sila] Error killing tracked process: {e}")
        sila_process = None

    # Also kill any process using the WebSocket port
    try:
        result = subprocess.run(
            f"lsof -ti :{WEBSOCKET_PORT} | xargs -r kill -9",
            shell=True,
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print(f"[Sila] Killed processes on port {WEBSOCKET_PORT}")
    except Exception as e:
        print(f"[Sila] Error killing processes on port: {e}")

    # Give system time to release resources
    time.sleep(5)


def start_sila_process():
    """Start a new Sila process for the current GPU."""
    global sila_process

    pixelstreaming_port = PIXELSTREAMING_BASE_PORT + GPU_ID

    print(f"[Sila] Starting new Sila process...")
    print(f"[Sila] GPU: {GPU_ID}, WebSocket port: {WEBSOCKET_PORT}, PixelStreaming port: {pixelstreaming_port}")

    sila_cmd = [
        f"{SILA_DIR}/Sila.sh",
        "-AudioMixer",
        f"-PixelStreamingIP=127.0.0.1",
        f"-PixelStreamingPort={pixelstreaming_port}",
        f"-graphicsadapter={GPU_ID}",
        "-NoScreenMessages",
        "-RenderOffScreen",
        "-nosound",
        f"-WebSocketPort={WEBSOCKET_PORT}"
    ]

    try:
        sila_process = subprocess.Popen(
            sila_cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print(f"[Sila] Started Sila process (PID: {sila_process.pid})")
        print(f"[Sila] Waiting {SILA_INIT_WAIT} seconds for initialization...")
        time.sleep(SILA_INIT_WAIT)
        print(f"[Sila] Initialization wait complete")
        return True
    except Exception as e:
        print(f"[Sila] Failed to start Sila: {e}")
        return False


def restart_sila():
    """Kill and restart the Sila process."""
    print(f"\n{'='*60}")
    print(f"[Sila] RESTARTING SILA PROCESS")
    print(f"{'='*60}")
    kill_sila_process()
    return start_sila_process()


def needs_sila_restart(test_result) -> bool:
    """Check if the test result indicates Sila needs to be restarted."""
    if not hasattr(test_result, 'data') or not test_result.data:
        return False

    exception_type = test_result.data.get("exception_type", "")
    # Only restart on connection closed or no websocket - timeout doesn't require restart
    return exception_type in ("connection_closed", "no_websocket", "no_response")


def should_skip_file(test_result) -> bool:
    """Check if the test result indicates we should skip to the next file."""
    if not hasattr(test_result, 'data') or not test_result.data:
        return False

    exception_type = test_result.data.get("exception_type", "")
    # Skip file on timeout or connection issues
    return exception_type in ("timeout", "connection_closed", "no_websocket", "no_response")


class SilaRestartNeeded(Exception):
    """Exception raised when Sila needs to be restarted due to connection issues."""
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"Sila restart needed: {reason}")


class SkipToNextFile(Exception):
    """Exception raised when we should skip to the next file (e.g., timeout)."""
    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(f"Skipping file: {reason}")

MODEL_ID = os.path.basename(os.path.normpath(GENERATED_CODE_DIR))

# Read file list or discover Python files from directory
if FILE_LIST_PATH and os.path.exists(FILE_LIST_PATH):
    # Read from file list
    with open(FILE_LIST_PATH, 'r') as f:
        py_files = [line.strip() for line in f if line.strip()]
    print(f"[INFO] Loaded {len(py_files)} files from file list: {FILE_LIST_PATH}")
else:
    # Discover all .py files in the generated code directory
    if not GENERATED_CODE_DIR.exists():
        print(f"[ERROR] Generated code directory does not exist: {GENERATED_CODE_DIR}")
        sys.exit(1)

    py_files = sorted([f.name for f in GENERATED_CODE_DIR.glob("*.py")])

    if not py_files:
        print(f"[ERROR] No Python files found in: {GENERATED_CODE_DIR}")
        sys.exit(1)

    print(f"[INFO] Discovered {len(py_files)} Python files in: {GENERATED_CODE_DIR}")

print(f"GPU {GPU_ID}: Processing {len(py_files)} files")
print(f"Model ID: {MODEL_ID}")
print(f"WebSocket Port: {WEBSOCKET_PORT}")
print("")

# Track results for CSB database
results_database = []

successful = 0
failed = 0
start_time = time.time()

# Read the code to execute
with open("scripts/test_reload_current_level.py", 'r') as f:
    reload_code_content = f.read()

async def process_files():
    global successful, failed
    # Create WebSocket client for exception detection
    # uri = f"ws://localhost:{WEBSOCKET_PORT}"
    # ws_client = AsyncWebSocketClient(uri=uri, timeout=None)

    for i, filename in enumerate(py_files):
        print(i, filename)
        task_id = filename.replace(".py", "")
        py_file_path = GENERATED_CODE_DIR / filename
        screenshot_path = f"{SCREENSHOT_DIR}/{task_id}"

        print(f"\n[{i+1}/{len(py_files)}] Processing: {filename}")
        print(f"Task ID: {task_id}")

        # Initialize result entry
        result_entry = {
            "task_id": task_id,
            "filename": filename,
            "screenshot_path": screenshot_path,
            "has_exception": False,
            "exception_type": "none",
            "exception_info": "",
            "status": "pending"
        }

        # Create WebSocket client for exception detection
        # uri = f"ws://localhost:{WEBSOCKET_PORT}"
        # ws_client = AsyncWebSocketClient(uri=uri, timeout=None)
        # Connect to WebSocket
        # if not await ws_client.connect():
        #    print(f"⚠️  Failed to connect to WebSocket on port {WEBSOCKET_PORT}")

        try:
            # Execute the code file and capture result
            print(f"Executing: {py_file_path}")
            py_file_resolved = py_file_path.resolve()

            # Read the code to execute
            with open(py_file_resolved, 'r') as f:
                code_content = f.read()
            time.sleep(2)

            # Create WebSocket client for exception detection
            uri = f"ws://localhost:{WEBSOCKET_PORT}"
            ws_client = AsyncWebSocketClient(uri=uri, timeout=60)

            # Try to connect with limited retries
            retry_count = 0
            connected = False
            while not connected:
                if await ws_client.connect():
                    connected = True
                    break

                retry_count += 1
                print(f"⚠️  Failed to connect to WebSocket on port {WEBSOCKET_PORT} (attempt {retry_count}/{MAX_WEBSOCKET_RETRIES})")

                if retry_count >= MAX_WEBSOCKET_RETRIES:
                    print(f"❌ Max retries ({MAX_WEBSOCKET_RETRIES}) exceeded. Sila appears stuck.")
                    print(f"⏭️  Skipping file {filename} and restarting Sila...")

                    # Mark this file as failed due to Sila timeout
                    result_entry["has_exception"] = True
                    result_entry["exception_type"] = "sila_timeout"
                    result_entry["exception_info"] = f"WebSocket connection failed after {MAX_WEBSOCKET_RETRIES} retries. Sila process restarted."
                    result_entry["status"] = "failed"
                    failed += 1
                    results_database.append(result_entry)

                    # Restart Sila process
                    restart_sila()

                    # Reset retry counter for next file
                    retry_count = 0

                    # Skip to next file using continue on the outer loop
                    break

                print("Retrying...")
                time.sleep(5)

            # If we broke out due to max retries, skip to next file
            if not connected:
                continue

            # Execute using execute_test_code to get exception information
            test_result = await execute_test_code(code_content, ws_client, is_save=False)
            # test_result = await execute_with_subprocess(code_content)

            # Check if Sila needs restart due to connection issues
            if needs_sila_restart(test_result):
                exception_type = test_result.data.get("exception_type", "unknown")
                raise SilaRestartNeeded(f"Code execution {exception_type}")

            # Check if we should skip this file due to timeout
            elif should_skip_file(test_result):
                exception_type = test_result.data.get("exception_type", "unknown")
                raise SkipToNextFile(f"Code execution {exception_type}")

            # Extract exception information from result
            if hasattr(test_result, 'data') and test_result.data:
                result_entry["has_exception"] = test_result.data.get("has_exception", False)
                result_entry["exception_type"] = test_result.data.get("exception_type", "none")
                result_entry["exception_info"] = test_result.data.get("exception_info", "")

            # Wait for execution to complete
            time.sleep(POST_EXECUTION_WAIT)

            # Load JSON parameters from config or default path
            params_file = config.get('camera_params.params_file', 'params.jsonl')
            params_path = os.path.join(config.repo_root, params_file)

            # Fallback to hardcoded path if config path doesn't exist
            if not os.path.exists(params_path):
                params_path = os.path.join(str(scripts_dir.parent), 'params.jsonl')

            if not os.path.exists(params_path):
                print(f"ERROR: Parameters not found: {params_path}")
                sys.exit(1)

            with open(params_path, 'r', encoding='utf-8') as f:
                params_list = json.load(f)

            # Process each camera position
            for j, params in enumerate(params_list):

                # Move camera around:
                camera_code_path = os.path.join(SCRIPTS_DIR, "move_camera.py")
                with open(camera_code_path, 'r') as f:
                    code_camera = f.read()

                code_camera = code_camera.replace("{target_x}",str(params["target_x"]))
                code_camera = code_camera.replace("{target_y}",str(params["target_y"]))
                code_camera = code_camera.replace("{target_z}",str(params["target_z"]))
                code_camera = code_camera.replace("{orbit_distance}",str(params["orbit_distance"]))
                code_camera = code_camera.replace("{orbit_angle}",str(params["orbit_angle"]))
                code_camera = code_camera.replace("{elevation_angle}",str(params["elevation_angle"]))

                # Move camera
                # print(f"Moving camera for {task_id} and {code_camera}...")
                #await execute_with_subprocess(code_camera, WEBSOCKET_PORT)
                test_result = await execute_test_code(code_camera, ws_client, is_save=False)

                # Check if Sila needs restart due to connection issues
                if needs_sila_restart(test_result):
                    exception_type = test_result.data.get("exception_type", "unknown")
                    raise SilaRestartNeeded(f"Camera move {exception_type}")
                elif should_skip_file(test_result):
                    exception_type = test_result.data.get("exception_type", "unknown")
                    raise SkipToNextFile(f"Camera move {exception_type}")

                # Wait between executions
                time.sleep(POST_SCREENSHOT_WAIT)

                # Take screenshot
                print(f"Taking screenshot for {task_id}...")
                tmp_path = screenshot_path + "_" + params["name"] + ".png"
                screenshot_code = f'''import time;import unreal_runtime as ur;path = ur.TakeScreenshot("{tmp_path}");print(f"Screenshot saved at: {{path}}")'''
                # await execute_with_subprocess(screenshot_code, WEBSOCKET_PORT)
                test_result = await execute_test_code(screenshot_code, ws_client, is_save=False)

                # Check if Sila needs restart due to connection issues
                if needs_sila_restart(test_result):
                    exception_type = test_result.data.get("exception_type", "unknown")
                    raise SilaRestartNeeded(f"Screenshot {exception_type}")
                elif should_skip_file(test_result):
                    exception_type = test_result.data.get("exception_type", "unknown")
                    raise SkipToNextFile(f"Screenshot {exception_type}")

                # Wait between executions
                time.sleep(POST_SCREENSHOT_WAIT)

            # Clean the level
            print(f"Cleaning level...")
            # await clean_level(WEBSOCKET_PORT)
            test_result = await execute_test_code(reload_code_content, ws_client, is_save=False)

            # Check if Sila needs restart due to connection issues
            if needs_sila_restart(test_result):
                exception_type = test_result.data.get("exception_type", "unknown")
                raise SilaRestartNeeded(f"Level reload {exception_type}")
            elif should_skip_file(test_result):
                exception_type = test_result.data.get("exception_type", "unknown")
                raise SkipToNextFile(f"Level reload {exception_type}")

            time.sleep(POST_CLEAN_WAIT)

            # Update status
            if result_entry["has_exception"]:
                result_entry["status"] = "completed_with_exception"
                failed += 1
                print(f"[⚠️] Task {task_id} completed with exception: {result_entry['exception_type']}")
            else:
                result_entry["status"] = "completed_successfully"
                successful += 1
                print(f"[✅] Task {task_id} completed successfully")

        except SilaRestartNeeded as e:
            # Sila connection issue - restart and skip to next file
            print(f"[❌] Task {task_id} failed: {e.reason}")
            result_entry["has_exception"] = True
            result_entry["exception_type"] = "sila_connection_lost"
            result_entry["exception_info"] = str(e)
            result_entry["status"] = "failed"
            failed += 1
            results_database.append(result_entry)

            # Close WebSocket before restart
            if 'ws_client' in locals() and ws_client is not None:
                try:
                    await ws_client.close()
                except Exception:
                    pass

            # Restart Sila process
            restart_sila()

            # Continue to next file (skip the finally block's normal flow)
            continue

        except SkipToNextFile as e:
            # Timeout - just skip to next file without restarting Sila
            print(f"[⏭️] Task {task_id} skipped: {e.reason}")
            result_entry["has_exception"] = True
            result_entry["exception_type"] = "timeout"
            result_entry["exception_info"] = str(e)
            result_entry["status"] = "skipped"
            failed += 1
            results_database.append(result_entry)

            # Continue to next file
            continue

        except Exception as e:
            result_entry["has_exception"] = True
            result_entry["exception_type"] = "processing_error"
            result_entry["exception_info"] = str(e)
            result_entry["status"] = "failed"
            failed += 1
            print(f"[❌] Task {task_id} failed with error: {e}")

        finally:
            # Close WebSocket connection if it was created
            if 'ws_client' in locals() and ws_client is not None:
                try:
                    await ws_client.close()
                except Exception:
                    pass

        # Add to database (only if not already added by exception handlers)
        if result_entry not in results_database:
            results_database.append(result_entry)

# Run the async processing
asyncio.run(process_files())

elapsed_time = time.time() - start_time

# Save CSB database
print(f"\n💾 Saving results database to: {CSB_DB_PATH}")
try:
    os.makedirs(os.path.dirname(CSB_DB_PATH), exist_ok=True)
    with open(CSB_DB_PATH, 'w') as f:
        json.dump({
            "gpu_id": GPU_ID,
            "model_id": MODEL_ID,
            "total_files": len(py_files),
            "successful": successful,
            "failed": failed,
            "elapsed_time": elapsed_time,
            "results": results_database
        }, f, indent=2)
    print(f"✅ Database saved successfully")
except Exception as e:
    print(f"❌ Failed to save database: {e}")

print(f"\n{'='*60}")
print(f"GPU {GPU_ID} SUMMARY:")
print(f"Completed in {elapsed_time:.2f} seconds ({elapsed_time/3600:.2f} hours)")
print(f"Successful: {successful}/{len(py_files)}")
print(f"Failed (with exceptions): {failed}/{len(py_files)}")
print(f"Results database: {CSB_DB_PATH}")
print(f"{'='*60}\n")

# Cleanup: Kill any Sila process we may have started
if sila_process is not None:
    print("[Sila] Cleaning up Sila process started by this script...")
    kill_sila_process()
