#!/usr/bin/env python3
"""
Screenshot Ranking Web App Backend
Flask server to serve screenshots and manage rankings
"""

from flask import Flask, jsonify, request, send_from_directory, send_file
from flask_cors import CORS
import os
import json
from pathlib import Path
import glob
from datetime import datetime

app = Flask(__name__, static_folder='.')
CORS(app)

RANKINGS_FILE = 'rankings.json'
LLM_FLAGGED_QUEUE_FILE = 'llm_flagged_queue.json'

def load_metadata(metadata_file):
    """Load task metadata from JSON file"""
    if os.path.exists(metadata_file):
        with open(metadata_file, 'r') as f:
            tasks = json.load(f)
        return {task['id']: task for task in tasks}
    return {}


def find_screenshots(base_dir):
    """
    Scan directory for screenshots organized by model and task.
    Supports multiple screenshots per task (4 screenshots per prompt in 2x2 grid).

    Expected structure for multi-screenshot format:
      base_dir/
        model1/
          task_id1_Horizontal_000deg.png, task_id1_Horizontal_090deg.png,
          task_id1_Horizontal_180deg.png, task_id1_Horizontal_270deg.png
        model2/
          task_id1_Horizontal_000deg.png, ...

    Also supports legacy single-screenshot format:
      base_dir/
        model1/
          task_id1.png
          task_id2.png

    Returns dict: {task_id: {model: [image_path1, image_path2, ...] or image_path}}
    For backward compatibility, single screenshots return a string, multiple return a list.
    """
    screenshots = {}
    base_path = Path(base_dir)

    if not base_path.exists():
        print(f"Warning: Screenshot directory does not exist: {base_path}")
        return screenshots

    model_dirs = [d for d in base_path.iterdir() if d.is_dir()]
    print(f"Found {len(model_dirs)} model directories")

    for model_dir in model_dirs:
        model_name = model_dir.name

        images = list(model_dir.glob('*.png')) + list(model_dir.glob('*.jpg')) + \
                list(model_dir.glob('*.jpeg')) + list(model_dir.glob('*.gif'))

        print(f"Model '{model_name}': found {len(images)} images")

        # Group images by task ID (handle both multi-screenshot and single screenshot)
        task_images = {}

        # Define angle order for consistent sorting
        angle_order = {'000deg': 0, '090deg': 1, '180deg': 2, '270deg': 3}

        for img in images:
            filename = img.stem
            rel_path = img.relative_to(base_path)
            img_url = f'/screenshots/{rel_path}'

            # Check if filename matches the Horizontal angle pattern
            # Pattern: task_id_Horizontal_XXXdeg where XXX is 000, 090, 180, or 270
            import re
            multi_match = re.match(r'^(.+)_Horizontal_(000deg|090deg|180deg|270deg)$', filename)

            if multi_match:
                # Multi-screenshot format with horizontal angles
                task_id = multi_match.group(1)
                angle = multi_match.group(2)
                idx = angle_order.get(angle, 0)

                if task_id not in task_images:
                    task_images[task_id] = {}
                task_images[task_id][idx] = img_url
            else:
                # Single screenshot format (legacy)
                task_id = filename
                if task_id not in task_images:
                    task_images[task_id] = {}
                task_images[task_id]['single'] = img_url

        # Convert grouped images to final format
        for task_id, img_data in task_images.items():
            if task_id not in screenshots:
                screenshots[task_id] = {}

            if 'single' in img_data:
                # Legacy single screenshot - return as string
                screenshots[task_id][model_name] = img_data['single']
            else:
                # Multi-screenshot - return as sorted list
                sorted_imgs = [img_data[i] for i in sorted(img_data.keys()) if isinstance(i, int)]
                screenshots[task_id][model_name] = sorted_imgs

    print(f"Total tasks found: {len(screenshots)}")
    return screenshots


@app.route('/')
def index():
    """Serve the main HTML page"""
    return send_file('screenshot_ranking_app.html')


@app.route('/api/screenshots')
def get_screenshots():
    """Get all screenshots organized by task and model"""
    screenshot_dir = request.args.get('dir', './screenshots')
    # Store the base directory for serving files later
    app.config['SCREENSHOT_DIR'] = screenshot_dir
    screenshots = find_screenshots(screenshot_dir)
    return jsonify(screenshots)


@app.route('/api/metadata')
def get_metadata():
    """Get task metadata from JSON file"""
    metadata_file = request.args.get('file', 'voxelcodebench_final_tasks.json')
    print(f"Loading metadata from: {metadata_file}")
    metadata = load_metadata(metadata_file)
    print(f"Loaded {len(metadata)} tasks from metadata")
    return jsonify(metadata)


@app.route('/screenshots/<path:filename>')
def serve_screenshot(filename):
    """Serve screenshot files"""
    screenshot_dir = app.config.get('SCREENSHOT_DIR', './screenshots')
    print(f"Serving screenshot: {filename} from {screenshot_dir}")
    return send_from_directory(screenshot_dir, filename)


@app.route('/api/rankings', methods=['GET'])
def get_rankings():
    """Load saved rankings from file"""
    if os.path.exists(RANKINGS_FILE):
        with open(RANKINGS_FILE, 'r') as f:
            rankings = json.load(f)
        return jsonify(rankings)
    return jsonify({})


@app.route('/api/rankings', methods=['POST'])
def save_rankings():
    """Save rankings to file"""
    rankings = request.json
    with open(RANKINGS_FILE, 'w') as f:
        json.dump(rankings, f, indent=2)
    return jsonify({'status': 'success', 'message': 'Rankings saved'})


# ============================================================
# LLM Flagged Queue Endpoints
# ============================================================

def load_llm_flagged_queue():
    """Load the LLM flagged task queue"""
    queue_file = app.config.get('LLM_QUEUE_FILE', LLM_FLAGGED_QUEUE_FILE)
    if os.path.exists(queue_file):
        with open(queue_file, 'r') as f:
            return json.load(f)
    return {"metadata": {}, "tasks": []}


def save_llm_flagged_queue(data):
    """Save the LLM flagged task queue"""
    queue_file = app.config.get('LLM_QUEUE_FILE', LLM_FLAGGED_QUEUE_FILE)
    data["metadata"]["updated_at"] = datetime.utcnow().isoformat()
    with open(queue_file, 'w') as f:
        json.dump(data, f, indent=2)


@app.route('/api/llm-flagged', methods=['GET'])
def get_llm_flagged():
    """Get all LLM-flagged tasks for human review"""
    queue = load_llm_flagged_queue()

    # Filter options
    status = request.args.get('status', None)  # 'pending' or 'resolved'

    tasks = queue.get("tasks", [])

    if status == 'pending':
        tasks = [t for t in tasks if not t.get("resolved", False)]
    elif status == 'resolved':
        tasks = [t for t in tasks if t.get("resolved", False)]

    return jsonify({
        "metadata": queue.get("metadata", {}),
        "tasks": tasks,
        "total": len(tasks),
    })


@app.route('/api/llm-flagged/<task_id>', methods=['GET'])
def get_llm_flagged_task(task_id):
    """Get a specific LLM-flagged task"""
    queue = load_llm_flagged_queue()

    for task in queue.get("tasks", []):
        if task.get("task_id") == task_id:
            return jsonify(task)

    return jsonify({"error": "Task not found"}), 404


@app.route('/api/llm-flagged/<task_id>/resolve', methods=['POST'])
def resolve_llm_flagged_task(task_id):
    """Resolve an LLM-flagged task with human decision"""
    queue = load_llm_flagged_queue()
    resolution_data = request.json

    for task in queue.get("tasks", []):
        if task.get("task_id") == task_id:
            task["resolved"] = True
            task["resolution"] = {
                "human_ranking": resolution_data.get("human_ranking", []),
                "best_model": resolution_data.get("best_model", ""),
                "notes": resolution_data.get("notes", ""),
                "resolved_at": datetime.utcnow().isoformat(),
            }
            save_llm_flagged_queue(queue)
            return jsonify({"status": "success", "task": task})

    return jsonify({"error": "Task not found"}), 404


@app.route('/api/llm-flagged/stats', methods=['GET'])
def get_llm_flagged_stats():
    """Get statistics for the LLM-flagged queue"""
    queue = load_llm_flagged_queue()
    tasks = queue.get("tasks", [])

    pending = [t for t in tasks if not t.get("resolved", False)]
    resolved = [t for t in tasks if t.get("resolved", False)]

    # Count flag reasons
    reason_counts = {}
    for task in pending:
        for reason in task.get("flag_reasons", []):
            reason_counts[reason] = reason_counts.get(reason, 0) + 1

    # Average agreement score
    agreement_scores = [t.get("agreement_score", 0) for t in pending]
    avg_agreement = sum(agreement_scores) / len(agreement_scores) if agreement_scores else 0

    return jsonify({
        "total": len(tasks),
        "pending": len(pending),
        "resolved": len(resolved),
        "avg_agreement_score": avg_agreement,
        "flag_reasons": reason_counts,
    })


@app.route('/api/llm-flagged/set-queue-file', methods=['POST'])
def set_llm_queue_file():
    """Set the path to the LLM flagged queue file"""
    data = request.json
    queue_file = data.get("queue_file", LLM_FLAGGED_QUEUE_FILE)
    app.config['LLM_QUEUE_FILE'] = queue_file

    if not os.path.exists(queue_file):
        return jsonify({"error": f"Queue file not found: {queue_file}"}), 404

    queue = load_llm_flagged_queue()
    return jsonify({
        "status": "success",
        "queue_file": queue_file,
        "total_tasks": len(queue.get("tasks", [])),
    })


if __name__ == '__main__':
    print("="*60)
    print("Screenshot Ranking Web App")
    print("="*60)
    print("\n🚀 Starting server...")
    print(f"📂 Rankings will be saved to: {os.path.abspath(RANKINGS_FILE)}")
    print("\n🌐 Access the app at: http://localhost:5000")
    print("\nPress Ctrl+C to stop the server")
    print("="*60 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
