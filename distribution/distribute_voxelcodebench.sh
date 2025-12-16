#!/bin/bash
#
# SLURM Distributed VoxelCodeBench Code Generation Script
# Distributes LLM code generation tasks across multiple GPUs
#
# NOTE: This script is Meta-specific and requires internal infrastructure (SLURM cluster).
# For external users: Adapt this script to your own distributed computing environment or run tasks sequentially.

# Get script directory and repo root
SCRIPT_DIR=$(dirname "$(realpath "$0")")
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
SCRIPTS_DIR="${REPO_ROOT}/scripts"
PYTHON_SCRIPT="${SCRIPTS_DIR}/generate_code.py"
OUTPUT_BASE_DIR="generated_code_distributed"

# Load configuration from config.yaml using Python
echo "Loading configuration from config.yaml..."
eval "$(python3 "${SCRIPTS_DIR}/config_loader.py")"

# Configuration from config.yaml (with command-line overrides if needed)
TOTAL_GPUS="${SLURM_TOTAL_GPUS:-2}"

# SLURM Configuration from config
ACCOUNT="${SLURM_ACCOUNT:-synthetic-data}"
QOS="${SLURM_QOS:-l40s_lowest}"
TIME_LIMIT="${SLURM_TIME_LIMIT:-24:00:00}"
MEM_PER_GPU="${SLURM_MEM_PER_GPU:-32G}"
CPUS_PER_GPU="${SLURM_CPUS_PER_GPU:-32}"

# Model Configuration from config
# MODEL_ID and PROVIDER are set by config_loader.py
MAX_CONCURRENT="${MAX_CONCURRENT:-2}"

# Paths from config
TASK_FILE="${TASK_FILE:-${REPO_ROOT}/benchmarks/voxelcodebench_final_tasks.json}"
OUTPUT_CODE_DIR="${SCRIPT_DIR}/GeneratedCode/${MODEL_ID}"

# Check if task file exists
if [ ! -f "$TASK_FILE" ]; then
    echo "Error: Task file not found: $TASK_FILE"
    exit 1
fi

# Count total tasks
TOTAL_TASKS=$(jq length "$TASK_FILE")

if [ "$TOTAL_TASKS" -eq 0 ]; then
    echo "Error: No tasks found in $TASK_FILE"
    exit 1
fi

echo "Total tasks to process: $TOTAL_TASKS"
echo "Total GPUs: $TOTAL_GPUS"

# Calculate tasks per GPU
TASKS_PER_GPU=$((TOTAL_TASKS / TOTAL_GPUS))
REMAINDER=$((TOTAL_TASKS % TOTAL_GPUS))

echo "Tasks per GPU: $TASKS_PER_GPU"
echo "Remainder tasks: $REMAINDER"
echo ""

# Create output directory (use absolute path)
OUTPUT_BASE_DIR_ABS="${SCRIPT_DIR}/${OUTPUT_BASE_DIR}"
mkdir -p "$OUTPUT_BASE_DIR_ABS"

# Create output code directory
mkdir -p "$OUTPUT_CODE_DIR"

# Generate task lists for each GPU
echo "Generating task lists for each GPU..."

# Export variables for Python script
export OUTPUT_BASE_DIR_ABS
export TOTAL_GPUS
export SCRIPT_DIR
export TASK_FILE

python3 << 'EOF'
import sys
import os
import json

OUTPUT_BASE_DIR_ABS = os.environ['OUTPUT_BASE_DIR_ABS']
TOTAL_GPUS = int(os.environ['TOTAL_GPUS'])
SCRIPT_DIR = os.environ['SCRIPT_DIR']
TASK_FILE = os.environ['TASK_FILE']

# Load tasks
with open(TASK_FILE, 'r') as f:
    tasks = json.load(f)

total_tasks = len(tasks)
tasks_per_gpu = total_tasks // TOTAL_GPUS
remainder = total_tasks % TOTAL_GPUS

start_idx = 0
for gpu_id in range(TOTAL_GPUS):
    # Distribute remainder tasks to first GPUs
    num_tasks = tasks_per_gpu + (1 if gpu_id < remainder else 0)
    end_idx = start_idx + num_tasks

    subset = tasks[start_idx:end_idx]

    # Save subset to JSON file
    task_list_path = os.path.join(OUTPUT_BASE_DIR_ABS, f'tasks_gpu_{gpu_id:02d}.json')
    with open(task_list_path, 'w') as f:
        json.dump(subset, f, indent=2)

    print(f"GPU {gpu_id:02d}: tasks {start_idx:4d}-{end_idx-1:4d} ({len(subset):3d} tasks) -> {task_list_path}")
    start_idx = end_idx

print(f"\nAll task lists created in {OUTPUT_BASE_DIR_ABS}/")
EOF

echo ""
echo "Submitting SLURM jobs..."
echo "================================"

# Submit jobs for each GPU
for gpu_id in $(seq 0 $((TOTAL_GPUS - 1))); do
    gpu_id_formatted=$(printf "%02d" $gpu_id)

    # Create individual job script for this GPU
    JOB_SCRIPT="${OUTPUT_BASE_DIR_ABS}/job_gpu_${gpu_id_formatted}.sh"

    cat > "$JOB_SCRIPT" << 'JOBEOF'
#!/bin/bash
#SBATCH --job-name=voxel_gen_gpu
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

# Set the API path for VoxelCodeBench
# This ensures the model can load all API files from api/api_voxelcodebench
export VOXEL_API_PATH="__REPO_ROOT__/api/api_voxelcodebench"

# Change to script directory
cd __SCRIPT_DIR__

# Task file for this GPU
TASK_FILE_GPU="__OUTPUT_BASE_DIR__/tasks_gpu___GPU_ID_FORMATTED__.json"

echo "Processing tasks from: ${TASK_FILE_GPU}"
echo ""

# Run code generation for this GPU's task subset
python __PYTHON_SCRIPT__ \
    --provider __PROVIDER__ \
    --model-names __MODEL_ID__ \
    --output-dir __OUTPUT_CODE_DIR__ \
    --max-concurrent __MAX_CONCURRENT__ \
    --task-file "${TASK_FILE_GPU}"

echo ""
echo "======================================"
echo "Finished at: $(date)"
echo "======================================"
JOBEOF

    # Replace placeholders in job script
    sed -i "s|__GPU_ID__|${gpu_id}|g" "$JOB_SCRIPT"
    sed -i "s|__GPU_ID_FORMATTED__|${gpu_id_formatted}|g" "$JOB_SCRIPT"
    sed -i "s|__ACCOUNT__|${ACCOUNT}|g" "$JOB_SCRIPT"
    sed -i "s|__QOS__|${QOS}|g" "$JOB_SCRIPT"
    sed -i "s|__CPUS_PER_GPU__|${CPUS_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__MEM_PER_GPU__|${MEM_PER_GPU}|g" "$JOB_SCRIPT"
    sed -i "s|__TIME_LIMIT__|${TIME_LIMIT}|g" "$JOB_SCRIPT"
    sed -i "s|__OUTPUT_BASE_DIR__|${OUTPUT_BASE_DIR_ABS}|g" "$JOB_SCRIPT"
    sed -i "s|__SCRIPT_DIR__|${SCRIPT_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__REPO_ROOT__|${REPO_ROOT}|g" "$JOB_SCRIPT"
    sed -i "s|__MODEL_ID__|${MODEL_ID}|g" "$JOB_SCRIPT"
    sed -i "s|__OUTPUT_CODE_DIR__|${OUTPUT_CODE_DIR}|g" "$JOB_SCRIPT"
    sed -i "s|__PYTHON_SCRIPT__|${PYTHON_SCRIPT}|g" "$JOB_SCRIPT"
    sed -i "s|__PROVIDER__|${PROVIDER}|g" "$JOB_SCRIPT"
    sed -i "s|__MAX_CONCURRENT__|${MAX_CONCURRENT}|g" "$JOB_SCRIPT"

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
echo "Generated code will be saved to:"
echo "  ${OUTPUT_CODE_DIR}/"
echo ""
echo "Cancel all jobs with:"
echo "  scancel -u \$USER"
echo ""
echo "Check progress of a specific job:"
echo "  tail -f ${OUTPUT_BASE_DIR}/slurm_gpu00_*.out"
echo ""
