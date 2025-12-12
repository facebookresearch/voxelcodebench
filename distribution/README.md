# Distribution Scripts README

This directory contains SLURM-based distribution scripts for parallelizing VoxelCodeBench2 operations across multiple GPUs.

⚠️ **Note**: These scripts are designed for Meta's internal SLURM cluster infrastructure and contain hardcoded paths and configuration specific to that environment.

## Scripts

### `distribute_voxelcodebench.sh`
Distributes LLM code generation tasks across 30 GPUs for parallel processing.

**Usage:**
```bash
# Edit the script to configure:
# - MODEL_ID: Your model identifier
# - PROVIDER: bedrock, gemini, or openai
# - TOTAL_GPUS: Number of GPUs to use

./distribute_voxelcodebench.sh
```

### `distribute_sampling.sh`
Distributes code execution and screenshot capture across 32 GPUs.

**Usage:**
```bash
# Edit the script to configure:
# - MODEL_ID: Model used for generation
# - GENERATED_CODE_DIR: Path to generated code
# - SCREENSHOT_DIR: Output path for screenshots

./distribute_sampling.sh
```

## Meta-Specific Requirements

These scripts require:
- SLURM workload manager
- Internal account names (`ACCOUNT="synthetic-data"`)
- Internal QOS settings (`QOS="l40s_lowest"`)
- Unreal Engine builds with PixelStreaming (`Sila.sh`)
- Specific GPU configurations and network access

## Adapting for External Use

### Option 1: Modify for Your HPC Environment

1. **Update SLURM Configuration:**
   ```bash
   ACCOUNT="your-account-name"
   QOS="your-qos-setting"
   TIME_LIMIT="your-time-limit"
   MEM_PER_GPU="your-memory-allocation"
   ```

2. **Update Paths:**
   - Replace `UNREAL_APP_DIR` with your Unreal Engine installation
   - Replace `SCRIPT_DIR` references
   - Update Python script paths

3. **Update Unreal Engine Launch:**
   - Replace `Sila.sh` with your packaged application
   - Update PixelStreaming port configuration
   - Configure Vulkan/graphics paths for your environment

### Option 2: Adapt for Other Job Schedulers

**PBS/Torque:**
```bash
#PBS -l nodes=1:ppn=32:gpus=1
#PBS -l walltime=48:00:00
#PBS -q your_queue
```

**SGE:**
```bash
#$ -pe smp 32
#$ -l h_rt=48:00:00
#$ -l gpu=1
```

**Kubernetes:**
Create a Job manifest with GPU requests and appropriate resource limits.

### Option 3: Sequential Execution

If you don't have access to an HPC cluster, run tasks sequentially:

```bash
# Generate code sequentially
python scripts/VoxelCodeBench_OnlyModels.py \
  --provider bedrock \
  --model-names <model-id> \
  --max-concurrent 1

# Execute tasks one at a time
for code_file in codes/*/*.py; do
    python scripts/runner.py "$code_file"
    sleep 5
done
```

## Key Modifications Needed

### 1. Remove Meta-Specific Paths
```bash
# Change this:
UNREAL_APP_DIR="${HOME}/VoxelCodeBench/Linux"

# To your path:
UNREAL_APP_DIR="/path/to/your/UnrealEngine/Project"
```

### 2. Update Vulkan Configuration (Linux)
```bash
# Install Vulkan SDK first (if not already installed)
# See docs/UNREAL_ENGINE_SETUP.md for detailed instructions

# Option 1: Via package manager (Ubuntu/Debian)
wget -qO- https://packages.lunarg.com/lunarg-signing-key-pub.asc | sudo tee /etc/apt/trusted.gpg.d/lunarg.asc
sudo wget -qO /etc/apt/sources.list.d/lunarg-vulkan-jammy.list https://packages.lunarg.com/vulkan/lunarg-vulkan-jammy.list
sudo apt update
sudo apt install vulkan-sdk

# Option 2: Download latest SDK
wget https://sdk.lunarg.com/sdk/download/latest/linux/vulkan-sdk.tar.gz
tar -xzf vulkan-sdk.tar.gz
# Follow SDK setup instructions

# Verify Vulkan is working
vulkaninfo --summary
```

### 3. Adjust PixelStreaming Ports
```bash
# Scripts use base port 8555 + GPU_ID
PIXEL_STREAMING_PORT=$((8555 + GPU_ID))

# Adjust base port if needed to avoid conflicts
```

### 4. Update Python Environment
```bash
# Add activation of your virtual environment:
source /path/to/venv/bin/activate

# Or use specific Python:
/path/to/python3.10 scripts/VoxelCodeBench_OnlyModels.py ...
```

## Monitoring Jobs

**SLURM:**
```bash
# View all your jobs
squeue -u $USER

# Cancel all jobs
scancel -u $USER

# Check job output
tail -f distribution/slurm_gpu00_*.out
```

**PBS:**
```bash
qstat -u $USER
qdel $(qselect -u $USER)
```

**SGE:**
```bash
qstat -u $USER
qdel -u $USER
```

## Performance Tips

1. **Start Small**: Test with 2-4 GPUs before scaling to 30+
2. **Monitor Resources**: Check GPU utilization with `nvidia-smi`
3. **Adjust Concurrency**: Lower `MAX_CONCURRENT` if hitting rate limits
4. **Use Local Storage**: Write to local SSD, then copy to shared storage
5. **Stagger Starts**: Add delays between job submissions to avoid overwhelming the scheduler

## Common Issues

### Issue: Jobs fail immediately

**Check:**
- SLURM account and QOS are valid: `sacctmgr show account`
- Requested resources are available: `sinfo -O partitions,available,nodelist,gres`
- Paths are accessible from compute nodes

### Issue: Unreal Engine won't start

**Check:**
- Graphics drivers are installed on compute nodes
- Display/Vulkan configuration is correct for headless rendering
- Application has correct permissions: `chmod +x Sila.sh`

### Issue: Port conflicts

**Solution:**
- Each GPU uses different port (base + GPU_ID)
- Ensure ports aren't blocked by firewall
- Check no other processes are using the ports

## Example Workflow

```bash
# 1. Generate code with distribution
cd distribution
./distribute_voxelcodebench.sh

# 2. Wait for generation to complete
watch squeue -u $USER

# 3. Run execution/screenshot capture
./distribute_sampling.sh

# 4. Collect results
mkdir -p results
cp screenshots/*/*.png results/
cp codes/*/*.py results/
```

## Additional Resources

- [SLURM Documentation](https://slurm.schedmd.com/documentation.html)
- [Unreal Engine Command-Line Arguments](https://docs.unrealengine.com/5.3/en-US/command-line-arguments-in-unreal-engine/)
- [PixelStreaming Documentation](https://docs.unrealengine.com/5.3/en-US/pixel-streaming-in-unreal-engine/)

---

**For questions about adapting these scripts, please open an issue on GitHub.**
