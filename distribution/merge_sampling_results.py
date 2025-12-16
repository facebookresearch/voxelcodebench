#!/usr/bin/env python3
"""
Merge Sampling Results Database

This script merges individual GPU sampling result databases into a master CSB database.
Each GPU creates its own JSON database during execution. This script combines them all
into a single comprehensive database with aggregated statistics.

Usage:
    python merge_sampling_results.py --input-dir /path/to/screenshots --output master_results.json
"""

import json
import argparse
import glob
from pathlib import Path
from typing import List, Dict, Any


def load_gpu_database(db_path: str) -> Dict[str, Any]:
    """Load a GPU database from JSON file"""
    try:
        with open(db_path, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️  Error loading {db_path}: {e}")
        return None


def merge_databases(input_dir: str, output_path: str):
    """Merge all GPU databases into a master database"""

    input_path = Path(input_dir)

    # Find all GPU database files
    db_files = sorted(glob.glob(str(input_path / "sampling_results_gpu_*.json")))

    if not db_files:
        print(f"❌ No database files found in {input_dir}")
        print(f"   Looking for pattern: sampling_results_gpu_*.json")
        return False

    print(f"Found {len(db_files)} GPU database files:")
    for db_file in db_files:
        print(f"  • {Path(db_file).name}")
    print()

    # Load all databases
    gpu_databases = []
    for db_file in db_files:
        db_data = load_gpu_database(db_file)
        if db_data:
            gpu_databases.append(db_data)

    if not gpu_databases:
        print("❌ Failed to load any databases")
        return False

    print(f"✅ Loaded {len(gpu_databases)} databases successfully")
    print()

    # Aggregate all results
    all_results = []
    total_successful = 0
    total_failed = 0
    total_files = 0
    total_elapsed_time = 0.0
    model_id = None

    # Exception statistics
    exception_stats = {
        "none": 0,
        "runtime_exception": 0,
        "timeout": 0,
        "connection_closed": 0,
        "parse_error": 0,
        "execution_error": 0,
        "client_exception": 0,
        "processing_error": 0,
        "no_response": 0
    }

    for gpu_db in gpu_databases:
        gpu_id = gpu_db.get("gpu_id")
        results = gpu_db.get("results", [])

        print(f"GPU {gpu_id:02d}: {len(results)} tasks, "
              f"{gpu_db.get('successful', 0)} successful, "
              f"{gpu_db.get('failed', 0)} failed")

        # Aggregate statistics
        all_results.extend(results)
        total_successful += gpu_db.get("successful", 0)
        total_failed += gpu_db.get("failed", 0)
        total_files += gpu_db.get("total_files", 0)
        total_elapsed_time += gpu_db.get("elapsed_time", 0.0)

        if model_id is None:
            model_id = gpu_db.get("model_id")

        # Count exception types
        for result in results:
            exc_type = result.get("exception_type", "none")
            if exc_type in exception_stats:
                exception_stats[exc_type] += 1

    print()
    print("="*60)
    print("AGGREGATED STATISTICS:")
    print("="*60)
    print(f"Model ID: {model_id}")
    print(f"Total Tasks: {total_files}")
    print(f"Successful: {total_successful} ({total_successful/total_files*100:.1f}%)")
    print(f"Failed (with exceptions): {total_failed} ({total_failed/total_files*100:.1f}%)")
    print(f"Total Elapsed Time: {total_elapsed_time:.2f}s ({total_elapsed_time/3600:.2f} hours)")
    print()
    print("EXCEPTION BREAKDOWN:")
    print("-"*60)
    for exc_type, count in sorted(exception_stats.items(), key=lambda x: x[1], reverse=True):
        if count > 0:
            percentage = count / total_files * 100
            print(f"  {exc_type:25s}: {count:4d} ({percentage:5.1f}%)")
    print("="*60)
    print()

    # Create master database
    master_db = {
        "model_id": model_id,
        "total_gpus": len(gpu_databases),
        "total_files": total_files,
        "successful": total_successful,
        "failed": total_failed,
        "success_rate": total_successful / total_files if total_files > 0 else 0.0,
        "failure_rate": total_failed / total_files if total_files > 0 else 0.0,
        "total_elapsed_time": total_elapsed_time,
        "exception_statistics": exception_stats,
        "gpu_databases": [Path(db).name for db in db_files],
        "results": sorted(all_results, key=lambda x: x.get("task_id", ""))
    }

    # Save master database
    output_path_obj = Path(output_path)
    output_path_obj.parent.mkdir(parents=True, exist_ok=True)

    try:
        with open(output_path, 'w') as f:
            json.dump(master_db, f, indent=2)
        print(f"✅ Master database saved to: {output_path}")
        print(f"   Size: {output_path_obj.stat().st_size / 1024:.1f} KB")
        return True
    except Exception as e:
        print(f"❌ Failed to save master database: {e}")
        return False


def export_exception_report(master_db_path: str, output_path: str):
    """Export a detailed exception report from the master database"""

    try:
        with open(master_db_path, 'r') as f:
            master_db = json.load(f)
    except Exception as e:
        print(f"❌ Failed to load master database: {e}")
        return False

    results = master_db.get("results", [])

    # Filter results with exceptions
    exception_results = [r for r in results if r.get("has_exception", False)]

    print(f"Found {len(exception_results)} tasks with exceptions")

    # Group by exception type
    by_type = {}
    for result in exception_results:
        exc_type = result.get("exception_type", "unknown")
        if exc_type not in by_type:
            by_type[exc_type] = []
        by_type[exc_type].append(result)

    # Create report
    report_lines = []
    report_lines.append("="*80)
    report_lines.append("EXCEPTION REPORT")
    report_lines.append("="*80)
    report_lines.append(f"Model ID: {master_db.get('model_id')}")
    report_lines.append(f"Total Tasks: {master_db.get('total_files')}")
    report_lines.append(f"Tasks with Exceptions: {len(exception_results)}")
    report_lines.append("="*80)
    report_lines.append("")

    for exc_type, tasks in sorted(by_type.items(), key=lambda x: len(x[1]), reverse=True):
        report_lines.append(f"\n{'='*80}")
        report_lines.append(f"EXCEPTION TYPE: {exc_type} ({len(tasks)} tasks)")
        report_lines.append('='*80)

        for task in tasks:
            report_lines.append(f"\nTask ID: {task.get('task_id')}")
            report_lines.append(f"Filename: {task.get('filename')}")
            report_lines.append(f"Status: {task.get('status')}")
            report_lines.append(f"Screenshot: {task.get('screenshot_path')}")

            exc_info = task.get('exception_info', '')
            if exc_info:
                report_lines.append(f"Exception Info:")
                report_lines.append(f"  {exc_info}")
            report_lines.append("-"*80)

    # Save report
    try:
        with open(output_path, 'w') as f:
            f.write('\n'.join(report_lines))
        print(f"✅ Exception report saved to: {output_path}")
        return True
    except Exception as e:
        print(f"❌ Failed to save exception report: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description='Merge GPU sampling result databases into a master database'
    )
    parser.add_argument(
        '--input-dir',
        type=str,
        required=True,
        help='Directory containing GPU database files (sampling_results_gpu_*.json)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='master_sampling_results.json',
        help='Output path for master database (default: master_sampling_results.json)'
    )
    parser.add_argument(
        '--exception-report',
        type=str,
        help='Generate detailed exception report and save to this path'
    )

    args = parser.parse_args()

    # Merge databases
    success = merge_databases(args.input_dir, args.output)

    if not success:
        return 1

    # Generate exception report if requested
    if args.exception_report:
        print()
        print("Generating exception report...")
        export_exception_report(args.output, args.exception_report)

    return 0


if __name__ == "__main__":
    exit(main())
