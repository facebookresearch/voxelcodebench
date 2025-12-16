#!/bin/bash
#
# Start Unreal Engine Sila Application
# This script starts the Sila game with pixel streaming support
#
# Usage: ./start_sila.sh [OPTIONS]
#
# Options:
#   --gpu-id <id>           GPU ID for unique port assignment (default: 0)
#   --unreal-app-dir <path> Path to Unreal Engine build directory (uses config if not provided)
#   --log-file <path>       Path to log file (default: /tmp/sila_gpu_<gpu_id>.log)
#   --wait-time <seconds>   Time to wait for initialization (uses config if not provided)
#   --background            Run in background and return PID
#   --help                  Show this help message
#

set -e

# Get script directory and repo root
SCRIPT_DIR=$(dirname "$(realpath "$0")")
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
SCRIPTS_DIR="${REPO_ROOT}/scripts"

# Try to load configuration from config.yaml using Python
if [ -f "${SCRIPTS_DIR}/config_loader.py" ]; then
    eval "$(python3 "${SCRIPTS_DIR}/config_loader.py" 2>/dev/null)" || true
fi

# Default values (from config or fallback)
GPU_ID=0
UNREAL_APP_DIR_DEFAULT="${UNREAL_APP_DIR:-${HOME}/VoxelCodeBench/Linux}"
LOG_FILE=""
WAIT_TIME_DEFAULT="${UE_INIT_WAIT_TIME:-60}"
BACKGROUND=false

# Initialize with defaults
UNREAL_APP_DIR=""
WAIT_TIME=""

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --gpu-id)
            GPU_ID="$2"
            shift 2
            ;;
        --unreal-app-dir)
            UNREAL_APP_DIR="$2"
            shift 2
            ;;
        --log-file)
            LOG_FILE="$2"
            shift 2
            ;;
        --wait-time)
            WAIT_TIME="$2"
            shift 2
            ;;
        --background)
            BACKGROUND=true
            shift
            ;;
        --help)
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --gpu-id <id>           GPU ID for unique port assignment (default: 0)"
            echo "  --unreal-app-dir <path> Path to Unreal Engine build directory"
            echo "  --log-file <path>       Path to log file (default: /tmp/sila_gpu_<gpu_id>.log)"
            echo "  --wait-time <seconds>   Time to wait for initialization (default: 60)"
            echo "  --background            Run in background and return PID"
            echo "  --help                  Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Use defaults from config if not provided via command line
if [ -z "$UNREAL_APP_DIR" ]; then
    UNREAL_APP_DIR="$UNREAL_APP_DIR_DEFAULT"
fi

if [ -z "$WAIT_TIME" ]; then
    WAIT_TIME="$WAIT_TIME_DEFAULT"
fi

# Set default log file if not specified
if [ -z "$LOG_FILE" ]; then
    LOG_FILE="/tmp/sila_gpu_${GPU_ID}.log"
fi

# Get pixel streaming base port from config or use default
PIXEL_STREAMING_BASE_PORT="${PIXEL_STREAMING_BASE_PORT:-8555}"

# Calculate unique port for this GPU
PIXEL_STREAMING_PORT=$((PIXEL_STREAMING_BASE_PORT + GPU_ID))

# Validate Unreal app directory
if [ ! -d "$UNREAL_APP_DIR" ]; then
    echo "ERROR: Unreal Engine directory not found: $UNREAL_APP_DIR"
    exit 1
fi

if [ ! -f "$UNREAL_APP_DIR/Sila.sh" ]; then
    echo "ERROR: Sila.sh not found in: $UNREAL_APP_DIR"
    exit 1
fi

echo "======================================"
echo "Starting Unreal Engine Sila Application"
echo "======================================"
echo "GPU ID: ${GPU_ID}"
echo "Pixel Streaming Port: ${PIXEL_STREAMING_PORT}"
echo "Unreal App Directory: ${UNREAL_APP_DIR}"
echo "Log File: ${LOG_FILE}"
echo "Wait Time: ${WAIT_TIME} seconds"
echo "======================================"

# Change to Unreal app directory
cd "${UNREAL_APP_DIR}"

# Start Sila in the background
./Sila.sh \
    -AudioMixer \
    -PixelStreamingIP=127.0.0.1 \
    -PixelStreamingPort=${PIXEL_STREAMING_PORT} \
    -graphicsadapter=0 \
    -NoScreenMessages \
    -RenderOffScreen \
    -nosound > "${LOG_FILE}" 2>&1 &

SILA_PID=$!

echo "Unreal Engine started with PID: ${SILA_PID}"
echo "Waiting ${WAIT_TIME} seconds for Unreal Engine to initialize..."
sleep ${WAIT_TIME}

# Check if Unreal Engine is still running
if ! ps -p ${SILA_PID} > /dev/null; then
    echo "ERROR: Unreal Engine failed to start or crashed during initialization"
    echo "Check log file: ${LOG_FILE}"
    echo ""
    echo "======================================"
    echo "Unreal Engine Log Content:"
    echo "======================================"
    if [ -f "${LOG_FILE}" ]; then
        cat "${LOG_FILE}"
    else
        echo "Log file not found: ${LOG_FILE}"
    fi
    echo "======================================"
    exit 1
fi

echo "Unreal Engine is running successfully!"
echo ""

# If running in background mode, output the PID for the caller to use
if [ "$BACKGROUND" = true ]; then
    echo "SILA_PID=${SILA_PID}"
fi

# Export PID for use by calling script
export SILA_PID
