# Unreal Engine Setup for VoxelCodeBench2

This guide provides instructions for downloading and running the pre-built VoxelCodeBench Unreal Engine application with VoxelPlugin and PixelStreaming.

## 📋 Table of Contents

- [Prerequisites](#prerequisites)
- [Download VoxelCodeBench Application](#download-voxelcodebench-application)
- [Running the Application](#running-the-application)
- [Platform-Specific Instructions](#platform-specific-instructions)
- [Verification and Testing](#verification-and-testing)
- [Troubleshooting](#troubleshooting)
- [Advanced Configuration](#advanced-configuration)

## ✅ Prerequisites

### System Requirements

**Operating System:**
- Windows 10/11 (64-bit) or
- Ubuntu 20.04+ / CentOS 7+ / Other Linux distributions

**Hardware Requirements:**
- **CPU**: Quad-core processor (Intel i5/i7/i9 or AMD Ryzen 5/7/9)
- **RAM**: 16GB minimum (32GB recommended for larger scenes)
- **GPU**: NVIDIA/AMD GPU with:
  - DirectX 12 support (Windows)
  - Vulkan 1.1+ support (Linux)
  - 4GB VRAM minimum (8GB+ recommended)
- **Disk Space**:
  - ~10GB for VoxelCodeBench application
  - SSD strongly recommended for performance

**Software Prerequisites:**
- **Linux**:
  - Vulkan drivers installed
  - NVIDIA drivers (if using NVIDIA GPU)

## 📦 Download VoxelCodeBench Application

Instead of installing the full Unreal Engine Editor, you can download the pre-built VoxelCodeBench application with VoxelPlugin and PixelStreaming already configured.

### Download Links

**Linux:**
```bash
# Download the pre-built VoxelCodeBench application
# PLACEHOLDER: Replace with actual download link
wget https://example.com/VoxelCodeBench_Linux.tar.gz

# Extract
tar -xzf VoxelCodeBench_Linux.tar.gz

# The application will be in VoxelCodeBench/Linux/
```

**Windows:**
```
PLACEHOLDER: Download link will be provided here
```

**Directory Structure After Extraction:**
```
VoxelCodeBench/
├── Linux/                    # Linux build
│   ├── Sila.sh              # Main executable
│   └── ...
└── Windows/                  # Windows build (if available)
    ├── Sila.exe             # Main executable
    └── ...
```

## 🚀 Running the Application

### Linux

Set up environment and run:

```bash
# Set environment
export CUDA_VISIBLE_DEVICES=0

# Navigate to application directory
# REPLACE THIS PATH with your download/extract location
UNREAL_APP_DIR="${HOME}/VoxelCodeBench/Linux"
cd "${UNREAL_APP_DIR}"

# Launch with PixelStreaming
PIXEL_STREAMING_PORT=9002
./Sila.sh \
  -AudioMixer \
  -PixelStreamingIP=127.0.0.1 \
  -PixelStreamingPort=${PIXEL_STREAMING_PORT} \
  -graphicsadapter=0 \
  -NoScreenMessages \
  -RenderOffScreen \
  -nosound
```

**Create a launch script** for convenience:

```bash
#!/bin/bash
# launch_voxelcodebench.sh

# Environment setup
export CUDA_VISIBLE_DEVICES=0

# Configuration
UNREAL_APP_DIR="${HOME}/VoxelCodeBench/Linux"
PIXEL_STREAMING_PORT=9002

# Launch
cd "${UNREAL_APP_DIR}"
./Sila.sh \
  -AudioMixer \
  -PixelStreamingIP=127.0.0.1 \
  -PixelStreamingPort=${PIXEL_STREAMING_PORT} \
  -graphicsadapter=0 \
  -NoScreenMessages \
  -RenderOffScreen \
  -nosound
```

Make it executable:
```bash
chmod +x launch_voxelcodebench.sh
./launch_voxelcodebench.sh
```

### Windows

```cmd
REM Set GPU if multiple available
set CUDA_VISIBLE_DEVICES=0

REM Navigate to application directory
REM REPLACE THIS PATH with your download/extract location
cd C:\VoxelCodeBench\Windows

REM Launch with PixelStreaming
Sila.exe ^
  -AudioMixer ^
  -PixelStreamingIP=127.0.0.1 ^
  -PixelStreamingPort=9002 ^
  -RenderOffScreen ^
  -nosound
```

### Command-Line Arguments Explained

- `-AudioMixer`: Use audio mixer (required for PixelStreaming)
- `-PixelStreamingIP=127.0.0.1`: WebSocket server IP (localhost)
- `-PixelStreamingPort=9002`: WebSocket port (must match Python scripts)
- `-graphicsadapter=0`: Use first GPU (Linux only, useful for multi-GPU systems)
- `-NoScreenMessages`: Suppress on-screen debug messages
- `-RenderOffScreen`: Enable headless rendering (no window displayed)
- `-nosound`: Disable audio output

## 🖥️ Platform-Specific Instructions

### Windows

**Visual Studio Setup:**

1. Install Visual Studio 2019/2022 Community Edition
2. Required Workloads:
   - "Desktop development with C++"
   - "Game development with C++"
3. Individual Components:
   - Windows 10 SDK (latest)
   - MSVC v142/v143 build tools
   - C++ ATL for latest build tools
   - C++ MFC for latest build tools

**DirectX Configuration:**

```powershell
# Verify DirectX 12 support
dxdiag
# Check "Display" tab for "Feature Levels: 12_1" or higher
```

**GPU Drivers:**

- NVIDIA: Download latest Game Ready drivers from nvidia.com
- AMD: Download latest Adrenalin drivers from amd.com

### Linux

**Install Dependencies (Ubuntu/Debian):**

```bash
sudo apt-get update
sudo apt-get install build-essential mono-complete clang \
  cmake git lld-13 libicu-dev python3-dev \
  libvulkan1 mesa-vulkan-drivers vulkan-utils \
  libxcb-dri3-0 libxcb-present0 libpciaccess0 \
  libpng-dev libtiff5-dev libjpeg-dev
```

**CentOS/RHEL:**

```bash
sudo yum groupinstall "Development Tools"
sudo yum install clang mono-complete cmake git \
  vulkan-devel mesa-vulkan-drivers \
  libpng-devel libtiff-devel libjpeg-devel
```

**Vulkan SDK Installation:**

The Vulkan SDK is required for running Unreal Engine on Linux. Here's how to install the latest version:

**Option 1: Install via Package Manager (Recommended)**

```bash
# Ubuntu/Debian
wget -qO- https://packages.lunarg.com/lunarg-signing-key-pub.asc | sudo tee /etc/apt/trusted.gpg.d/lunarg.asc
sudo wget -qO /etc/apt/sources.list.d/lunarg-vulkan-jammy.list https://packages.lunarg.com/vulkan/lunarg-vulkan-jammy.list
sudo apt update
sudo apt install vulkan-sdk

# Verify installation
vulkaninfo --summary
```

**Option 2: Install from Official SDK (Latest Version)**

```bash
# Download latest Vulkan SDK
cd ~/Downloads
wget https://sdk.lunarg.com/sdk/download/latest/linux/vulkan-sdk.tar.gz

# Extract
tar -xzf vulkan-sdk.tar.gz
cd $(tar -tzf vulkan-sdk.tar.gz | head -1 | cut -f1 -d"/")

# Run setup
./setup-env.sh

# Add to your .bashrc or .zshrc for persistence
echo "source ~/Downloads/$(tar -tzf ~/Downloads/vulkan-sdk.tar.gz | head -1 | cut -f1 -d"/")/setup-env.sh" >> ~/.bashrc
source ~/.bashrc

# Verify installation
vulkaninfo --summary
```

**Verify Vulkan is Working:**

```bash
# Check Vulkan support
vulkaninfo | grep "deviceName"

# Should show your GPU, e.g.:
# deviceName = NVIDIA GeForce RTX 3090
```

**Troubleshooting Vulkan:**

If `vulkaninfo` shows no devices:
1. Ensure GPU drivers are installed: `nvidia-smi` (for NVIDIA)
2. Install mesa-vulkan-drivers: `sudo apt install mesa-vulkan-drivers`
3. Reboot system

**Graphics Adapter Configuration:**

```bash
# List available GPUs
lspci | grep -i vga

# For headless/offscreen rendering, set:
export VK_ICD_FILENAMES=$HOME/.local/share/vulkan/icd.d/nvidia_icd.json
```

**Running Unreal Engine:**

```bash
#!/bin/bash
# launch_voxelcodebench.sh

export VK_ICD_FILENAMES=$HOME/.local/share/vulkan/icd.d/nvidia_icd.json

./UnrealEditor VoxelCodeBenchProject.uproject \
  -AudioMixer \
  -PixelStreamingIP=127.0.0.1 \
  -PixelStreamingPort=9002 \
  -graphicsadapter=0 \
  -RenderOffScreen \
  -nosound \
  -NoScreenMessages
```

## ✅ Verification and Testing

### Test 1: Unreal Engine Launch

```bash
# Windows
"C:\Program Files\Epic Games\UE_5.3\Engine\Binaries\Win64\UnrealEditor.exe" -version

# Linux
./UnrealEditor -version
```

Expected output: Engine version information

### Test 2: VoxelPlugin Verification

1. Open your project
2. Create a new Blueprint Class > Actor
3. Add Component > Search for "Voxel"
4. If "VoxelWorld" appears, plugin is installed correctly

### Test 3: PixelStreaming Connection

1. Launch Unreal with PixelStreaming arguments
2. Run the test script:

```python
# test_connection.py
import sys
sys.path.insert(0, './scripts')
from scripts.runner import test_connection

if __name__ == "__main__":
    test_connection()
```

### Test 4: VoxelCodeBench Integration

```bash
# Generate a simple test
# Test the application
python scripts/generate_code.py \
  --provider bedrock \
  --model-names <your-model> \
  --output-dir ./test_output \
  --max-concurrent 1

# Run the generated code
python scripts/runner.py ./test_output/symbolic_discrete_1.py
```

## 🔧 Troubleshooting

### Issue: Unreal Engine won't launch

**Solution:**
- Check GPU drivers are up to date
- Verify system meets minimum requirements
- Try launching with `-dx11` flag (Windows) or `-opengl4` (Linux)
- Check Windows Event Viewer / Linux system logs for errors

### Issue: VoxelPlugin not appearing

**Solution:**
- Verify plugin is in correct directory
- Check plugin is compatible with your Unreal Engine version
- Rebuild the project (right-click .uproject > Generate Visual Studio project files)
- Check Output Log in Unreal for plugin loading errors

### Issue: PixelStreaming WebSocket connection fails

**Solution:**
```bash
# Check if port is in use
netstat -an | grep 9002  # Windows
ss -tulpn | grep 9002    # Linux

# Kill conflicting process if needed
# On Windows: TaskManager > Details > Find process > End Task
# On Linux:
sudo lsof -ti:9002 | xargs kill -9
```

### Issue: Python scripts can't connect

**Solution:**
- Ensure Unreal Engine is running with PixelStreaming arguments
- Verify firewall isn't blocking port 9002
- Check `WEBSOCKET_URI` in `.env` file
- Try connecting manually:
  ```bash
  python -c "import websockets; import asyncio; asyncio.run(websockets.connect('ws://localhost:9002'))"
  ```

### Issue: No visual output / black screen

**Solution:**
- Check Level has proper lighting
- Verify camera is positioned correctly
- Check VoxelWorld actor is present in level
- Ensure materials are assigned correctly
- Try disabling RenderOffScreen temporarily to see output

### Issue: Performance is slow

**Solution:**
- Reduce voxel resolution in VoxelWorld settings
- Enable hardware acceleration in BIOS
- Close background applications
- Use SSD instead of HDD
- Reduce max concurrent requests (`--max-concurrent 1`)

## ⚙️ Advanced Configuration

### Multi-GPU Setup

For distributing workload across multiple GPUs:

```bash
# GPU 0
CUDA_VISIBLE_DEVICES=0 ./UnrealEditor ... -PixelStreamingPort=9002

# GPU 1
CUDA_VISIBLE_DEVICES=1 ./UnrealEditor ... -PixelStreamingPort=9003
```

### Performance Optimization

**Engine.ini tweaks:**
```ini
[/Script/Engine.Engine]
bSmoothFrameRate=True
SmoothedFrameRateRange=(LowerBound=(Type=Inclusive,Value=30.000000),UpperBound=(Type=Exclusive,Value=120.000000))

[/Script/Engine.RendererSettings]
r.DefaultFeature.AutoExposure=False
r.DefaultFeature.MotionBlur=False
r.VSync=0

[Core.System]
Paths=../../../Engine/Content
Paths=%GAMEDIR%Content
```

### Custom Material System

For advanced material control:

1. Create MegaMaterial in project
2. Configure 34 material indices
3. Map to surface_type_array in Python API
4. See VoxelPlugin documentation for details

### Headless Rendering (Linux Server)

```bash
# Use Xvfb for virtual display
Xvfb :99 -screen 0 1920x1080x24 &
export DISPLAY=:99

./UnrealEditor VoxelCodeBenchProject.uproject -RenderOffScreen ...
```

## 📚 Additional Resources

- **Unreal Engine Documentation**: https://docs.unrealengine.com
- **VoxelPlugin Documentation**: Check plugin documentation in Engine/Plugins/Marketplace/VoxelPlugin/Docs/
- **PixelStreaming Guide**: https://docs.unrealengine.com/5.3/en-US/pixel-streaming-in-unreal-engine/
- **Unreal Engine Forums**: https://forums.unrealengine.com
- **VoxelCodeBench2 Issues**: https://github.com/yourrepo/VoxelCodeBench2/issues

## 🎓 Next Steps

After completing this setup:

1. ✅ Return to main [README.md](../README.md) for VoxelCodeBench2 usage instructions
2. ✅ Try the Quick Start examples
3. ✅ Run your first benchmark evaluation
4. ✅ Explore the [examples/](../examples/) directory for sample code

---

**Need Help?** If you encounter issues not covered here, please:
1. Check the [Troubleshooting Guide](TROUBLESHOOTING.md)
2. Search existing [GitHub Issues](https://github.com/yourrepo/VoxelCodeBench2/issues)
3. Create a new issue with detailed error information
