#!/bin/bash
#
# SLURM Distributed VoxelCodeBench Code Generation Script
# Distributes LLM code generation tasks across multiple GPUs
#
# NOTE: This script is Meta-specific and requires internal infrastructure (SLURM cluster).
# For external users: Adapt this script to your own distributed computing environment or run tasks sequentially.

# Configuration
TOTAL_GPUS=30
SCRIPT_DIR=$(dirname "$(realpath "$0")")
PYTHON_SCRIPT="VoxelCodeBench_OnlyModels.py"
OUTPUT_BASE_DIR="generated_code_distributed"
TASK_FILE="${SCRIPT_DIR}/voxelcodebench_final_tasks.json"

# SLURM Configuration - Adjust these based on your cluster setup
ACCOUNT="synthetic-data"
QOS="l40s_lowest"
TIME_LIMIT="48:00:00"    # Maximum time per job (48 hours for generation)
MEM_PER_GPU="32G"        # All available memory
CPUS_PER_GPU=32          # CPU cores per GPU

# Model Configuration - Change this to your model ID
# MODEL_ID="us.anthropic.claude-sonnet-4-5-20250929-v1:0"
# MODEL_ID="us.anthropic.claude-3-7-sonnet-20250219-v1:0"
MODEL_ID="us.anthropic.claude-3-5-haiku-20241022-v1:0"

# Provider Configuration
PROVIDER="bedrock"  # bedrock, gemini, or openai
MAX_CONCURRENT=2    # Max concurrent API requests per GPU

# Paths
OUTPUT_CODE_DIR="${SCRIPT_DIR}/codes/${MODEL_ID}"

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
#SBATCH --job-name=voxel_gen_gpu__GPU_ID__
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
#!/bin/bash
#
# SLURM Distributed VoxelCodeBench Script
# Distributes code generation tasks across 32 GPUs
#

# Configuration
TOTAL_GPUS=32
SCRIPT_DIR="/storage/home/fbordes/PixelStreamingInfrastructure/SignallingWebServer/Public"
PYTHON_SCRIPT="VoxelCodeBench_OnlyModels.py"
TASKS_JSON="voxelcodebench_final_tasks.json"
OUTPUT_BASE_DIR="codes_distributed"

# SLURM Configuration - Adjust these based on your cluster setup
PARTITION="gpu"          # Change to your GPU partition name
TIME_LIMIT="24:00:00"    # Maximum time per job
MEM_PER_GPU="32G"        # Memory per GPU
CPUS_PER_GPU=4           # CPU cores per GPU

# Model Configuration
MODEL_NAME="us.anthropic.claude-sonnet-4-5-20250929-v1:0"
PROVIDER="bedrock"
MAX_CONCURRENT=1         # Concurrent requests per GPU to avoid throttling

# Calculate number of tasks
cd "$SCRIPT_DIR"
TOTAL_TASKS=$(python3 -c "import json; f=open('$TASKS_JSON'); tasks=json.load(f); print(len(tasks))")
echo "Total tasks to distribute: $TOTAL_TASKS"
echo "Total GPUs: $TOTAL_GPUS"

# Calculate tasks per GPU
TASKS_PER_GPU=$((TOTAL_TASKS / TOTAL_GPUS))
REMAINDER=$((TOTAL_TASKS % TOTAL_GPUS))

echo "Tasks per GPU: $TASKS_PER_GPU"
echo "Remainder tasks: $REMAINDER"
echo ""

# Create output directory
mkdir -p "$OUTPUT_BASE_DIR"

# Generate individual task subsets
echo "Generating task subsets for each GPU..."
python3 << 'EOF'
import json
import sys
import os

TASKS_JSON = os.environ['TASKS_JSON']
OUTPUT_BASE_DIR = os.environ['OUTPUT_BASE_DIR']
TOTAL_GPUS = int(os.environ['TOTAL_GPUS'])

with open(TASKS_JSON, 'r') as f:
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
    subset_file = os.path.join(OUTPUT_BASE_DIR, f'tasks_gpu_{gpu_id:02d}.json')
    with open(subset_file, 'w') as f:
        json.dump(subset, f, indent=2)

    print(f"GPU {gpu_id:02d}: tasks {start_idx:4d}-{end_idx-1:4d} ({len(subset):3d} tasks) -> {subset_file}")
    start_idx = end_idx

print(f"\nAll task subsets created in {OUTPUT_BASE_DIR}/")
EOF

echo ""
echo "Submitting SLURM jobs..."
echo "================================"

# Submit jobs for each GPU
for gpu_id in $(seq 0 $((TOTAL_GPUS - 1))); do
    gpu_id_formatted=$(printf "%02d" $gpu_id)

    # Create individual job script for this GPU
    JOB_SCRIPT="${OUTPUT_BASE_DIR}/job_gpu_${gpu_id_formatted}.sh"

    cat > "$JOB_SCRIPT" << JOBEOF
#!/bin/bash
#SBATCH --job-name=voxel_gpu${gpu_id_formatted}
#SBATCH --partition=${PARTITION}
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=${CPUS_PER_GPU}
#SBATCH --mem=${MEM_PER_GPU}
#SBATCH --time=${TIME_LIMIT}
#SBATCH --output=${OUTPUT_BASE_DIR}/slurm_gpu${gpu_id_formatted}_%j.out
#SBATCH --error=${OUTPUT_BASE_DIR}/slurm_gpu${gpu_id_formatted}_%j.err

# Job information
echo "======================================"
echo "Job ID: \${SLURM_JOB_ID}"
echo "GPU ID: ${gpu_id}"
echo "Node: \${SLURM_NODELIST}"
echo "Started at: \$(date)"
echo "======================================"
echo ""

# Set environment variables
export CUDA_VISIBLE_DEVICES=0
export AWS_REGION=us-west-2

# Change to script directory
cd ${SCRIPT_DIR}

# Create output directory for this GPU
OUTPUT_DIR="${OUTPUT_BASE_DIR}/gpu_${gpu_id_formatted}_output"
mkdir -p "\${OUTPUT_DIR}"

# Copy the subset tasks file to a temporary location
TEMP_TASKS="${OUTPUT_BASE_DIR}/tasks_gpu_${gpu_id_formatted}.json"

# Create a modified version of the Python script that uses the subset
echo "Running code generation for GPU ${gpu_id}..."
python3 << 'PYEOF'
import sys
import os
import json
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Import from the original script
sys.path.insert(0, '${SCRIPT_DIR}')
from ${PYTHON_SCRIPT%.py} import generate_code_sync, read_repo_files

# Read the subset tasks
TEMP_TASKS = "${OUTPUT_BASE_DIR}/tasks_gpu_${gpu_id_formatted}.json"
with open(TEMP_TASKS, 'r') as f:
    tasks = json.load(f)

print(f"Processing {len(tasks)} tasks on GPU ${gpu_id}")

# Read repository code (same as in original script)
repo_path = "/home/fbordes/3DCodingEval/api/api_voxelcodebench/"
repo_code = read_repo_files(repo_path)

# Process each task
successful = 0
failed = 0
start_time = time.time()

for i, task in enumerate(tasks):
    task_id = task['id']
    prompt = task['prompt']
    category = task['category']

    try:
        print(f"\n[{i+1}/{len(tasks)}] Processing task: {task_id}")
        code = generate_code_sync(
            prompt=prompt,
            task_id=task_id,
            model_id='${MODEL_NAME}',
            output_dir='\${OUTPUT_DIR}',
            provider='${PROVIDER}',
            gemini_api_key=None,
            max_retries=5
        )
        successful += 1
        print(f"[✅] Task {task_id} completed successfully")
    except Exception as e:
        failed += 1
        print(f"[❌] Task {task_id} failed: {str(e)}")

    # Small delay between tasks to avoid throttling
    time.sleep(2)

elapsed_time = time.time() - start_time

print(f"\n{'='*60}")
print(f"GPU ${gpu_id} SUMMARY:")
print(f"Completed in {elapsed_time:.2f} seconds")
print(f"Successful: {successful}/{len(tasks)}")
print(f"Failed: {failed}/{len(tasks)}")
print(f"{'='*60}\n")
PYEOF

echo ""
echo "======================================"
echo "Finished at: \$(date)"
echo "======================================"
JOBEOF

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
echo "Cancel all jobs with:"
echo "  scancel -u \$USER"
echo ""
