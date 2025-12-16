# VoxelCodeBench

A comprehensive benchmarking framework for evaluating Large Language Models (LLMs) on their ability to generate Python code for 3D voxel-based scene creation.

## 📖 Overview

VoxelCodeBench enables systematic evaluation of LLM code generation capabilities through:
- **Multi-Provider Support**: AWS Bedrock (Claude), Google Gemini, and OpenAI models
- **Automated Testing**: Execute generated code in Unreal Engine and capture screenshots
- **Human Evaluation**: Interactive web interfaces for ranking and comparing results
- **Live Development**: Real-time code generation with WebRTC streaming
- **Centralized Configuration**: Single YAML config file for all settings

## 🎮 Unreal Engine Setup Required

**⚠️ Before using VoxelCodeBench, you need to download and run the pre-built Unreal Engine application with VoxelPlugin and PixelStreaming.**

📖 **[Complete Setup Guide](docs/UNREAL_ENGINE_SETUP.md)** - Detailed instructions for:
- Downloading the pre-built VoxelCodeBench application
- Running with PixelStreaming on Windows/Linux
- Environment configuration and troubleshooting

**Quick Setup Steps:**

1. **Download** the pre-built VoxelCodeBench application:
   ```bash
   # PLACEHOLDER: Download link will be provided
   wget https://example.com/VoxelCodeBench_Linux.tar.gz
   tar -xzf VoxelCodeBench_Linux.tar.gz
   ```

2. **Run** the application with PixelStreaming:
   ```bash
   # Set environment
   export CUDA_VISIBLE_DEVICES=0

   # Install Vulkan SDK (if not already installed)
   # See detailed instructions in the setup guide

   # Launch (adjust path to your download location)
   cd ~/VoxelCodeBench/Linux
   ./Sila.sh -AudioMixer -PixelStreamingIP=127.0.0.1 \
     -PixelStreamingPort=9002 -graphicsadapter=0 \
     -NoScreenMessages -RenderOffScreen -nosound
   ```

See the [full setup guide](docs/UNREAL_ENGINE_SETUP.md) for complete instructions and platform-specific details.

## 🎯 Key Features

- 🤖 **Multiple LLM Providers**: Support for Claude, Gemini, and GPT models
- 🎮 **Unreal Engine Integration**: Execute code via WebSocket in real-time
- 📸 **Screenshot Capture**: Automatic visual output for evaluation
- 🌐 **Web Interfaces**:
  - LiveEval: Interactive code generation with live preview
  - Webapp: Human evaluation tool for ranking screenshots
- ⚡ **Concurrent Processing**: Parallel code generation with rate limiting
- 🔄 **Retry Logic**: Built-in exponential backoff for API reliability
- ⚙️ **Centralized Configuration**: Single `config.yaml` for all settings

## 🏗️ Architecture

```
┌─────────────────┐
│   User Prompt   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  LLM Provider   │  ◄── AWS Bedrock / Gemini / OpenAI
│  (Code Gen)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Python Code    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Unreal Engine   │  ◄── WebSocket Execution
│  (via runner)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Screenshot     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Evaluation    │  ◄── Human ranking
└─────────────────┘
```

## 📋 Prerequisites

- **Python 3.8+**
- **Unreal Engine** with VoxelPlugin and PixelStreaming enabled
- **PyYAML** for configuration loading (`pip install pyyaml`)
- **API Keys** (depending on provider):
  - AWS credentials configured for Bedrock (via `aws configure`)
  - Google Gemini API key
  - OpenAI API key

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd VoxelCodeBench
```

### 2. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure the Application

VoxelCodeBench uses a centralized configuration file (`config.yaml`) for all settings. Edit this file to customize your setup:

```bash
# Edit the configuration file
nano config.yaml
```

**Key configuration sections:**

```yaml
# SLURM settings (for distributed execution)
slurm:
  account: "your-account"
  qos: "your-qos"
  total_gpus: 32

# Model configuration
model:
  model_id: "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
  provider: "bedrock"
  max_concurrent: 2

# Paths
paths:
  output_base_dir: "sampling_distributed"
  task_file: "benchmarks/voxelcodebench_final_tasks.json"

# Unreal Engine settings
unreal_engine:
  app_dir: "${HOME}/VoxelCodeBench/Linux"
  pixel_streaming_base_port: 8555
  websocket_port: 9002
```

See [Configuration Reference](#-configuration-reference) for complete documentation.

### 4. (Optional) Environment Variables

You can also use environment variables to override configuration. Create a `.env` file:

```bash
# API Repository Path (path to voxel API code examples)
VOXEL_API_PATH=./api/api_voxelcodebench/

# AWS Configuration (for Bedrock)
AWS_REGION=us-west-2

# Google Gemini API Key (for Gemini models)
GEMINI_API_KEY=<your-gemini-api-key>

# OpenAI API Key (for OpenAI models)
OPENAI_API_KEY=<your-openai-api-key>
```

### 5. Set Up Unreal Engine

1. Install Unreal Engine (version compatible with VoxelPlugin)
2. Install VoxelPlugin
3. Enable PixelStreaming plugin
4. Configure WebSocket port (default: 9002)
5. Launch your Unreal Engine project with PixelStreaming enabled

## ⚙️ Configuration Reference

The `config.yaml` file at the repository root contains all configuration settings:

### SLURM Configuration
```yaml
slurm:
  account: "synthetic-data"      # SLURM account name
  qos: "l40s_lowest"             # Quality of Service
  time_limit: "72:00:00"         # Maximum job time
  mem_per_gpu: "32G"             # Memory allocation
  cpus_per_gpu: 32               # CPU cores per GPU
  total_gpus: 32                 # Number of GPUs for distribution
```

### Model Configuration
```yaml
model:
  model_id: "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
  provider: "bedrock"            # bedrock, gemini, or openai
  max_concurrent: 2              # Concurrent API requests
  max_tokens: 8192               # Max response tokens
```

### Paths Configuration
```yaml
paths:
  output_base_dir: "sampling_distributed"
  generated_code_dir: "GeneratedCode"
  screenshot_dir: "screenshots"
  logs_dir: "logs"
  task_file: "benchmarks/voxelcodebench_final_tasks.json"
  api_path: "api/api_voxelcodebench"
```

### Unreal Engine Configuration
```yaml
unreal_engine:
  app_dir: "${HOME}/VoxelCodeBench/Linux"
  pixel_streaming_base_port: 8555
  websocket_port: 9002
  init_wait_time: 60
  vulkan_icd_path: "${HOME}/.local/share/vulkan.idc.d/nvidia_icd.json"
```

### System Prompt
```yaml
system_prompt: |
  You are an expert software analyst specialized in Python and Unreal Engine integration.
  ...
```

### Execution Timing
```yaml
execution:
  post_execution_wait: 3         # Seconds to wait after code execution
  post_screenshot_wait: 3        # Seconds to wait after screenshots
  post_clean_wait: 3             # Seconds to wait after cleaning level
  max_retries: 5                 # Maximum API retry attempts
```

## 📖 Quick Start

### Option 1: Generate Code with CLI

```bash
# Using AWS Bedrock (Claude) - uses config.yaml settings by default
python scripts/generate_code.py

# Override provider and model via command line
python scripts/generate_code.py \
  --provider bedrock \
  --model-names us.anthropic.claude-sonnet-4-5-20250929-v1:0 \
  --output-dir ./codes \
  --max-concurrent 2

# Using Google Gemini
python scripts/generate_code.py \
  --provider gemini \
  --model-names gemini-pro-latest \
  --gemini-api-key <your-key> \
  --output-dir ./codes

# Using OpenAI
python scripts/generate_code.py \
  --provider openai \
  --model-names gpt-5 \
  --openai-api-key <your-key> \
  --output-dir ./codes
```

### Option 2: Interactive LiveEvalDemo Interface

```bash
# Run from repository root
python LiveEvalDemo/app.py
```

Then open your browser to `http://localhost:8001`

Features:
- Real-time WebRTC streaming from Unreal Engine
- Interactive code generation
- Model selection dropdown
- Scene reset functionality

### Option 3: Run Tests with Execution

```python
import asyncio
import sys
sys.path.insert(0, '.')  # Add repo root to path

from scripts.runner import run_single_test_async

# Execute a generated Python file in Unreal Engine
asyncio.run(run_single_test_async("./codes/task_001.py"))
```

## 📁 Project Structure

```
VoxelCodeBench2/
├── README.md                      # Main documentation
├── LICENSE                        # MIT License
├── requirements.txt               # Python dependencies
├── config.yaml                    # ⭐ Centralized configuration file
├── .env.example                   # Environment variable template
│
├── scripts/                       # Main execution scripts
│   ├── generate_code.py              # Code generation (uses config)
│   ├── generate_images.py            # Screenshot generation (uses config)
│   ├── config_loader.py              # ⭐ Configuration loader utility
│   ├── runner.py                     # Test execution
│   └── test_reload_current_level.py  # Scene reset
│
├── tools/                         # Internal utilities
│   ├── replace_call_python.py         # Code transformation
│   └── generate_prompt.py             # Task generation
│
├── benchmarks/                    # Benchmark data
│   └── voxelcodebench_final_tasks.json  # 1200+ tasks
│
├── docs/                          # Documentation
│   ├── UNREAL_ENGINE_SETUP.md         # UE installation guide
│   └── RELEASE_SUMMARY.md             # Release notes
│
├── examples/                      # Example code
│   └── README.md                      # Examples overview
│
├── distribution/                  # HPC distribution scripts
│   ├── distribute_sampling.sh         # SLURM execution (uses config)
│   ├── distribute_voxelcodebench.sh   # SLURM generation (uses config)
│   ├── start_sila.sh                  # ⭐ Unreal Engine launcher script
│   └── README.md                      # Distribution guide
│
├── LiveEvalDemo/                  # Interactive web interface
│   ├── app.py                         # FastAPI server with Gradio
│   ├── images/                        # UI assets
│   └── scripts/                       # JavaScript assets
│
└── HumanEvaluationApp/            # Screenshot ranking tool
    ├── screenshot_ranking_app.html     # Web interface
    ├── screenshot_ranking_server.py    # Flask server
    └── README_RANKING_APP.md          # Detailed documentation
```

### Task Generation (`generate_prompt.py`)

The repository includes a comprehensive task generation script that creates the benchmark dataset with 1200+ diverse tasks across three main categories:

**How to Generate New Tasks:**
```bash
python generate_prompt.py
```

This will create a new `voxelcodebench_final_tasks.json` file with:

**1. Symbolic Reasoning (400 tasks)**
- **Discrete Placement** (60 tasks): Basic voxel placement at specific coordinates
- **Pattern Reconstruction** (60 tasks): Create 2D/3D patterns (grids, letters, numbers)
- **Single 3D Object Shape** (100 tasks): Individual geometric primitives (spheres, cubes, pyramids)
- **Multiple 3D Object Shapes** (100 tasks): Multiple objects with spatial relationships
- **Simple Spatial Arrangements** (80 tasks): Linear, circular, and grid formations

**2. Geometric Construction (500 tasks)**
- **Parameterized Primitives** (125 tasks): Complex shapes (arches, spirals, helixes, gears)
- **Geometry Operations** (125 tasks): Boolean operations (union, subtract, intersect)
- **Iterative Construction** (125 tasks): Procedural patterns (staircases, fractals, waves)
- **Surface Generation** (125 tasks): Smooth surfaces, terrain, organic forms

**3. Artistic Composition (300 tasks)**
- **Everyday Objects** (70 tasks): Furniture, tools, electronics, kitchen items
- **Animals** (40 tasks): Various animals in different poses
- **Vehicles** (40 tasks): Cars, airplanes, boats, spacecraft
- **Housing & Buildings** (40 tasks): Houses, castles, bridges, towers
- **Natural Forms** (40 tasks): Trees, flowers, mountains, celestial objects
- **Fruits** (30 tasks): Realistic fruit representations
- **Writing Systems - Words** (20 tasks): Text in various scripts (Latin, Chinese, Arabic, etc.)
- **Writing Systems - Sentences** (20 tasks): Multi-word text arrangements

**Task Structure:**
```json
{
  "id": "symbolic_discrete_1",
  "category": "symbolic_reasoning",
  "subcategory": "discrete_placement",
  "difficulty": "easy",
  "prompt": "Place a Chartreuse cube at position (-760, -120, 280)."
}
```

**Difficulty Distribution:**
- **Easy**: Basic single-object tasks, simple placements
- **Medium**: Multiple objects, moderate complexity
- **Hard**: Complex spatial relationships, procedural patterns, advanced compositions

The task generator uses controlled randomization with `random.seed(42)` for reproducibility. Each task includes color/material variations and appropriate difficulty scaling.

### Distribution Scripts (Meta-Specific)

The repository includes two SLURM distribution scripts for large-scale parallel execution:

- **`distribute_voxelcodebench.sh`**: Distributes code generation tasks across 30 GPUs
- **`distribute_sampling.sh`**: Distributes code execution and screenshot capture across 32 GPUs

**Note**: These scripts are designed for Meta's internal SLURM cluster and require:
- SLURM workload manager
- Internal account names and QOS settings
- Unreal Engine builds (`Sila.sh`)
- Specific GPU configurations

**For External Users**: These scripts serve as examples of how to parallelize VoxelCodeBench operations. You can:
1. Adapt them to your own HPC/cloud infrastructure
2. Use them as templates for other job schedulers (PBS, SGE, Kubernetes)
3. Run tasks sequentially using the main scripts if parallel execution isn't needed
### Model Selection

**AWS Bedrock (Claude)**
- `us.anthropic.claude-sonnet-4-5-20250929-v1:0` (Claude Sonnet 4.5) ⭐ Default
- `us.anthropic.claude-3-7-sonnet-20250219-v1:0` (Claude 3.7 Sonnet)
- `us.anthropic.claude-3-5-sonnet-20241022-v2:0` (Claude 3.5 Sonnet v2)
- `us.anthropic.claude-3-5-haiku-20241022-v1:0` (Claude 3.5 Haiku)
- `us.anthropic.claude-haiku-4-5-20251001-v1:0` (Claude Haiku 4.5)
- `us.anthropic.claude-sonnet-4-20250514-v1:0` (Claude Sonnet 4)

**Google Gemini**
- `gemini-pro-latest` ⭐ Default
- `gemini-3-pro-preview`
- `gemini-2.5-pro`

**OpenAI**
- `gpt-5` ⭐ Default
- `gpt-5-mini`
- `gpt-5-nano`
- `gpt-5-chat`

### Task Format

Tasks are defined in `voxelcodebench_final_tasks.json`:

```json
[
  {
    "id": "task_001",
    "prompt": "Create a pyramid made of stone blocks at position (0, 0, 10)",
    "category": "basic_shapes",
    "difficulty": "easy"
  }
]
```

### Voxel API Reference

The VoxelPlugin Python API supports:

**Coordinate System**
- X-axis: -800 to 800
- Y-axis: -800 to 800
- Z-axis: 0 to 600 (Z=0 is the floor)

**Material Indices** (via `surface_type_array`):
- 0-3: Ground materials (Gravel, Muddy Leaves, Wooden Floor)
- 4-7: Metal materials (Bark, Gold, Black Metal, Metallic Blue)
- 8-12: Natural materials (Grass variants, Ice, Pavement)
- 13-21: Stone/Brick materials
- 22-23: Wood and Copper
- 24-32: Colored materials (Blue, White, Sand, Red, etc.)
- 33: Glass

## 📊 Evaluation Workflow

### 1. Generate Code

```bash
python scripts/generate_code.py --provider bedrock --model-names <model-id>
```

### 2. Execute Tests (Optional)

```python
from runner import run_single_test_async
import asyncio

for code_file in os.listdir("./codes"):
    asyncio.run(run_single_test_async(f"./codes/{code_file}"))
```

### 3. Human Evaluation

Use the HumanEvaluationApp to manually rank and compare screenshot outputs from different models:

```bash
cd HumanEvaluationApp
python screenshot_ranking_server.py
```

Open `http://localhost:5000` in your browser.

**Features:**
- 📊 Task-by-task screenshot review
- ✅ Quality assessment per model
- ⭐ Best model selection
- 📝 Optional notes for each rendering
- 💾 Save/load rankings
- 📥 Export to CSV
- 🖼️ Click images to zoom
- ⌨️ Keyboard shortcuts (arrow keys for navigation)

**Setup:**
1. Organize screenshots in directories by model:
   ```
   screenshots/
     model1/
       task_001_screenshot.png
       task_002_screenshot.png
     model2/
       task_001_screenshot.png
   ```

2. Ensure `benchmarks/voxelcodebench_final_tasks.json` contains task metadata

3. Configure paths in the web interface or modify defaults in `screenshot_ranking_server.py`

See [`HumanEvaluationApp/README_RANKING_APP.md`](HumanEvaluationApp/README_RANKING_APP.md) for complete documentation.

## 🎮 LiveEvalDemo Usage

The LiveEvalDemo interface provides real-time interaction with Unreal Engine and now supports multiple LLM providers:

1. Start the server:
```bash
# Run from repository root
python LiveEvalDemo/app.py
```

2. Navigate to `http://localhost:8001`

3. **Select your provider**: Choose from:
   - **AWS Bedrock** (Claude models) - Uses AWS credentials configured via `aws configure`
   - **Google Gemini** - Requires `GEMINI_API_KEY` environment variable or manual input
   - **OpenAI** (GPT models) - Requires `OPENAI_API_KEY` environment variable or manual input

4. **Select a model** from the dropdown (automatically updates based on provider):
   - **Bedrock**: Claude Sonnet 4.5, Claude 3.7 Sonnet, Claude 3.5 Haiku, etc.
   - **Gemini**: gemini-2.0-flash-exp, gemini-1.5-pro, gemini-1.5-flash
   - **OpenAI**: gpt-4-turbo, gpt-4, gpt-3.5-turbo

5. **(Optional)** Enter API key if not set in environment variables

6. Enter your prompt (e.g., "Create a red pyramid at position (0, 0, 100)")

7. Click "Generate Code"

8. View the WebRTC stream showing the generated scene

9. Use "Reset Scene" to clear between generations

**Features:**
- 🌐 Multi-provider support (Bedrock, Gemini, OpenAI)
- 🔄 Dynamic model selection based on provider
- 🔑 API key input with environment variable fallback
- 📹 Real-time WebRTC streaming from Unreal Engine
- 💻 Live code generation and execution
- 🎨 Interactive scene manipulation
- 🔄 One-click scene reset

## 🛠️ Troubleshooting

### WebSocket Connection Errors

**Problem**: `Connection refused` when executing tests

**Solutions**:
1. Ensure Unreal Engine is running with PixelStreaming enabled
2. Check WebSocket URI in environment variables matches your setup
3. Verify firewall settings allow connections on port 9002

### API Rate Limiting

**Problem**: Throttling errors from LLM providers

**Solutions**:
1. Reduce `--max-concurrent` parameter (default: 2)
2. The script includes exponential backoff retry logic
3. For AWS Bedrock, request quota increases if needed

### Import Errors

**Problem**: Missing Python packages

**Solution**:
```bash
pip install -r requirements.txt
```

### Generated Code Doesn't Execute

**Problem**: Code runs but nothing appears in Unreal Engine

**Solutions**:
1. Check Z-coordinate is > 0 (floor is at Z=0)
2. Verify coordinates are within bounds (X/Y: -800 to 800, Z: 0 to 600)
3. Check material indices are valid (0-33)

## 📚 API Documentation

### generate_code.py

```python
python scripts/generate_code.py [OPTIONS]

Options:
  --provider {bedrock,gemini,openai}
                        LLM provider to use
  --model-names MODEL [MODEL ...]
                        Model IDs (space-separated for multiple models)
  --output-dir PATH     Output directory for generated code
  --max-concurrent N    Maximum concurrent API requests (default: 2)
  --gemini-api-key KEY  Google Gemini API key
  --openai-api-key KEY  OpenAI API key
```

### runner.py

```python
import asyncio
from runner import run_single_test_async

# Execute code file in Unreal Engine
asyncio.run(run_single_test_async("path/to/code.py"))
```

### replace_call_python.py

```python
from replace_call_python import in_place_replace

# Transform generated code (handles specific Unreal Engine formatting)
transformed_code = in_place_replace(original_code)
```

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

- Additional LLM providers (Anthropic API, Azure OpenAI, etc.)
- More sophisticated evaluation metrics
- Automated visual comparison tools
- Extended API examples and tutorials
- Docker containerization
- CI/CD pipelines

## 📄 License

MIT License - See LICENSE file for details

## 📞 Citation

If you use VoxelCodeBench2 in your research, please cite:

```bibtex
@software{voxelcodebench2,
  title={VoxelCodeBench2: A Benchmark for Evaluating LLM Code Generation for 3D Voxel Scenes},
  author={Your Name},
  year={2025},
  url={https://github.com/yourusername/VoxelCodeBench2}
}
```

## 🙏 Acknowledgments

- Unreal Engine and Epic Games for the game engine
- VoxelPlugin developers
- AWS Bedrock, Google Gemini, and OpenAI for LLM APIs
- FastAPI and Gradio for web framework support

## 📈 Performance Tips

1. **Concurrent Requests**: Start with `--max-concurrent 2` to avoid rate limiting
2. **Model Selection**: Faster models (e.g., Haiku, Flash) for rapid iteration
3. **Batch Processing**: Generate all codes first, then execute in parallel
4. **Caching**: The system caches API repository code to avoid re-reading

## 🔐 Security Notes

- Never commit `.env` files or API keys to version control
- Use environment variables for all sensitive configuration
- AWS credentials should be configured via `aws configure` or IAM roles
- Review generated code before execution in production environments

## 🆘 Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Check existing documentation in `Webapp/README_RANKING_APP.md`
- Review example tasks in `voxelcodebench_final_tasks.json`

---

**Happy Benchmarking! 🚀**
