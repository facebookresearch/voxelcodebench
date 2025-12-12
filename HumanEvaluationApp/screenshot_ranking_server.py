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

app = Flask(__name__, static_folder='.')
CORS(app)

RANKINGS_FILE = 'rankings.json'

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
    Expected structure:
      base_dir/
        model1/
          task_id1.png
          task_id2.png
        model2/
          task_id1.png
          task_id2.png

    Returns dict: {task_id: {model: image_path}}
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

        for img in images:
            # Task ID is the filename without extension
            task_id = img.stem

            if task_id not in screenshots:
                screenshots[task_id] = {}

            rel_path = img.relative_to(base_path)
            screenshots[task_id][model_name] = f'/screenshots/{rel_path}'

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
