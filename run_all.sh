#!/bin/bash

# Directories
CODES_DIR=~/codes
SCREENSHOT_DIR=~/data/screenshots
SILA_DIR=/home/ubuntu/Linux
VOXEL_DIR=/home/ubuntu/VoxelCodeBench

# Base ports - each GPU will use base + gpu_id
WEBSOCKET_BASE_PORT=9020
PIXELSTREAMING_BASE_PORT=8555

# Get all folders
folders=($(ls -d ${CODES_DIR}/*/))

# Number of GPUs available
NUM_GPUS=8

# Function to process a single folder
process_folder() {
    local folder_path=$1
    local gpu_id=$2
    local folder_name=$(basename "$folder_path")
    
    local websocket_port=$((WEBSOCKET_BASE_PORT + gpu_id))
    local pixelstreaming_port=$((PIXELSTREAMING_BASE_PORT + gpu_id))
    
    # Create model-specific screenshot subdirectory
    local model_screenshot_dir="${SCREENSHOT_DIR}/${folder_name}"
    mkdir -p "$model_screenshot_dir"

    echo "[GPU $gpu_id] Starting processing for: $folder_name"
    echo "[GPU $gpu_id] WebSocket port: $websocket_port, PixelStreaming port: $pixelstreaming_port"
    
    # Start Sila.sh in background (from the Linux directory)
    ${SILA_DIR}/Sila.sh -AudioMixer \
        -PixelStreamingIP=127.0.0.1 \
        -PixelStreamingPort=$pixelstreaming_port \
        -graphicsadapter=$gpu_id \
        -NoScreenMessages \
        -RenderOffScreen \
        -nosound \
        -WebSocketPort=$websocket_port &>/dev/null &
    
    local sila_pid=$!
    
    # Wait a bit for Sila to initialize
    sleep 120
    
    # Run the python script (from the VoxelCodeBench directory)
    python ${VOXEL_DIR}/scripts/generate_images.py \
        --generated-code-dir "$folder_path" \
        --gpu-id $gpu_id \
        --screenshot-dir "$model_screenshot_dir" \
        --port $websocket_port
    
    # Kill Sila process when python script is done
    kill -9 $sila_pid 2>/dev/null
    wait $sila_pid 2>/dev/null
    
    echo "[GPU $gpu_id] Completed: $folder_name"
}

# Process folders in batches of NUM_GPUS
total_folders=${#folders[@]}
echo "Total folders to process: $total_folders"

for ((i=0; i<total_folders; i+=NUM_GPUS)); do
    echo ""
    echo "=========================================="
    echo "Starting batch: folders $i to $((i + NUM_GPUS - 1))"
    echo "=========================================="
    
    pids=()
    
    # Start up to NUM_GPUS processes in parallel
    for ((j=0; j<NUM_GPUS && (i+j)<total_folders; j++)); do
        folder_idx=$((i + j))
        gpu_id=$j
        
        process_folder "${folders[$folder_idx]}" $gpu_id &
        pids+=($!)
    done
    
    # Wait for all processes in this batch to complete
    echo "Waiting for batch to complete..."
    for pid in "${pids[@]}"; do
        wait $pid
    done
    
    echo "Batch completed!"
done

echo ""
echo "All folders processed!"
