# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

"""
VoxelCodeBench Configuration Loader

This module provides utilities for loading and accessing the VoxelCodeBench
configuration from the config.yaml file.
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional


class ConfigLoader:
    """Loader for VoxelCodeBench configuration."""

    _instance: Optional['ConfigLoader'] = None
    _config: Optional[Dict[str, Any]] = None

    def __new__(cls):
        """Singleton pattern to ensure config is only loaded once."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the config loader."""
        if self._config is None:
            self._load_config()

    def _find_config_path(self) -> Path:
        """Find the config.yaml file by searching up the directory tree."""
        # Check environment variable first
        if 'VOXELCODEBENCH_CONFIG' in os.environ:
            return Path(os.environ['VOXELCODEBENCH_CONFIG'])

        # Start from the current script's directory
        current_dir = Path(__file__).parent.absolute()

        # Search up to 5 levels
        for _ in range(5):
            config_path = current_dir / 'config.yaml'
            if config_path.exists():
                return config_path
            current_dir = current_dir.parent

        # Fallback: check repo root relative to scripts/
        repo_root = Path(__file__).parent.parent
        config_path = repo_root / 'config.yaml'
        if config_path.exists():
            return config_path

        raise FileNotFoundError(
            "Could not find config.yaml. "
            "Set VOXELCODEBENCH_CONFIG environment variable or ensure config.yaml exists in the repo root."
        )

    def _load_config(self) -> None:
        """Load the configuration from config.yaml."""
        config_path = self._find_config_path()

        with open(config_path, 'r') as f:
            self._config = yaml.safe_load(f)

        # Store the config path and repo root for reference
        self._config['_config_path'] = str(config_path)
        self._config['_repo_root'] = str(config_path.parent)

        print(f"[CONFIG] Loaded configuration from: {config_path}")

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value by key.

        Supports dot notation for nested keys (e.g., 'slurm.account').

        Args:
            key: The configuration key (supports dot notation)
            default: Default value if key not found

        Returns:
            The configuration value
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def get_path(self, key: str, absolute: bool = True) -> Optional[str]:
        """
        Get a path configuration value, optionally making it absolute.

        Args:
            key: The configuration key for the path
            absolute: If True, convert relative paths to absolute using repo root

        Returns:
            The path string (absolute or relative based on parameter)
        """
        path = self.get(key)
        if path is None:
            return None

        # Expand environment variables
        path = os.path.expandvars(path)

        if absolute and not os.path.isabs(path):
            repo_root = self._config.get('_repo_root', '')
            path = os.path.join(repo_root, path)

        return path

    @property
    def slurm(self) -> Dict[str, Any]:
        """Get SLURM configuration."""
        return self.get('slurm', {})

    @property
    def model(self) -> Dict[str, Any]:
        """Get model configuration."""
        return self.get('model', {})

    @property
    def aws(self) -> Dict[str, Any]:
        """Get AWS configuration."""
        return self.get('aws', {})

    @property
    def azure_openai(self) -> Dict[str, Any]:
        """Get Azure OpenAI configuration."""
        return self.get('azure_openai', {})

    @property
    def paths(self) -> Dict[str, Any]:
        """Get paths configuration."""
        return self.get('paths', {})

    @property
    def unreal_engine(self) -> Dict[str, Any]:
        """Get Unreal Engine configuration."""
        return self.get('unreal_engine', {})

    @property
    def camera_params(self) -> Dict[str, Any]:
        """Get camera parameters configuration."""
        return self.get('camera_params', {})

    @property
    def system_prompt(self) -> str:
        """Get the system prompt for code generation."""
        return self.get('system_prompt', '')

    @property
    def materials(self) -> Dict[int, str]:
        """Get materials mapping."""
        return self.get('materials', {})

    @property
    def colors(self) -> list:
        """Get available colors."""
        return self.get('colors', [])

    @property
    def world_bounds(self) -> Dict[str, int]:
        """Get world bounds configuration."""
        return self.get('world_bounds', {})

    @property
    def execution(self) -> Dict[str, Any]:
        """Get execution settings."""
        return self.get('execution', {})

    @property
    def repo_root(self) -> str:
        """Get the repository root path."""
        return self._config.get('_repo_root', '')

    def to_dict(self) -> Dict[str, Any]:
        """Return the full configuration as a dictionary."""
        return self._config.copy()

    def to_env_vars(self) -> Dict[str, str]:
        """
        Convert configuration to environment variables format.

        Returns:
            Dictionary of environment variable names to values
        """
        env_vars = {}

        # SLURM
        slurm = self.slurm
        env_vars['SLURM_ACCOUNT'] = slurm.get('account', '')
        env_vars['SLURM_QOS'] = slurm.get('qos', '')
        env_vars['SLURM_TIME_LIMIT'] = slurm.get('time_limit', '')
        env_vars['SLURM_MEM_PER_GPU'] = slurm.get('mem_per_gpu', '')
        env_vars['SLURM_CPUS_PER_GPU'] = str(slurm.get('cpus_per_gpu', 32))
        env_vars['SLURM_TOTAL_GPUS'] = str(slurm.get('total_gpus', 32))

        # Model
        model = self.model
        env_vars['MODEL_ID'] = model.get('model_id', '')
        env_vars['PROVIDER'] = model.get('provider', 'bedrock')
        env_vars['MAX_CONCURRENT'] = str(model.get('max_concurrent', 2))
        env_vars['MAX_TOKENS'] = str(model.get('max_tokens', 8192))

        # AWS
        aws = self.aws
        env_vars['AWS_REGION'] = aws.get('region', 'us-west-2')

        # Paths
        paths = self.paths
        env_vars['OUTPUT_BASE_DIR'] = paths.get('output_base_dir', '')
        env_vars['GENERATED_CODE_DIR'] = paths.get('generated_code_dir', '')
        env_vars['SCREENSHOT_DIR'] = paths.get('screenshot_dir', '')
        env_vars['LOGS_DIR'] = paths.get('logs_dir', '')
        env_vars['TASK_FILE'] = self.get_path('paths.task_file', absolute=True) or ''
        env_vars['API_PATH'] = self.get_path('paths.api_path', absolute=True) or ''

        # Unreal Engine
        ue = self.unreal_engine
        env_vars['UNREAL_APP_DIR'] = os.path.expandvars(ue.get('app_dir', ''))
        env_vars['PIXEL_STREAMING_BASE_PORT'] = str(ue.get('pixel_streaming_base_port', 8555))
        env_vars['WEBSOCKET_PORT'] = str(ue.get('websocket_port', 9002))
        env_vars['UE_INIT_WAIT_TIME'] = str(ue.get('init_wait_time', 60))
        env_vars['VK_ICD_FILENAMES'] = os.path.expandvars(ue.get('vulkan_icd_path', ''))

        # Execution
        execution = self.execution
        env_vars['POST_EXECUTION_WAIT'] = str(execution.get('post_execution_wait', 3))
        env_vars['POST_SCREENSHOT_WAIT'] = str(execution.get('post_screenshot_wait', 3))
        env_vars['POST_CLEAN_WAIT'] = str(execution.get('post_clean_wait', 3))
        env_vars['MAX_RETRIES'] = str(execution.get('max_retries', 5))

        # Repo root
        env_vars['REPO_ROOT'] = self.repo_root

        return env_vars


def load_config() -> ConfigLoader:
    """
    Load and return the configuration.

    Returns:
        ConfigLoader instance
    """
    return ConfigLoader()


def get_config() -> ConfigLoader:
    """
    Get the configuration (alias for load_config).

    Returns:
        ConfigLoader instance
    """
    return ConfigLoader()


# Convenience function for bash scripts
def print_env_vars():
    """Print configuration as shell environment variable exports."""
    config = load_config()
    env_vars = config.to_env_vars()

    for key, value in env_vars.items():
        # Escape single quotes in values
        escaped_value = value.replace("'", "'\\''")
        print(f"export {key}='{escaped_value}'")


if __name__ == '__main__':
    # When run directly, print environment variables for shell sourcing
    print_env_vars()
