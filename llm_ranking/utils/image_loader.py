"""Image loading utilities for LLM vision models."""

import base64
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re
import io

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class ImageLoader:
    """Load and encode images for LLM vision models."""

    SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.webp'}
    ANGLE_PATTERN = re.compile(r'^(.+)_Horizontal_(000deg|090deg|180deg|270deg)$')
    ANGLE_ORDER = {'000deg': 0, '090deg': 1, '180deg': 2, '270deg': 3}

    def __init__(
        self,
        screenshots_dir: str,
        max_angles: int = 4,
        max_image_size: Optional[int] = None,
    ):
        """Initialize image loader.

        Args:
            screenshots_dir: Base directory containing model subdirectories with screenshots
            max_angles: Maximum number of angles to load per model (1-4, default 4)
            max_image_size: Maximum image dimension (width/height). Images larger than this
                           will be resized. None means no resizing.
        """
        self.screenshots_dir = Path(screenshots_dir)
        self.max_angles = min(4, max(1, max_angles))
        self.max_image_size = max_image_size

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
            List of image paths (sorted by angle for multi-angle screenshots),
            limited to max_angles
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
            # Sort by order and limit to max_angles
            sorted_images = [multi_angle_images[k] for k in sorted(multi_angle_images.keys())]
            return sorted_images[:self.max_angles]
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

        # Check if resizing is needed
        if self.max_image_size is not None and PIL_AVAILABLE:
            with Image.open(image_path) as img:
                width, height = img.size

                # Check if image exceeds max size
                if width > self.max_image_size or height > self.max_image_size:
                    # Calculate new size maintaining aspect ratio
                    if width > height:
                        new_width = self.max_image_size
                        new_height = int(height * (self.max_image_size / width))
                    else:
                        new_height = self.max_image_size
                        new_width = int(width * (self.max_image_size / height))

                    # Resize image
                    img_resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

                    # Save to bytes buffer
                    buffer = io.BytesIO()
                    # Convert RGBA to RGB for JPEG
                    if ext in ['.jpg', '.jpeg'] and img_resized.mode == 'RGBA':
                        img_resized = img_resized.convert('RGB')

                    save_format = 'JPEG' if ext in ['.jpg', '.jpeg'] else ext[1:].upper()
                    if save_format == 'JPG':
                        save_format = 'JPEG'
                    img_resized.save(buffer, format=save_format, quality=85)
                    image_data = buffer.getvalue()

                    base64_data = base64.standard_b64encode(image_data).decode('utf-8')
                    return base64_data, media_type

        # No resizing needed or PIL not available
        with open(image_path, 'rb') as f:
            image_data = f.read()

        base64_data = base64.standard_b64encode(image_data).decode('utf-8')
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
        missing_models = []
        for model_name in models:
            images = self.load_task_images_for_model(task_id, model_name)
            if images:  # Only include models that have images
                result[model_name] = images
            else:
                missing_models.append(model_name)

        if missing_models:
            print(f"[WARNING] Task {task_id}: No images found for models: {missing_models}", flush=True)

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
    models: Optional[List[str]] = None,
    max_angles: int = 4,
    max_image_size: Optional[int] = None,
) -> Dict[str, List[Tuple[str, str]]]:
    """Convenience function to load task images.

    Args:
        screenshots_dir: Base screenshots directory
        task_id: The task identifier
        models: Optional list of model names to include
        max_angles: Maximum number of angles to load per model (1-4)
        max_image_size: Maximum image dimension for resizing

    Returns:
        Dict mapping model_name -> list of (base64_data, media_type) tuples
    """
    loader = ImageLoader(screenshots_dir, max_angles=max_angles, max_image_size=max_image_size)
    return loader.load_task_images_all_models(task_id, models)
