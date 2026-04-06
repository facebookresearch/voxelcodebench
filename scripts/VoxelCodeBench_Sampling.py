# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

"""
Minimal VoxelCodeBench_Sampling module for distributed sampling script.
Only includes the functions needed by distribute_sampling.sh.
"""
import tempfile
import asyncio
from runner import run_single_test_async


async def clean_level(port=9003):
    """Clean the level by reloading it"""
    await run_single_test_async("scripts/test_reload_current_level.py", port=port)


async def save_and_execute_code(code, port):
    """Save code to a temporary file and execute it"""
    # Create a temporary Python file
    with tempfile.NamedTemporaryFile(
        mode='w',
        suffix='.py',
        delete=False,
        encoding='utf-8'
    ) as tmp_file:
        tmp_file.write(code)
        tmp_file_path = tmp_file.name

    # Execute the script
    print(tmp_file_path)
    await run_single_test_async(tmp_file_path, port=port)
    return None


async def execute_with_subprocess(code, port):
    """Execute code and format output"""
    await save_and_execute_code(code, port)
