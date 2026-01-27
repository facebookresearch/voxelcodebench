"""Image loading utilities for LLM vision models."""

import base64
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re


class ImageLoader:
    """Load and encode images for LLM vision models."""

    SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
    ANGLE_PATTERN = re.compile(r'^(.+)_Horizontal_(000deg|090deg|180deg|270deg)$')
    ANGLE_ORDER = {'000deg': 0, '090deg': 1, '180deg': 2, '270deg': 3}

    def __init__(self, screenshots_dir: str):
        """Initialize image loader.

        Args:
            screenshots_dir: Base directory containing model subdirectories with screenshots
        """
        self.screenshots_dir = Path(screenshots_dir)

    def find_model_directories(self) -> List[str]:
        """Find all model directories in the screenshots directory.

        Returns:
            List of model directory names
        """
        if not self.screenshots_dir.exists():
            return []

        return [
            d.name for d in self.screenshots_dir.iterdir()
            if d.is_dir() and not d.name.startswith('.')
        ]

    def find_task_images(self, task_id: str, model_name: str) -> List[Path]:
        """Find all images for a task from a specific model.

        Args:
            task_id: The task identifier
            model_name: The model directory name

        Returns:
            List of image paths (sorted by angle for multi-angle screenshots)
        """
        model_dir = self.screenshots_dir / model_name

        if not model_dir.exists():
            return []

        # Find multi-angle format first
        multi_angle_images = {}
        single_image = None

        for ext in self.SUPPORTED_EXTENSIONS:
            # Check for multi-angle format: task_id_Horizontal_XXXdeg.ext
            for angle, order in self.ANGLE_ORDER.items():
                pattern = f"{task_id}_Horizontal_{angle}{ext}"
                img_path = model_dir / pattern
                if img_path.exists():
                    multi_angle_images[order] = img_path

            # Check for single image format: task_id.ext
            single_path = model_dir / f"{task_id}{ext}"
            if single_path.exists():
                single_image = single_path

        # Return multi-angle if available, otherwise single
        if multi_angle_images:
            return [multi_angle_images[k] for k in sorted(multi_angle_images.keys())]
        elif single_image:
            return [single_image]
        else:
            return []

    def load_image_base64(self, image_path: Path) -> Tuple[str, str]:
        """Load an image and encode as base64.

        Args:
            image_path: Path to the image file

        Returns:
            Tuple of (base64_encoded_data, media_type)
        """
        with open(image_path, 'rb') as f:
            image_data = f.read()

        base64_data = base64.standard_b64encode(image_data).decode('utf-8')

        # Determine media type
        ext = image_path.suffix.lower()
        media_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp',
        }
        media_type = media_types.get(ext, 'image/png')

        return base64_data, media_type

    def load_task_images_for_model(
        self,
        task_id: str,
        model_name: str
    ) -> List[Tuple[str, str]]:
        """Load all images for a task from a model as base64.

        Args:
            task_id: The task identifier
            model_name: The model directory name

        Returns:
            List of (base64_data, media_type) tuples
        """
        image_paths = self.find_task_images(task_id, model_name)
        return [self.load_image_base64(p) for p in image_paths]

    def load_task_images_all_models(
        self,
        task_id: str,
        models: Optional[List[str]] = None
    ) -> Dict[str, List[Tuple[str, str]]]:
        """Load all images for a task from all (or specified) models.

        Args:
            task_id: The task identifier
            models: Optional list of model names to include

        Returns:
            Dict mapping model_name -> list of (base64_data, media_type) tuples
        """
        if models is None:
            models = self.find_model_directories()

        result = {}
        for model_name in models:
            images = self.load_task_images_for_model(task_id, model_name)
            if images:  # Only include models that have images
                result[model_name] = images

        return result

    def get_all_task_ids(self) -> List[str]:
        """Get all unique task IDs from all model directories.

        Returns:
            Sorted list of unique task IDs
        """
        task_ids = set()

        for model_dir in self.screenshots_dir.iterdir():
            if not model_dir.is_dir() or model_dir.name.startswith('.'):
                continue

            for img_file in model_dir.iterdir():
                if img_file.suffix.lower() not in self.SUPPORTED_EXTENSIONS:
                    continue

                filename = img_file.stem

                # Check for multi-angle format
                match = self.ANGLE_PATTERN.match(filename)
                if match:
                    task_ids.add(match.group(1))
                else:
                    task_ids.add(filename)

        return sorted(task_ids)


def load_task_images(
    screenshots_dir: str,
    task_id: str,
    models: Optional[List[str]] = None
) -> Dict[str, List[Tuple[str, str]]]:
    """Convenience function to load task images.

    Args:
        screenshots_dir: Base screenshots directory
        task_id: The task identifier
        models: Optional list of model names to include

    Returns:
        Dict mapping model_name -> list of (base64_data, media_type) tuples
    """
    loader = ImageLoader(screenshots_dir)
    return loader.load_task_images_all_models(task_id, models)
