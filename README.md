<h1 align="center"> VoxelCodeBench </h1> 

A comprehensive benchmarking framework for evaluating Large Language Models (LLMs) on their ability to generate Python code for 3D voxel-based scene creation.
Link to the paper: https://arxiv.org/abs/2604.02580

<p align="center"><img src="figure2.png" width="512" height="700"></p>

## Overview

VoxelCodeBench enables systematic evaluation of LLM code generation capabilities through:
- **Multi-Provider Support**: AWS Bedrock (Claude), Google Gemini, and OpenAI models
- **Automated Testing**: Execute generated code in Unreal Engine and capture screenshots

## Architecture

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

## Prerequisites

- **Python 3.8+**
- **PyYAML** for configuration loading (`pip install pyyaml`)
- **API Keys** (depending on provider):
  - AWS credentials configured for Bedrock (via `aws configure`)
  - Google Gemini API key
  - OpenAI API key
- **A GPU** that supports Vulkan.

## Installation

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

## Quick Start

### VoxelCode Setup

**Quick Setup Steps:**

1. **Download** the pre-built VoxelCodeBench application:
   ```bash
   mkdir VoxelCode && cd VoxelCode
   wget https://dl.fbaipublicfiles.com/voxelcodebench/VoxelCode.zip
   unzip VoxelCode.zip
   ```
2. **Add** the python library by making a new python 3.11 env:
   ```
   conda create --name py311_debug -c conda-forge/label/python_debug python=3.11
   ```
   Then copy the library and include folders into:
   ```
   cp -r ~/envs/py311_debug/lib Sila/Plugins/UELivePy/ThirdParty/linux-x64-debug/
   cp -r ~/envs/py311_debug/include Sila/Plugins/UELivePy/ThirdParty/linux-x64-debug/
   ```
   
3. **Run** the application:
   ```bash
   # Set environment
   export CUDA_VISIBLE_DEVICES=0

   # Install Vulkan SDK (if not already installed)

   # Launch (adjust path to your download location)
   ./VoxelCode.sh -AudioMixer -PixelStreamingIP=127.0.0.1 \
     -PixelStreamingPort=9002 -graphicsadapter=0 \
     -NoScreenMessages -RenderOffScreen -nosound
   ```

See the [full setup guide](docs/UNREAL_ENGINE_SETUP.md) for complete instructions and platform-specific details.

### 1: Generate Code with CLI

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

### 2: Execute Code and Generate Screenshots

```bash
# Generate screenshots from previously generated code files
# This requires Unreal Engine to be running

# Then run image generation
python scripts/generate_images.py --generated-code-dir ./codes/us.anthropic.claude-sonnet-4-5-20250929-v1_0/ --gpu-id 0 --screenshot-dir ./screenshots --port 9002
```

The `generate_images.py` script:
- Executes each generated Python file in Unreal Engine
- Moves the camera to multiple positions (configurable via `params.jsonl`)
- Takes screenshots from each camera angle
- Cleans the scene between tasks
- Saves results to a JSON database for analysis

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


## License

CC-By-NC License - See LICENSE file for details

## Citation

If you use VoxelCodeBench in your research, please cite:

```bibtex
@misc{zheng2026voxelcodebenchbenchmarking3dworld,
      title={VoxelCodeBench: Benchmarking 3D World Modeling Through Code Generation}, 
      author={Yan Zheng and Florian Bordes},
      year={2026},
      eprint={2604.02580},
      archivePrefix={arXiv},
      primaryClass={cs.LG},
      url={https://arxiv.org/abs/2604.02580}, 
}
```

## Acknowledgments

- Epic Games for Unreal engine
- [VoxelPlugin](https://voxelplugin.com/)
