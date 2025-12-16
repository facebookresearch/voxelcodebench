from fastapi import FastAPI, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.websockets import WebSocketDisconnect
import gradio as gr
import uvicorn
from pathlib import Path
import os
import boto3
import json
import re
import subprocess
import tempfile
import sys
import time
import asyncio
from dotenv import load_dotenv

# Add parent directory to path to allow imports from tools/ and scripts/
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tools.replace_call_python import process_file, in_place_replace
from scripts.runner import run_single_test_async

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
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("[WARNING] openai not installed. OpenAI models will not be available.")
    print("[WARNING] Install with: pip install openai")

# Load environment variables
load_dotenv()

def clean_level():
    test_path = os.environ.get('TEST_RELOAD_LEVEL_PATH', './scripts/test_reload_current_level.py')
    asyncio.run(run_single_test_async(test_path))

def save_and_execute_code(code):
    """Save code to a temporary file and execute it"""
    output = {
        "status": "success",
        "stdout": "",
        "stderr": "",
        "returncode": 0
    }

    # try:
    # Create a temporary Python file
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix='.py',
        delete=False,
        encoding='utf-8'
    ) as tmp_file:
        tmp_file.write(code)
        tmp_file_path = tmp_file.name

    # Execute the script
    time.sleep(5)
    print(tmp_file_path)
    asyncio.run(run_single_test_async(tmp_file_path))
    return None

def execute_with_subprocess(code):
    """Execute code and format output"""
    save_and_execute_code(code)

app = FastAPI()

# Get the current directory where app.py is located
CURRENT_DIR = Path(__file__).parent.absolute()

SYSTEM_PROMPT = """
You are an expert software analyst specialized in Python and Unreal Engine integration.
You analyze code to learn how to use this voxelplugin python grammar to build new things,
including how to call basic shapes, advanced shapes and XML-based boolean operations on them.
Return only a complete Python script following the repository's conventions to implement
the goal described in the semantic prompt.
The floor is at z=0. You can spawn objects on the X axis between -800 to 800, same for the Y axis and the Z axis from 0 to 600. You can use the following materials that are accessible through the surface_type_array by the specifying the index key as index of the surface_type_array.
    {0: '<VST_MI_Gravel>', 1: '<VST_MI_MuddyLeaves>', 2: '<VST_MI_Wooden_Floor_2>', 3: '<VST_Gravel>', 4: '<VST_bark_19-2K>', 5: '<VST_gold-2K>', 6: '<VST_black_metal_3-2K>', 7: '<VST_metallic_blue-2K>', 8: '<VST_Grass_1>', 9: '<VST_Grass_2>', 10: '<VST_Grass_3>', 11: '<VST_ice_0002_2k_AuS5d3>', 12: '<VST_pavement_34-2K>', 13: '<VST_Stone_1>', 14: '<VST_Stone_2>', 15: '<VST_Stone_3>', 16: '<VST_Tile_Grey>', 17: '<VST_Tile_Red>', 18: '<VST_Tile_Green>', 19: '<VST_Wall_1>', 20: '<VST_Brick>', 21: '<VST_Wall_3>', 22: '<VST_Wooden_Floor_1>', 23: '<VST_Copper>', 24: '<VST_Blue>', 25: '<VST_White>', 26: '<VST_Sand>', 27: '<VST_Red>', 28: '<VST_Chartreuse>', 29: '<VST_Orange>', 30: '<VST_rose>', 31: '<VST_teal>', 32: '<VST_Black>', 33: '<VST_Glass>'}
test e.g be careful to spawn objects right above the floor
.....
"""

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

# ⭐ Mount static files with html=True to serve directory listings for debugging
app.mount("/static", StaticFiles(directory=str(CURRENT_DIR), html=True), name="static")

# Debug endpoint to see what files exist
@app.get("/debug-files")
async def debug_files():
    def get_file_tree(directory, prefix=""):
        tree = {}
        try:
            for item in sorted(directory.iterdir()):
                if item.name.startswith('.') or item.name == '__pycache__':
                    continue
                if item.is_file():
                    tree[prefix + item.name] = "file"
                elif item.is_dir():
                    tree[prefix + item.name + "/"] = get_file_tree(item, prefix + item.name + "/")
        except PermissionError:
            tree["error"] = "Permission denied"
        return tree

    return {
        "current_dir": str(CURRENT_DIR),
        "file_tree": get_file_tree(CURRENT_DIR)
    }

# Explicit routes for subdirectories if StaticFiles fails
@app.get("/static/scripts/{filename:path}")
async def get_script(filename: str):
    file_path = CURRENT_DIR / "scripts" / filename
    if file_path.exists() and file_path.is_file():
        return FileResponse(file_path)
    return {"error": f"Script not found: {filename}"}

@app.get("/static/images/{filename:path}")
async def get_image(filename: str):
    file_path = CURRENT_DIR / "images" / filename
    if file_path.exists() and file_path.is_file():
        return FileResponse(file_path)
    return {"error": f"Image not found: {filename}"}

@app.get("/static/css/{filename:path}")
async def get_css_file(filename: str):
    file_path = CURRENT_DIR / "css" / filename
    if file_path.exists() and file_path.is_file():
        return FileResponse(file_path)
    return {"error": f"CSS not found: {filename}"}

# ⭐ Multiple WebSocket endpoints to catch different connection attempts
@app.websocket("/ws/webrtc")
async def webrtc_signaling(websocket: WebSocket):
    await websocket.accept()
    print(f"✅ WebSocket connected: /ws/webrtc")
    try:
        while True:
            data = await websocket.receive_json()
            print(f"📨 Received: {data}")

            if data.get('type') == 'camera-control':
                print(f"🎥 Camera control: {data['direction']}")
                await websocket.send_json({"status": "ok", "direction": data['direction']})
            else:
                # Echo back for debugging
                await websocket.send_json({"status": "received", "data": data})
    except WebSocketDisconnect:
        print("❌ WebSocket disconnected: /ws/webrtc")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
    finally:
        await websocket.close()
# Additional WebSocket endpoint in case player expects different path
@app.websocket("/ws")
async def webrtc_signaling_short(websocket: WebSocket):
    await websocket.accept()
    print(f"✅ WebSocket connected: /ws")
    try:
        while True:
            data = await websocket.receive_json()
            print(f"📨 Received on /ws: {data}")

            if data.get('type') == 'camera-control':
                print(f"🎥 Camera control: {data['direction']}")
                await websocket.send_json({"status": "ok", "direction": data['direction']})
            else:
                await websocket.send_json({"status": "received", "data": data})
    except WebSocketDisconnect:
        print("❌ WebSocket disconnected: /ws")
    except Exception as e:
        print(f"❌ WebSocket error: {e}")
    finally:
        await websocket.close()

# Catch-all WebSocket for debugging
@app.websocket("/{path:path}")
async def catch_all_websocket(websocket: WebSocket, path: str):
    if path.startswith("gradio") or path.startswith("queue"):
        # Let Gradio handle its own WebSockets
        return

    await websocket.accept()
    print(f"✅ WebSocket connected to unexpected path: /{path}")
    try:
        while True:
            data = await websocket.receive_json()
            print(f"📨 Received on /{path}: {data}")
            await websocket.send_json({"status": "received", "path": path, "data": data})
    except WebSocketDisconnect:
        print(f"❌ WebSocket disconnected: /{path}")
    except Exception as e:
        print(f"❌ WebSocket error on /{path}: {e}")

# Configure your AI API
def generate_code_bedrock(prompt, model_id):
    """AWS Bedrock Claude implementation"""
    try:
        aws_region = os.environ.get('AWS_REGION', 'us-west-2')
        bedrock = boto3.client(service_name="bedrock-runtime", region_name=aws_region)

        repo_path = os.environ.get('VOXEL_API_PATH', './api/api_voxelcodebench/')
        repo_code = read_repo_files(repo_path)

        input_length = len(repo_code)
        max_tokens = 8192

        print(f"[INFO] Input length: {input_length} chars | max_tokens set to {max_tokens}")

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

        print("[INFO] Invoking Claude model through AWS Bedrock...")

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

        print(f"[✅] Generated code successfully")
        execute_with_subprocess(python_code)

        return f"""# Generated code for: {prompt}\n\n{python_code}"""
    except Exception as e:
        return f"Error: {str(e)}"


def generate_code_gemini(prompt, model_id, api_key):
    """Google Gemini implementation"""
    if not GEMINI_AVAILABLE:
        return "Error: google-generativeai is not installed. Install with: pip install google-generativeai"

    try:
        genai.configure(api_key=api_key)

        repo_path = os.environ.get('VOXEL_API_PATH', './api/api_voxelcodebench/')
        repo_code = read_repo_files(repo_path)

        max_tokens = 8192

        print(f"[INFO] Using Gemini model: {model_id}")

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

        print("[INFO] Invoking Gemini model...")

        response = model.generate_content(
            user_prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=max_tokens,
                temperature=0.7,
            )
        )

        output_text = response.text

        # Extract Python code from markdown output
        python_code = extract_python_code(output_text)
        python_code = in_place_replace(python_code)

        print(f"[✅] Generated code successfully")
        execute_with_subprocess(python_code)

        return f"""# Generated code for: {prompt}\n\n{python_code}"""
    except Exception as e:
        return f"Error: {str(e)}"


def generate_code_openai(prompt, model_id, api_key):
    """OpenAI implementation"""
    if not OPENAI_AVAILABLE:
        return "Error: openai is not installed. Install with: pip install openai"

    try:
        client = OpenAI(api_key=api_key)

        repo_path = os.environ.get('VOXEL_API_PATH', './api/api_voxelcodebench/')
        repo_code = read_repo_files(repo_path)

        max_tokens = 8192

        print(f"[INFO] Using OpenAI model: {model_id}")

        user_prompt = f"""
        Here are files from the repository:

        {repo_code}

        {prompt.strip()}
        """

        print("[INFO] Invoking OpenAI model...")

        response = client.chat.completions.create(
            model=model_id,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT.strip()},
                {"role": "user", "content": user_prompt}
            ],
            max_tokens=max_tokens,
            temperature=0.7,
        )

        output_text = response.choices[0].message.content

        # Extract Python code from markdown output
        python_code = extract_python_code(output_text)
        python_code = in_place_replace(python_code)

        print(f"[✅] Generated code successfully")
        execute_with_subprocess(python_code)

        return f"""# Generated code for: {prompt}\n\n{python_code}"""
    except Exception as e:
        return f"Error: {str(e)}"


def generate_code(prompt, provider, model_id, api_key=None):
    """Main function that routes to appropriate provider"""
    print(f"[INFO] Using provider: {provider}")
    print(f"[INFO] Using model: {model_id}")

    if provider == "bedrock":
        return generate_code_bedrock(prompt, model_id)
    elif provider == "google":
        if not api_key:
            api_key = os.environ.get('GEMINI_API_KEY')
        if not api_key:
            return "Error: GEMINI_API_KEY not set. Please provide API key or set environment variable."
        return generate_code_gemini(prompt, model_id, api_key)
    elif provider == "openai":
        if not api_key:
            api_key = os.environ.get('OPENAI_API_KEY')
        if not api_key:
            return "Error: OPENAI_API_KEY not set. Please provide API key or set environment variable."
        return generate_code_openai(prompt, model_id, api_key)
    else:
        return f"Error: Unknown provider '{provider}'"

# Use iframe to load the HTML page
webrtc_interface = '''
<iframe
    src="/static/player.html"
    style="width: 100%; height: 600px; border: none; border-radius: 8px;"
    allow="display-capture; autoplay"
></iframe>
'''

# Create Gradio interface
with gr.Blocks(theme=gr.themes.Soft()) as gradio_app:
    gr.Markdown("# 🤖 VoxelCodeBench - Multi-Provider Code Generation")

    with gr.Row():
        # Panel 1: WebRTC Video
        with gr.Column(scale=1):
            gr.Markdown("### 📹 WebRTC Stream")
            gr.HTML(webrtc_interface)

        # Panel 2: Prompt Input & Configuration
        with gr.Column(scale=1):
            gr.Markdown("### ✍️ Configuration")

            # Provider selector
            provider_selector = gr.Radio(
                choices=["bedrock", "google", "openai"],
                value="bedrock",
                label="🌐 Select Provider",
                interactive=True
            )

            # Model selector dropdown
            model_selector = gr.Dropdown(
                choices=[
                    # Bedrock models
                    "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                    "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
                    "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
                    "us.anthropic.claude-3-5-haiku-20241022-v1:0",
                    "us.anthropic.claude-haiku-4-5-20251001-v1:0",
                    "us.anthropic.claude-sonnet-4-20250514-v1:0",
                ],
                value="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                label="🤖 Select Model",
                interactive=True
            )

            # API key input (for Gemini/OpenAI)
            api_key_input = gr.Textbox(
                label="🔑 API Key (optional - uses env var if not provided)",
                placeholder="Enter API key for Gemini/OpenAI",
                type="password",
                visible=False
            )

            # Update model choices and API key visibility based on provider
            def update_ui_for_provider(provider):
                if provider == "bedrock":
                    return {
                        model_selector: gr.Dropdown(
                            choices=[
                                "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                                "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
                                "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
                                "us.anthropic.claude-3-5-haiku-20241022-v1:0",
                                "us.anthropic.claude-haiku-4-5-20251001-v1:0",
                                "us.anthropic.claude-sonnet-4-20250514-v1:0",
                            ],
                            value="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                            label="🤖 Select Claude Model"
                        ),
                        api_key_input: gr.Textbox(visible=False)
                    }
                elif provider == "google":
                    return {
                        model_selector: gr.Dropdown(
                            choices=[
                                "gemini-pro-latest",
                                "gemini-3-pro-preview",
                                "gemini-2.5-pro"
                            ],
                            value="gemini-pro-latest",
                            label="🤖 Select Gemini Model"
                        ),
                        api_key_input: gr.Textbox(visible=True, label="🔑 Gemini API Key (optional - uses GEMINI_API_KEY env var if not provided)")
                    }
                elif provider == "openai":
                    return {
                        model_selector: gr.Dropdown(
                            choices=[
                                "gpt-5",
                                "gpt-5-mini",
                                "gpt-5-nano",
                                "gpt-5-chat",
                            ],
                            value="gpt-5",
                            label="🤖 Select OpenAI Model"
                        ),
                        api_key_input: gr.Textbox(visible=True, label="🔑 OpenAI API Key (optional - uses OPENAI_API_KEY env var if not provided)")
                    }

            provider_selector.change(
                fn=update_ui_for_provider,
                inputs=[provider_selector],
                outputs=[model_selector, api_key_input]
            )

            gr.Markdown("### ✍️ Enter Your Prompt")

            prompt = gr.Textbox(
                lines=10,
                placeholder="Enter your coding prompt here...\n\nExample: Create a red pyramid at position (0, 0, 100)"
            )

            with gr.Row():
                btn = gr.Button("🚀 Generate Code", variant="primary")
                reset_btn = gr.Button("🔄 Reset Scene", variant="secondary")

    # Second Row: Generated Code (full width)
    with gr.Row():
        with gr.Column():
            render_btn = gr.Button("▶️ Render Edited Code", variant="primary")
            gr.Markdown("### 💻 Generated Code (Editable)")
            code = gr.Code(
                language="python",
                lines=20,
                interactive=True
            )

    def render_edited_code(edited_code):
        """Execute the edited code to render the scene"""
        if not edited_code or edited_code.strip() == "":
            return "Error: No code to render"
        try:
            # Remove the comment header if present
            lines = edited_code.split('\n')
            # Filter out the "# Generated code for:" comment line
            clean_lines = [line for line in lines if not line.startswith("# Generated code for:")]
            clean_code = '\n'.join(clean_lines).strip()

            if clean_code:
                execute_with_subprocess(clean_code)
                return edited_code
            else:
                return "Error: No valid code to execute"
        except Exception as e:
            return f"Error executing code: {str(e)}"

    # Connect button actions
    btn.click(generate_code, inputs=[prompt, provider_selector, model_selector, api_key_input], outputs=code)
    reset_btn.click(fn=clean_level, inputs=None, outputs=None)
    render_btn.click(fn=render_edited_code, inputs=[code], outputs=code)

# Mount Gradio AFTER static files
app = gr.mount_gradio_app(app, gradio_app, path="/")

if __name__ == "__main__":
    port = int(os.environ.get('LIVEEVAL_PORT', 8001))
    host = os.environ.get('LIVEEVAL_HOST', '0.0.0.0')
    print(f"\n{'='*60}")
    print(f"📁 Current directory: {CURRENT_DIR}")
    print(f"{'='*60}\n")

    # Check specific paths
    checks = [
        CURRENT_DIR / "images",
        CURRENT_DIR / "scripts",
        CURRENT_DIR / "css",
        CURRENT_DIR / "images" / "Info.svg",
        CURRENT_DIR / "images" / "Settings.svg",
        CURRENT_DIR / "scripts" / "app.js",
        CURRENT_DIR / "scripts" / "webRtcPlayer.js"
    ]

    print("\n🔍 Path checks:")
    for path in checks:
        exists = "✅" if path.exists() else "❌"
        print(f"  {exists} {path.relative_to(CURRENT_DIR)}")
    print()

    print("📂 Directory structure:")
    for item in sorted(CURRENT_DIR.iterdir()):
        if item.name.startswith('.') or item.name == '__pycache__':
            continue
        if item.is_dir():
            print(f"  📁 {item.name}/")
            try:
                for subitem in sorted(item.iterdir())[:5]:  # Show first 5 items
                    if subitem.is_file():
                        print(f"     📄 {subitem.name}")
                if len(list(item.iterdir())) > 5:
                    print(f"     ... and {len(list(item.iterdir())) - 5} more files")
            except PermissionError:
                print(f"     ⚠️  Permission denied")
        else:
            print(f"  📄 {item.name}")

    print(f"\n{'='*60}")
    print(f"🌐 Server starting at: http://localhost:8000")
    print(f"🧪 Debug endpoint: http://localhost:8000/debug-files")
    print(f"📄 Player: http://localhost:8000/static/player.html")
    print(f"🖼️  Test image: http://localhost:8000/static/images/Info.svg")
    print(f"📜 Test script: http://localhost:8000/static/scripts/app.js")
    print(f"{'='*60}\n")

    uvicorn.run(app, host="0.0.0.0", port=8001)
