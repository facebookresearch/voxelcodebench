# Copyright (c) Meta Platforms, Inc. and affiliates.
# All rights reserved.

# This source code is licensed under the license found in the
# LICENSE file in the root directory of this source tree.

import json
from pathlib import Path
from typing import Any, Dict

class TemplateLoader:
    """Utility to load & apply JSON command templates."""

    def __init__(self, templates_dir: Path = None):
        if templates_dir is None:
            templates_dir = Path(__file__).parent.parent / "templates"
        self.templates_dir = Path(templates_dir)

    def _load_raw_template(self, name: str) -> str:
        """Load template file content as raw string (with placeholders)."""
        file_path = self.templates_dir / f"{name}.json"
        if not file_path.exists():
            raise FileNotFoundError(f"Template file not found: {file_path}")
        return file_path.read_text(encoding="utf-8")

    def build_command(self, name: str, **params) -> Dict[str, Any]:
        """Return command dict after applying params to template."""
        raw = self._load_raw_template(name)
        try:
            template_dict = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"Template '{name}.json' is not valid JSON: {e}")

        # Merge/override with provided params
        if template_dict.get("jsonrpc") == "2.0" and "params" in template_dict:
            # If template already has params object, merge inside it
            template_params = template_dict.setdefault("params", {})
            template_params.update(params)
        else:
            # Fallback: add params at top-level (legacy or minimal template)
            for key, value in params.items():
                template_dict[key] = value

        return template_dict 
