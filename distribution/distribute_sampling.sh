#!/bin/bash
#
# SLURM Distributed VoxelCodeBench Sampling Script
# Distributes code execution/screenshot tasks across 32 GPUs
#
# NOTE: This script is Meta-specific and requires internal infrastructure (SLURM cluster, internal paths, Sila.sh app).
# For external users: Adapt this script to your own distributed computing environment or run tasks sequentially.

# Configuration
TOTAL_GPUS=32
SCRIPT_DIR=$(dirname "$(realpath "$0")")
PYTHON_SCRIPT="VoxelCodeBench_Sampling.py"
OUTPUT_BASE_DIR="sampling_distributed"

# SLURM Configuration - Adjust these based on your cluster setup
ACCOUNT="synthetic-data"
QOS="l40s_lowest"
TIME_LIMIT="72:00:00"    # Maximum time per job (72 hours for execution)
MEM_PER_GPU="32G"        # All available memory
CPUS_PER_GPU=32          # CPU cores per GPU

# Model Configuration - Change this to your model ID
# MODEL_ID="us.anthropic.claude-sonnet-4-5-20250929-v1_0"
# MODEL_ID="us.anthropic.claude-3-7-sonnet-20250219-v1_0"
MODEL_ID="gemini-3-pro-preview"

# Paths - Adjust these to your environment
GENERATED_CODE_DIR="${SCRIPT_DIR}/GeneratedCode/${MODEL_ID}"
SCREENSHOT_DIR="${SCRIPT_DIR}/screenshots/${MODEL_ID}"

# Check if generated code directory exists
if [ ! -d "$GENERATED_CODE_DIR" ]; then
    echo "Error: Generated code directory not found: $GENERATED_CODE_DIR"
    echo "Please make sure the model ID is correct and code has been generated."
    exit 1
fi

# Count total .py files
cd "$GENERATED_CODE_DIR"
TOTAL_FILES=$(ls -1 *.py 2>/dev/null | wc -l)

if [ "$TOTAL_FILES" -eq 0 ]; then
    echo "Error: No .py files found in $GENERATED_CODE_DIR"
    exit 1
fi

echo "Total .py files to process: $TOTAL_FILES"
echo "Total GPUs: $TOTAL_GPUS"

# Calculate files per GPU
FILES_PER_GPU=$((TOTAL_FILES / TOTAL_GPUS))
REMAINDER=$((TOTAL_FILES % TOTAL_GPUS))

echo "Files per GPU: $FILES_PER_GPU"
echo "Remainder files: $REMAINDER"
echo ""

# Create output directory (use absolute path)
OUTPUT_BASE_DIR_ABS="${SCRIPT_DIR}/${OUTPUT_BASE_DIR}"
mkdir -p "$OUTPUT_BASE_DIR_ABS"

# Create screenshot directory if it doesn't exist
mkdir -p "$SCREENSHOT_DIR"

# Generate file lists for each GPU
echo "Generating file lists for each GPU..."

# Export variables for Python script (use absolute path)
export OUTPUT_BASE_DIR_ABS
export TOTAL_GPUS
export SCRIPT_DIR
export GENERATED_CODE_DIR

python3 << 'EOF'
import sys
import os
import glob

OUTPUT_BASE_DIR_ABS = os.environ['OUTPUT_BASE_DIR_ABS']
TOTAL_GPUS = int(os.environ['TOTAL_GPUS'])
SCRIPT_DIR = os.environ['SCRIPT_DIR']
GENERATED_CODE_DIR = os.environ['GENERATED_CODE_DIR']

# List all .py files directly
os.chdir(GENERATED_CODE_DIR)
py_files = sorted(glob.glob("*.py"))

total_files = len(py_files)
files_per_gpu = total_files // TOTAL_GPUS
remainder = total_files % TOTAL_GPUS

start_idx = 0
for gpu_id in range(TOTAL_GPUS):
    # Distribute remainder files to first GPUs
    num_files = files_per_gpu + (1 if gpu_id < remainder else 0)
    end_idx = start_idx + num_files

    subset = py_files[start_idx:end_idx]

    # Save subset to text file (use absolute path)
    file_list_path = os.path.join(OUTPUT_BASE_DIR_ABS, f'files_gpu_{gpu_id:02d}.txt')
    with open(file_list_path, 'w') as f:
        for filename in subset:
            f.write(filename + '\n')

    print(f"GPU {gpu_id:02d}: files {start_idx:4d}-{end_idx-1:4d} ({len(subset):3d} files) -> {file_list_path}")
    start_idx = end_idx

print(f"\nAll file lists created in {OUTPUT_BASE_DIR_ABS}/")
EOF

echo ""
echo "Submitting SLURM jobs..."
echo "================================"

# Submit jobs for each GPU
for gpu_id in $(seq 0 $((TOTAL_GPUS - 1))); do
    gpu_id_formatted=$(printf "%02d" $gpu_id)

    # Create individual job script for this GPU (use absolute path)
    JOB_SCRIPT="${OUTPUT_BASE_DIR_ABS}/job_gpu_${gpu_id_formatted}.sh"

    cat > "$JOB_SCRIPT" << 'JOBEOF'
#!/bin/bash
#SBATCH --job-name=sampling_gpu__GPU_ID__
#SBATCH --gpus=1
#SBATCH --account=__ACCOUNT__
#SBATCH --qos=__QOS__
#SBATCH -c __CPUS_PER_GPU__
#SBATCH --mem=__MEM_PER_GPU__
#SBATCH --time=__TIME_LIMIT__
#SBATCH --output=__OUTPUT_BASE_DIR__/slurm_gpu__GPU_ID_FORMATTED___%j.out
#SBATCH --error=__OUTPUT_BASE_DIR__/slurm_gpu__GPU_ID_FORMATTED___%j.err

# Job information
echo "======================================"
echo "Job ID: ${SLURM_JOB_ID}"
echo "GPU ID: __GPU_ID__"
echo "Node: ${SLURM_NODELIST}"
echo "Started at: $(date)"
echo "======================================"
echo ""

# Set environment variables
export CUDA_VISIBLE_DEVICES=0
# NOTE: Adjust Vulkan ICD path for your environment
export VK_ICD_FILENAMES=${HOME}/.local/share/vulkan.idc.d/nvidia_icd.json

# Start Unreal Engine application in the background
# NOTE: Replace with your own Unreal Engine app path and configuration
# Use unique port for each GPU to avoid conflicts (8555 + GPU_ID)
PIXEL_STREAMING_PORT=$((8555 + __GPU_ID__))
echo "Starting Unreal Engine application on port ${PIXEL_STREAMING_PORT}..."

# REPLACE THIS PATH WITH YOUR UNREAL ENGINE BUILD
UNREAL_APP_DIR="${HOME}/VoxelCodeBench/Linux"
cd "${UNREAL_APP_DIR}"
./Sila.sh -AudioMixer -PixelStreamingIP=127.0.0.1 -PixelStreamingPort=${PIXEL_STREAMING_PORT} -graphicsadapter=0 -NoScreenMessages -RenderOffScreen -nosound > /tmp/sila_gpu__GPU_ID__.log 2>&1 &
SILA_PID=$!

echo "Unreal Engine started with PID: ${SILA_PID}"
echo "Waiting 60 seconds for Unreal Engine to initialize..."
sleep 60

# Check if Unreal Engine is still running
if ! ps -p ${SILA_PID} > /dev/null; then
    echo "ERROR: Unreal Engine failed to start or crashed during initialization"
    echo "Check log file: /tmp/sila_gpu__GPU_ID__.log"
    # Show log content for debugging
    echo ""
    echo "======================================"
    echo "Unreal Engine Log Content:"
    echo "======================================"
    if [ -f /tmp/sila_gpu__GPU_ID__.log ]; then
        cat /tmp/sila_gpu__GPU_ID__.log
    else
        echo "Log file not found: /tmp/sila_gpu__GPU_ID__.log"
    fi
    echo "======================================"
    exit 1
fi

echo "Unreal Engine is running, proceeding with tasks..."
echo ""

# Change to script directory
cd __SCRIPT_DIR__

# Read file list
FILE_LIST="__OUTPUT_BASE_DIR__/files_gpu___GPU_ID_FORMATTED__.txt"
mapfile -t FILES < "$FILE_LIST"

echo "Processing ${#FILES[@]} files..."
echo ""

# Execute Python script for this GPU's subset
python << 'PYEOF'
import sys
import os
import time
import asyncio
from pathlib import Path

# Import from the original script
sys.path.insert(0, '__SCRIPT_DIR__')
from runner import run_single_test_async
from __PYTHON_MODULE__ import clean_level, execute_with_subprocess

# Configuration
MODEL_ID = "__MODEL_ID__"
GENERATED_CODE_DIR = Path("__GENERATED_CODE_DIR__")
FILE_LIST_PATH = "__OUTPUT_BASE_DIR__/files_gpu___GPU_ID_FORMATTED__.txt"
GPU_ID = __GPU_ID__

# Read file list
with open(FILE_LIST_PATH, 'r') as f:
    py_files = [line.strip() for line in f if line.strip()]

print(f"GPU {GPU_ID}: Processing {len(py_files)} files")
print("")

successful = 0
failed = 0
start_time = time.time()

for i, filename in enumerate(py_files):
    print(i, filename)
    task_id = filename.replace(".py", "")
    py_file_path = GENERATED_CODE_DIR / filename

    print(f"\n[{i+1}/{len(py_files)}] Processing: {filename}")
    print(f"Task ID: {task_id}")

    # Execute the code file
    print(f"Executing: {py_file_path}")
    py_file_resolved = py_file_path.resolve()
    asyncio.run(run_single_test_async(py_file_resolved))

    # Wait for execution to complete
    time.sleep(3)

    # Take screenshot
    print(f"Taking screenshot for {task_id}...")
    screenshot_path = "__SCREENSHOT_DIR__/" + task_id + ".png"
    screenshot_code = f'''import time;import unreal_runtime as ur;path = ur.TakeScreenshot("{screenshot_path}");print(f"Screenshot saved at: {{path}}")'''
    execute_with_subprocess(screenshot_code)

    # Wait between executions
    time.sleep(3)

    # Clean the level
    print(f"Cleaning level...")
    clean_level()
    time.sleep(3)

    successful += 1
    print(f"[✅] Task {task_id} completed successfully")

elapsed_time = time.time() - start_time

print(f"\n{'='*60}")
print(f"GPU {GPU_ID} SUMMARY:")
print(f"Completed in {elapsed_time:.2f} seconds ({elapsed_time/3600:.2f} hours)")
print(f"Successful: {successful}/{len(py_files)}")
print(f"Failed: {failed}/{len(py_files)}")
print(f"{'='*60}\n")
PYEOF

# Clean up: Kill the Unreal Engine process
echo ""
echo "Cleaning up: Stopping Unreal Engine (PID: ${SILA_PID})..."
kill ${SILA_PID} 2>/dev/null || echo "Unreal Engine process already terminated"
wait ${SILA_PID} 2>/dev/null

# Show log content for debugging
echo ""
echo "======================================"
echo "Unreal Engine Log Content:"
echo "======================================"
if [ -f /tmp/sila_gpu__GPU_ID__.log ]; then
    cat /tmp/sila_gpu__GPU_ID__.log
else
    echo "Log file not found: /tmp/sila_gpu__GPU_ID__.log"
fi
echo "======================================"

echo ""
echo "======================================"
echo "Finished at: $(date)"
echo "======================================"
JOBEOF

    # Replace placeholders in job script
    PYTHON_MODULE="${PYTHON_SCRIPT%.py}"  # Remove .py extension for import
    sed -i "s|__GPU_ID__|${gpu_id}|g" "$JOB_SCRIPT"
    sed -i "s|__GPU_ID_FORMATTED__|${gpu_id_formatted}|g" "$JOB_SCRIPT"
    sed -i "s|__ACCOUNT__|${ACCOUNT}|g" "$JOB_SCRIPT"
    sed -i "s|__QOS__|${QOS}|g" "$JOB_SCRIPT"
    sed -i "s|__CPUS_PER_GPU__|${CPUS_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__MEM_PER_GPU__|${MEM_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__TIME_LIMIT__|${TIME_LIMIT}|g" "$JOB_SCRIPT"
    sed -i "s|__OUTPUT_BASE_DIR__|${OUTPUT_BASE_DIR_ABS}|g" "$JOB_SCRIPT"
    sed -i "s|__SCRIPT_DIR__|${SCRIPT_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__MODEL_ID__|${MODEL_ID}|g" "$JOB_SCRIPT"
    sed -i "s|__GENERATED_CODE_DIR__|${GENERATED_CODE_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__SCREENSHOT_DIR__|${SCREENSHOT_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__PYTHON_MODULE__|${PYTHON_MODULE}|g" "$JOB_SCRIPT"

    # Make job script executable
    chmod +x "$JOB_SCRIPT"

    # Submit the job
    JOB_ID=$(sbatch "$JOB_SCRIPT" | awk '{print $4}')
    echo "Submitted GPU ${gpu_id_formatted}: Job ID ${JOB_ID}"

    # Small delay between submissions to avoid overwhelming the scheduler
    sleep 0.5
done

echo ""
echo "================================"
echo "All ${TOTAL_GPUS} jobs submitted!"
echo "================================"
echo ""
echo "Monitor jobs with:"
echo "  squeue -u \$USER"
echo ""
echo "Check outputs in:"
echo "  ${OUTPUT_BASE_DIR}/"
echo ""
echo "Screenshots will be saved to:"
echo "  ${SCREENSHOT_DIR}/"
echo ""
echo "Cancel all jobs with:"
echo "  scancel -u \$USER"
echo ""
echo "Check progress of a specific job:"
echo "  tail -f ${OUTPUT_BASE_DIR}/slurm_gpu00_*.out"
echo ""
#!/bin/bash
#
# SLURM Distributed VoxelCodeBench Sampling Script
# Distributes code execution/screenshot tasks across 32 GPUs
#

# Configuration
TOTAL_GPUS=32
SCRIPT_DIR="/storage/home/fbordes/PixelStreamingInfrastructure/SignallingWebServer/Public"
PYTHON_SCRIPT="VoxelCodeBench_Sampling.py"
OUTPUT_BASE_DIR="sampling_distributed"

# SLURM Configuration - Adjust these based on your cluster setup
ACCOUNT="synthetic-data"
QOS="l40s_lowest"
TIME_LIMIT="72:00:00"    # Maximum time per job (72 hours for execution)
MEM_PER_GPU="32G"          # All available memory
CPUS_PER_GPU=32          # CPU cores per GPU

# Model Configuration - Change this to your model ID
# MODEL_ID="us.anthropic.claude-sonnet-4-5-20250929-v1_0"
# MODEL_ID="us.anthropic.claude-3-7-sonnet-20250219-v1_0"
MODEL_ID="gemini-3-pro-preview"

# Paths
GENERATED_CODE_DIR="${SCRIPT_DIR}/GeneratedCode/${MODEL_ID}"
SCREENSHOT_DIR="/checkpoint/srai/fbordes/VoxelCodeBench/${MODEL_ID}"

# Check if generated code directory exists
if [ ! -d "$GENERATED_CODE_DIR" ]; then
    echo "Error: Generated code directory not found: $GENERATED_CODE_DIR"
    echo "Please make sure the model ID is correct and code has been generated."
    exit 1
fi

# Count total .py files
cd "$GENERATED_CODE_DIR"
TOTAL_FILES=$(ls -1 *.py 2>/dev/null | wc -l)

if [ "$TOTAL_FILES" -eq 0 ]; then
    echo "Error: No .py files found in $GENERATED_CODE_DIR"
    exit 1
fi

echo "Total .py files to process: $TOTAL_FILES"
echo "Total GPUs: $TOTAL_GPUS"

# Calculate files per GPU
FILES_PER_GPU=$((TOTAL_FILES / TOTAL_GPUS))
REMAINDER=$((TOTAL_FILES % TOTAL_GPUS))

echo "Files per GPU: $FILES_PER_GPU"
echo "Remainder files: $REMAINDER"
echo ""

# Create output directory (use absolute path)
OUTPUT_BASE_DIR_ABS="${SCRIPT_DIR}/${OUTPUT_BASE_DIR}"
mkdir -p "$OUTPUT_BASE_DIR_ABS"

# Create screenshot directory if it doesn't exist
mkdir -p "$SCREENSHOT_DIR"

# Generate file lists for each GPU
echo "Generating file lists for each GPU..."

# Export variables for Python script (use absolute path)
export OUTPUT_BASE_DIR_ABS
export TOTAL_GPUS
export SCRIPT_DIR
export GENERATED_CODE_DIR

python3 << 'EOF'
import sys
import os
import glob

OUTPUT_BASE_DIR_ABS = os.environ['OUTPUT_BASE_DIR_ABS']
TOTAL_GPUS = int(os.environ['TOTAL_GPUS'])
SCRIPT_DIR = os.environ['SCRIPT_DIR']
GENERATED_CODE_DIR = os.environ['GENERATED_CODE_DIR']

# List all .py files directly
os.chdir(GENERATED_CODE_DIR)
py_files = sorted(glob.glob("*.py"))

total_files = len(py_files)
files_per_gpu = total_files // TOTAL_GPUS
remainder = total_files % TOTAL_GPUS

start_idx = 0
for gpu_id in range(TOTAL_GPUS):
    # Distribute remainder files to first GPUs
    num_files = files_per_gpu + (1 if gpu_id < remainder else 0)
    end_idx = start_idx + num_files

    subset = py_files[start_idx:end_idx]

    # Save subset to text file (use absolute path)
    file_list_path = os.path.join(OUTPUT_BASE_DIR_ABS, f'files_gpu_{gpu_id:02d}.txt')
    with open(file_list_path, 'w') as f:
        for filename in subset:
            f.write(filename + '\n')

    print(f"GPU {gpu_id:02d}: files {start_idx:4d}-{end_idx-1:4d} ({len(subset):3d} files) -> {file_list_path}")
    start_idx = end_idx

print(f"\nAll file lists created in {OUTPUT_BASE_DIR_ABS}/")
EOF

echo ""
echo "Submitting SLURM jobs..."
echo "================================"

# Submit jobs for each GPU
for gpu_id in $(seq 0 $((TOTAL_GPUS - 1))); do
    gpu_id_formatted=$(printf "%02d" $gpu_id)

    # Create individual job script for this GPU (use absolute path)
    JOB_SCRIPT="${OUTPUT_BASE_DIR_ABS}/job_gpu_${gpu_id_formatted}.sh"

    cat > "$JOB_SCRIPT" << 'JOBEOF'
#!/bin/bash
#SBATCH --job-name=sampling_gpu__GPU_ID__
#SBATCH --gpus=1
#SBATCH --account=__ACCOUNT__
#SBATCH --qos=__QOS__
#SBATCH -c __CPUS_PER_GPU__
#SBATCH --mem=__MEM_PER_GPU__
#SBATCH --time=__TIME_LIMIT__
#SBATCH --output=__OUTPUT_BASE_DIR__/slurm_gpu__GPU_ID_FORMATTED___%j.out
#SBATCH --error=__OUTPUT_BASE_DIR__/slurm_gpu__GPU_ID_FORMATTED___%j.err

# Job information
echo "======================================"
echo "Job ID: ${SLURM_JOB_ID}"
echo "GPU ID: __GPU_ID__"
echo "Node: ${SLURM_NODELIST}"
echo "Started at: $(date)"
echo "======================================"
echo ""

# Set environment variables
export CUDA_VISIBLE_DEVICES=0
export VK_ICD_FILENAMES=/home/fbordes/.local/share/vulkan.idc.d/nvidia_icd.json

# Start Sila.sh (Unreal Engine application) in the background
# Use unique port for each GPU to avoid conflicts (8555 + GPU_ID)
PIXEL_STREAMING_PORT=$((8555 + __GPU_ID__))
echo "Starting Sila.sh (Unreal Engine application) on port ${PIXEL_STREAMING_PORT}..."
cd /home/fbordes/VoxelCodeBench/Linux
./Sila.sh -AudioMixer -PixelStreamingIP=127.0.0.1 -PixelStreamingPort=${PIXEL_STREAMING_PORT} -graphicsadapter=0 -NoScreenMessages -RenderOffScreen -nosound > /tmp/sila_gpu__GPU_ID__.log 2>&1 &
SILA_PID=$!

echo "Sila.sh started with PID: ${SILA_PID}"
echo "Waiting 60 seconds for Unreal Engine to initialize..."
sleep 60

# Check if Sila.sh is still running
if ! ps -p ${SILA_PID} > /dev/null; then
    echo "ERROR: Sila.sh failed to start or crashed during initialization"
    echo "Check log file: /tmp/sila_gpu__GPU_ID__.log"
    # Show Sila.sh log content for debugging
    echo ""
    echo "======================================"
    echo "Sila.sh Log Content:"
    echo "======================================"
    if [ -f /tmp/sila_gpu__GPU_ID__.log ]; then
        cat /tmp/sila_gpu__GPU_ID__.log
    else
        echo "Log file not found: /tmp/sila_gpu__GPU_ID__.log"
    fi
    echo "======================================"
    exit 1
fi

echo "Sila.sh is running, proceeding with tasks..."
echo ""

# Change to script directory
cd __SCRIPT_DIR__

# Read file list
FILE_LIST="__OUTPUT_BASE_DIR__/files_gpu___GPU_ID_FORMATTED__.txt"
mapfile -t FILES < "$FILE_LIST"

echo "Processing ${#FILES[@]} files..."
echo ""

# Execute Python script for this GPU's subset
python << 'PYEOF'
import sys
import os
import time
import asyncio
from pathlib import Path

# Import from the original script
sys.path.insert(0, '__SCRIPT_DIR__')
from runner import run_single_test_async
from __PYTHON_MODULE__ import clean_level, execute_with_subprocess

# Configuration
MODEL_ID = "__MODEL_ID__"
GENERATED_CODE_DIR = Path("__GENERATED_CODE_DIR__")
FILE_LIST_PATH = "__OUTPUT_BASE_DIR__/files_gpu___GPU_ID_FORMATTED__.txt"
GPU_ID = __GPU_ID__

# Read file list
with open(FILE_LIST_PATH, 'r') as f:
    py_files = [line.strip() for line in f if line.strip()]

print(f"GPU {GPU_ID}: Processing {len(py_files)} files")
print("")

successful = 0
failed = 0
start_time = time.time()

for i, filename in enumerate(py_files):
    print(i, filename)
    task_id = filename.replace(".py", "")
    py_file_path = GENERATED_CODE_DIR / filename

    print(f"\n[{i+1}/{len(py_files)}] Processing: {filename}")
    print(f"Task ID: {task_id}")

    # Execute the code file
    print(f"Executing: {py_file_path}")
    py_file_resolved = py_file_path.resolve()
    asyncio.run(run_single_test_async(py_file_resolved))

    # Wait for execution to complete
    time.sleep(3)

    # Take screenshot
    print(f"Taking screenshot for {task_id}...")
    # screenshot_code = f'''import time;import unreal_runtime as ur;path = ur.TakeScreenshot("{task_id}");print(f"Screenshot saved at: {{path}}")'''
    screenshot_code = '''import time;import unreal_runtime as ur;path = ur.TakeScreenshot("task_id");print(f"Screenshot saved at: {path}")'''.replace("task_id", "/checkpoint/srai/fbordes/VoxelCodeBench/" + MODEL_ID + "/" + task_id + ".png")
    execute_with_subprocess(screenshot_code)

    # Wait between executions
    time.sleep(3)

    # Clean the level
    print(f"Cleaning level...")
    clean_level()
    time.sleep(3)

    successful += 1
    print(f"[✅] Task {task_id} completed successfully")

elapsed_time = time.time() - start_time

print(f"\n{'='*60}")
print(f"GPU {GPU_ID} SUMMARY:")
print(f"Completed in {elapsed_time:.2f} seconds ({elapsed_time/3600:.2f} hours)")
print(f"Successful: {successful}/{len(py_files)}")
print(f"Failed: {failed}/{len(py_files)}")
print(f"{'='*60}\n")
PYEOF

# Clean up: Kill the Sila.sh process
echo ""
echo "Cleaning up: Stopping Sila.sh (PID: ${SILA_PID})..."
kill ${SILA_PID} 2>/dev/null || echo "Sila.sh process already terminated"
wait ${SILA_PID} 2>/dev/null

# Show Sila.sh log content for debugging
echo ""
echo "======================================"
echo "Sila.sh Log Content:"
echo "======================================"
if [ -f /tmp/sila_gpu__GPU_ID__.log ]; then
    cat /tmp/sila_gpu__GPU_ID__.log
else
    echo "Log file not found: /tmp/sila_gpu__GPU_ID__.log"
fi
echo "======================================"

echo ""
echo "======================================"
echo "Finished at: $(date)"
echo "======================================"
JOBEOF

    # Replace placeholders in job script
    PYTHON_MODULE="${PYTHON_SCRIPT%.py}"  # Remove .py extension for import
    sed -i "s|__GPU_ID__|${gpu_id}|g" "$JOB_SCRIPT"
    sed -i "s|__GPU_ID_FORMATTED__|${gpu_id_formatted}|g" "$JOB_SCRIPT"
    sed -i "s|__ACCOUNT__|${ACCOUNT}|g" "$JOB_SCRIPT"
    sed -i "s|__QOS__|${QOS}|g" "$JOB_SCRIPT"
    sed -i "s|__CPUS_PER_GPU__|${CPUS_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__MEM_PER_GPU__|${MEM_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__TIME_LIMIT__|${TIME_LIMIT}|g" "$JOB_SCRIPT"
    sed -i "s|__OUTPUT_BASE_DIR__|${OUTPUT_BASE_DIR_ABS}|g" "$JOB_SCRIPT"
    sed -i "s|__SCRIPT_DIR__|${SCRIPT_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__MODEL_ID__|${MODEL_ID}|g" "$JOB_SCRIPT"
    sed -i "s|__GENERATED_CODE_DIR__|${GENERATED_CODE_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__PYTHON_MODULE__|${PYTHON_MODULE}|g" "$JOB_SCRIPT"

    # Make job script executable
    chmod +x "$JOB_SCRIPT"

    # Submit the job
    JOB_ID=$(sbatch "$JOB_SCRIPT" | awk '{print $4}')
    echo "Submitted GPU ${gpu_id_formatted}: Job ID ${JOB_ID}"

    # Small delay between submissions to avoid overwhelming the scheduler
    sleep 0.5
done

echo ""
echo "================================"
echo "All ${TOTAL_GPUS} jobs submitted!"
echo "================================"
echo ""
echo "Monitor jobs with:"
echo "  squeue -u \$USER"
echo ""
echo "Check outputs in:"
echo "  ${OUTPUT_BASE_DIR}/"
echo ""
echo "Screenshots will be saved to:"
echo "  ${SCREENSHOT_DIR}/"
echo ""
echo "Cancel all jobs with:"
echo "  scancel -u \$USER"
echo ""
echo "Check progress of a specific job:"
echo "  tail -f ${OUTPUT_BASE_DIR}/slurm_gpu00_*.out"
echo ""
