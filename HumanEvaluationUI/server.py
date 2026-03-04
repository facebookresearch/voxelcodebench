#!/usr/bin/env python3
"""
Human Evaluation UI Backend
Flask server for per-task per-model evaluation with 4 criteria.
"""

from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import os
import re
import json
import argparse
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Global state populated at startup
SCREENSHOTS = {}   # {task_id: {model: [url, ...] or url}}
TASKS = []         # list of task dicts from JSON
TASKS_BY_ID = {}   # {task_id: task_dict}
EVALUATIONS_DIR = ''  # root dir for evaluation outputs


def find_screenshots(base_dir):
    """
    Scan directory for screenshots organized by model and task.
    Supports multi-screenshot (4 angles) and legacy single-screenshot formats.

    Returns dict: {task_id: {model: [image_path1, ...] or image_path}}
    """
    screenshots = {}
    base_path = Path(base_dir)

    if not base_path.exists():
        print(f"Warning: Screenshot directory does not exist: {base_path}")
        return screenshots

    model_dirs = [d for d in base_path.iterdir() if d.is_dir()]
    print(f"Found {len(model_dirs)} model directories")

    angle_order = {'000deg': 0, '090deg': 1, '180deg': 2, '270deg': 3}

    for model_dir in model_dirs:
        model_name = model_dir.name

        images = (
            list(model_dir.glob('*.png')) +
            list(model_dir.glob('*.jpg')) +
            list(model_dir.glob('*.jpeg')) +
            list(model_dir.glob('*.gif'))
        )

        print(f"Model '{model_name}': found {len(images)} images")

        task_images = {}

        for img in images:
            filename = img.stem
            rel_path = img.relative_to(base_path)
            img_url = f'/screenshots/{rel_path}'

            multi_match = re.match(
                r'^(.+)_Horizontal_(000deg|090deg|180deg|270deg)$', filename
            )

            if multi_match:
                task_id = multi_match.group(1)
                angle = multi_match.group(2)
                idx = angle_order.get(angle, 0)

                if task_id not in task_images:
                    task_images[task_id] = {}
                task_images[task_id][idx] = img_url
            else:
                task_id = filename
                if task_id not in task_images:
                    task_images[task_id] = {}
                task_images[task_id]['single'] = img_url

        for task_id, img_data in task_images.items():
            if task_id not in screenshots:
                screenshots[task_id] = {}

            if 'single' in img_data:
                screenshots[task_id][model_name] = img_data['single']
            else:
                sorted_imgs = [
                    img_data[i] for i in sorted(img_data.keys())
                    if isinstance(i, int)
                ]
                screenshots[task_id][model_name] = sorted_imgs

    print(f"Total tasks found: {len(screenshots)}")
    return screenshots


def eval_file_path(model_name, task_id):
    """Return path: EVALUATIONS_DIR/<model_name>/<task_id>.json"""
    return os.path.join(EVALUATIONS_DIR, model_name, f'{task_id}.json')


def load_evaluations():
    """Walk EVALUATIONS_DIR and collect all saved evaluations."""
    result = {"evaluations": {}}
    if not os.path.isdir(EVALUATIONS_DIR):
        return result
    for model_name in os.listdir(EVALUATIONS_DIR):
        model_dir = os.path.join(EVALUATIONS_DIR, model_name)
        if not os.path.isdir(model_dir):
            continue
        for fname in os.listdir(model_dir):
            if not fname.endswith('.json'):
                continue
            task_id = fname[:-5]  # strip .json
            fpath = os.path.join(model_dir, fname)
            with open(fpath, 'r') as f:
                data = json.load(f)
            if task_id not in result["evaluations"]:
                result["evaluations"][task_id] = {}
            result["evaluations"][task_id][model_name] = data
    return result


def save_single_evaluation(model_name, task_id, evaluation):
    """Save one evaluation to EVALUATIONS_DIR/<model_name>/<task_id>.json"""
    model_dir = os.path.join(EVALUATIONS_DIR, model_name)
    os.makedirs(model_dir, exist_ok=True)
    fpath = eval_file_path(model_name, task_id)
    with open(fpath, 'w') as f:
        json.dump(evaluation, f, indent=2)
    return fpath


# ── Endpoints ──────────────────────────────────────────────


@app.route('/api/tasks')
def get_tasks():
    """Return task list with available filter options."""
    categories = sorted(set(t.get('category', '') for t in TASKS))
    subcategories = sorted(set(t.get('subcategory', '') for t in TASKS))
    difficulties = sorted(set(t.get('difficulty', '') for t in TASKS))

    return jsonify({
        "tasks": TASKS,
        "filters": {
            "categories": categories,
            "subcategories": subcategories,
            "difficulties": difficulties,
        }
    })


@app.route('/api/tasks/<task_id>/screenshots')
def get_task_screenshots(task_id):
    """Return screenshot URLs for one task, grouped by model."""
    task_screenshots = SCREENSHOTS.get(task_id, {})
    return jsonify({
        "task_id": task_id,
        "models": task_screenshots,
    })


@app.route('/screenshots/<path:filename>')
def serve_screenshot(filename):
    """Serve image files from screenshot directory."""
    screenshot_dir = app.config.get('SCREENSHOT_DIR', './screenshots')
    return send_from_directory(screenshot_dir, filename)


@app.route('/api/evaluations', methods=['GET'])
def get_evaluations():
    """Load all saved evaluations."""
    data = load_evaluations()
    return jsonify(data)


@app.route('/api/evaluations', methods=['POST'])
def save_evaluation():
    """Save one task+model evaluation to <model>/<task_id>.json"""
    body = request.json
    task_id = body.get('task_id')
    model_name = body.get('model_name')
    evaluation = body.get('evaluation')

    if not all([task_id, model_name, evaluation]):
        return jsonify({"error": "Missing task_id, model_name, or evaluation"}), 400

    evaluation['rated_at'] = datetime.utcnow().isoformat()
    evaluation['if_rated'] = True

    fpath = save_single_evaluation(model_name, task_id, evaluation)
    return jsonify({"status": "success", "saved_to": fpath})


@app.route('/api/stats')
def get_stats():
    """Progress summary."""
    data = load_evaluations()
    evals = data.get("evaluations", {})

    total_task_model_pairs = 0
    for task_id in SCREENSHOTS:
        total_task_model_pairs += len(SCREENSHOTS[task_id])

    evaluated_pairs = 0
    for task_id, models in evals.items():
        evaluated_pairs += len(models)

    return jsonify({
        "total_tasks": len(TASKS),
        "tasks_with_screenshots": len(SCREENSHOTS),
        "total_task_model_pairs": total_task_model_pairs,
        "evaluated_pairs": evaluated_pairs,
        "progress_percent": round(
            (evaluated_pairs / total_task_model_pairs * 100)
            if total_task_model_pairs > 0 else 0, 1
        ),
    })


# ── Main ───────────────────────────────────────────────────


def resolve_evaluations_dir(user_path, screenshots_dir, tasks_file):
    """
    Determine the evaluations output directory.
    Structure: <dir>/<model_name>/<task_id>.json

    - If user provides --output-dir, use that.
    - Otherwise: <repo>/outputs/human_evaluations/<screenshots_name>_<tasks_name>/
    """
    if user_path:
        os.makedirs(user_path, exist_ok=True)
        return os.path.abspath(user_path)

    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    screenshots_name = os.path.basename(os.path.normpath(screenshots_dir))
    tasks_name = os.path.splitext(os.path.basename(tasks_file))[0]
    out_dir = os.path.join(repo_root, 'outputs', 'human_evaluations',
                           f'{screenshots_name}_{tasks_name}')
    os.makedirs(out_dir, exist_ok=True)
    return out_dir


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Human Evaluation UI Backend')
    parser.add_argument('--screenshots', required=True, help='Path to screenshots directory')
    parser.add_argument('--tasks', required=True, help='Path to tasks JSON file')
    parser.add_argument('--port', type=int, default=5001, help='Port to run server on')
    parser.add_argument('--output-dir', default=None, help='Directory for evaluation outputs (default: auto from input names)')
    args = parser.parse_args()

    app.config['SCREENSHOT_DIR'] = os.path.abspath(args.screenshots)
    EVALUATIONS_DIR = resolve_evaluations_dir(args.output_dir, args.screenshots, args.tasks)

    # Load tasks
    with open(args.tasks, 'r') as f:
        TASKS = json.load(f)
    TASKS_BY_ID = {t['task_id']: t for t in TASKS if 'task_id' in t}
    print(f"Loaded {len(TASKS)} tasks from {args.tasks}")

    # Scan screenshots once at startup
    SCREENSHOTS = find_screenshots(args.screenshots)

    print("=" * 60)
    print("Human Evaluation UI Backend")
    print("=" * 60)
    print(f"Screenshots: {os.path.abspath(args.screenshots)}")
    print(f"Tasks:       {os.path.abspath(args.tasks)}")
    print(f"Output dir:  {EVALUATIONS_DIR}")
    print(f"Server:      http://localhost:{args.port}")
    print("=" * 60)

    app.run(debug=True, host='0.0.0.0', port=args.port)
