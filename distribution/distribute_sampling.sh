#!/bin/bash
#
# SLURM Distributed VoxelCodeBench Sampling Script
# Distributes code execution/screenshot tasks across multiple GPUs
#
# NOTE: This script is Meta-specific and requires internal infrastructure (SLURM cluster, internal paths, Sila.sh app).
# For external users: Adapt this script to your own distributed computing environment or run tasks sequentially.

# Get script directory and repo root
SCRIPT_DIR=$(dirname "$(realpath "$0")")
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
SCRIPTS_DIR="${REPO_ROOT}/scripts"

# Load configuration from config.yaml using Python
echo "Loading configuration from config.yaml..."
eval "$(python3 "${SCRIPTS_DIR}/config_loader.py")"

# Configuration from config.yaml (with command-line overrides if needed)
TOTAL_GPUS="${SLURM_TOTAL_GPUS:-32}"
PYTHON_SCRIPT="${SCRIPTS_DIR}/generate_images.py"
PYTHON_MODULE="VoxelCodeBench_Sampling"

# SLURM Configuration from config
ACCOUNT="${SLURM_ACCOUNT:-synthetic-data}"
QOS="${SLURM_QOS:-l40s_lowest}"
TIME_LIMIT="${SLURM_TIME_LIMIT:-72:00:00}"
MEM_PER_GPU="${SLURM_MEM_PER_GPU:-32G}"
CPUS_PER_GPU="${SLURM_CPUS_PER_GPU:-32}"

# Model Configuration from config
# MODEL_ID is set by config_loader.py

# Paths from config
OUTPUT_BASE_DIR="${OUTPUT_BASE_DIR:-sampling_distributed}"
GENERATED_CODE_DIR="${SCRIPT_DIR}/codes/${MODEL_ID}"
SCREENSHOT_DIR="${SCRIPT_DIR}/screenshots/${MODEL_ID}"
LOGS_DIR="${SCRIPT_DIR}/${OUTPUT_BASE_DIR}/logs/${MODEL_ID}"

# Unreal Engine Configuration from config
UNREAL_APP_DIR="${UNREAL_APP_DIR:-${HOME}/VoxelCodeBench/Linux}"
UE_INIT_WAIT_TIME="${UE_INIT_WAIT_TIME:-60}"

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

# Create screenshot directory if it doesn't exist
mkdir -p "$SCREENSHOT_DIR"

# Create logs directory if it doesn't exist
mkdir -p "$LOGS_DIR"

# Generate file lists for each GPU
echo "Generating file lists for each GPU..."

# Export variables for Python script (use absolute path)
export LOGS_DIR
export TOTAL_GPUS
export SCRIPT_DIR
export GENERATED_CODE_DIR

python3 << 'EOF'
import sys
import os
import glob

LOGS_DIR = os.environ['LOGS_DIR']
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
    file_list_path = os.path.join(LOGS_DIR, f'files_gpu_{gpu_id:02d}.txt')
    with open(file_list_path, 'w') as f:
        for filename in subset:
            f.write(filename + '\n')

    print(f"GPU {gpu_id:02d}: files {start_idx:4d}-{end_idx-1:4d} ({len(subset):3d} files) -> {file_list_path}")
    start_idx = end_idx

print(f"\nAll file lists created in {LOGS_DIR}/")
EOF

echo ""
echo "Submitting SLURM jobs..."
echo "================================"

# Submit jobs for each GPU
for gpu_id in $(seq 0 $((TOTAL_GPUS - 1))); do
    gpu_id_formatted=$(printf "%02d" $gpu_id)

    # Create individual job script for this GPU (use absolute path)
    JOB_SCRIPT="${LOGS_DIR}/job_gpu_${gpu_id_formatted}.sh"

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

# Start Unreal Engine application using the start_sila.sh script
# NOTE: Replace UNREAL_APP_DIR with your own Unreal Engine app path
UNREAL_APP_DIR="${HOME}/VoxelCodeBench/Linux"
SILA_LOG_FILE="/tmp/sila_gpu___GPU_ID__.log"

echo "Starting Unreal Engine using start_sila.sh..."
source __SCRIPT_DIR__/start_sila.sh \
    --gpu-id __GPU_ID__ \
    --unreal-app-dir "${UNREAL_APP_DIR}" \
    --log-file "${SILA_LOG_FILE}" \
    --wait-time 60 \
    --background

# SILA_PID is exported by start_sila.sh
echo "Unreal Engine is running with PID: ${SILA_PID}, proceeding with tasks..."
echo ""

# Change to script directory
cd __SCRIPT_DIR__

# Execute Python script for this GPU's subset
python __SCRIPTS_DIR__/generate_images.py \
    --scripts-dir "__SCRIPTS_DIR__" \
    --python-module "__PYTHON_MODULE__" \
    --model-id "__MODEL_ID__" \
    --generated-code-dir "__GENERATED_CODE_DIR__" \
    --file-list-path "__OUTPUT_BASE_DIR__/files_gpu___GPU_ID_FORMATTED__.txt" \
    --gpu-id __GPU_ID__ \
    --screenshot-dir "__SCREENSHOT_DIR__"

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
    # Extract just the module name (basename without .py extension)
    PYTHON_MODULE=$(basename "${PYTHON_SCRIPT%.py}")
    SCRIPTS_DIR_ABS=$(realpath "${SCRIPTS_DIR}")
    sed -i "s|__GPU_ID__|${gpu_id}|g" "$JOB_SCRIPT"
    sed -i "s|__GPU_ID_FORMATTED__|${gpu_id_formatted}|g" "$JOB_SCRIPT"
    sed -i "s|__ACCOUNT__|${ACCOUNT}|g" "$JOB_SCRIPT"
    sed -i "s|__QOS__|${QOS}|g" "$JOB_SCRIPT"
    sed -i "s|__CPUS_PER_GPU__|${CPUS_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__MEM_PER_GPU__|${MEM_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__TIME_LIMIT__|${TIME_LIMIT}|g" "$JOB_SCRIPT"
    sed -i "s|__OUTPUT_BASE_DIR__|${LOGS_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__SCRIPT_DIR__|${SCRIPT_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__SCRIPTS_DIR__|${SCRIPTS_DIR_ABS}|g" "$JOB_SCRIPT"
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
echo "  ${LOGS_DIR}/"
echo ""
echo "Screenshots will be saved to:"
echo "  ${SCREENSHOT_DIR}/"
echo ""
echo "Cancel all jobs with:"
echo "  scancel -u \$USER"
echo ""
echo "Check progress of a specific job:"
echo "  tail -f ${LOGS_DIR}/slurm_gpu00_*.out"
echo ""
