#!/usr/bin/env python3
"""CLI interface for LLM-based Screenshot Ranking."""

import asyncio
import json
import sys
from pathlib import Path
from typing import List, Optional

try:
    import click
except ImportError:
    print("Error: Click is required. Install with: pip install click")
    sys.exit(1)

from .judges import create_judges, JudgeRegistry
from .rankers import FullRankingStrategy, PerAngleRankingStrategy
from .schemas.ranking import RankingOutput
from .integration import export_flagged_tasks, load_flagged_tasks
from .consistency import FlaggingConfig


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """LLM-based Screenshot Ranking for VoxelCodeBench.

    Automatically rank screenshots from different models using
    multiple LLM judges, measure agreement, and flag disagreements
    for human review.
    """
    pass


@cli.command()
@click.option(
    "--screenshots-dir", "-s",
    required=True,
    type=click.Path(exists=True),
    help="Directory containing model screenshots",
)
@click.option(
    "--tasks", "-t",
    required=True,
    type=click.Path(exists=True),
    help="Path to tasks JSON file",
)
@click.option(
    "--output", "-o",
    required=True,
    type=click.Path(),
    help="Output file for ranking results (JSON)",
)
@click.option(
    "--judges", "-j",
    type=str,
    default="claude-sonnet-4,gemini-3-pro,gpt-5",
    help="Comma-separated list of judges to use. Use 'list-judges' command to see available options.",
)
@click.option(
    "--gemini-api-key",
    type=str,
    default=None,
    help="Google Gemini API key (or set GEMINI_API_KEY env var)",
)
@click.option(
    "--openai-api-key",
    type=str,
    default=None,
    help="OpenAI API key (or set OPENAI_API_KEY env var)",
)
@click.option(
    "--max-concurrent", "-n",
    default=5,
    type=int,
    help="Maximum concurrent task evaluations (default: 5)",
)
@click.option(
    "--limit",
    type=int,
    default=None,
    help="Limit number of tasks to process (for testing)",
)
@click.option(
    "--category",
    multiple=True,
    type=str,
    help="Filter by category (can specify multiple)",
)
@click.option(
    "--min-kendall-tau",
    default=0.6,
    type=float,
    help="Minimum Kendall's tau before flagging (default: 0.6)",
)
@click.option(
    "--min-majority-vote",
    default=60.0,
    type=float,
    help="Minimum majority vote % before flagging (default: 60)",
)
@click.option(
    "--verbose", "-v",
    is_flag=True,
    help="Verbose output",
)
@click.option(
    "--sequential",
    is_flag=True,
    help="Run judges sequentially (one at a time) to avoid rate limits",
)
@click.option(
    "--delay",
    type=float,
    default=0.0,
    help="Delay in seconds between tasks (helps with rate limits, e.g., --delay 5)",
)
@click.option(
    "--max-angles",
    type=int,
    default=4,
    help="Maximum number of angles per model (1-4, reduces input size for LLMs). Default: 4",
)
@click.option(
    "--max-image-size",
    type=int,
    default=None,
    help="Maximum image dimension in pixels. Larger images will be resized. E.g., --max-image-size 1024",
)
@click.option(
    "--strategy",
    type=click.Choice(["full", "per-angle"]),
    default="per-angle",
    help="Ranking strategy: 'full' (all angles at once) or 'per-angle' (rank each angle, then aggregate). Default: per-angle",
)
@click.option(
    "--resume",
    is_flag=True,
    help="Resume from existing output file if available. Skips already completed tasks.",
)
def rank(
    screenshots_dir: str,
    tasks: str,
    output: str,
    judges: str,
    gemini_api_key: Optional[str],
    openai_api_key: Optional[str],
    max_concurrent: int,
    limit: Optional[int],
    category: tuple,
    min_kendall_tau: float,
    min_majority_vote: float,
    verbose: bool,
    sequential: bool,
    delay: float,
    max_angles: int,
    max_image_size: Optional[int],
    strategy: str,
    resume: bool,
):
    """Run full ranking on screenshots using multiple LLM judges.

    Example:
        python -m llm_ranking rank -s ~/data/screenshots -t tasks.json -o results.json
    """
    import os

    # Parse comma-separated judges list
    judge_list = [j.strip() for j in judges.split(",") if j.strip()]

    # Get API keys from environment if not provided
    gemini_key = gemini_api_key or os.environ.get("GEMINI_API_KEY")
    openai_key = openai_api_key or os.environ.get("OPENAI_API_KEY")

    # Validate judges
    available_judges = JudgeRegistry.list_available()
    invalid_judges = [j for j in judge_list if j not in available_judges]
    if invalid_judges:
        click.echo(f"Error: Invalid judge(s): {invalid_judges}", err=True)
        click.echo(f"Available judges: {available_judges}", err=True)
        sys.exit(1)

    # Load tasks
    click.echo(f"Loading tasks from {tasks}...")
    with open(tasks, 'r') as f:
        tasks_data = json.load(f)

    # Filter by category if specified
    if category:
        tasks_data = [t for t in tasks_data if t.get("category") in category]

    # Limit if specified
    if limit:
        tasks_data = tasks_data[:limit]

    task_dict = {t["id"]: t.get("prompt", "") for t in tasks_data}
    click.echo(f"Processing {len(task_dict)} tasks...")

    # Create judges
    click.echo(f"Creating judges: {judge_list}")
    judge_instances = create_judges(
        judge_list,
        gemini_api_key=gemini_key,
        openai_api_key=openai_key,
    )

    if not judge_instances:
        click.echo("Error: No judges could be created. Check API keys and imports.", err=True)
        sys.exit(1)

    click.echo(f"Successfully created {len(judge_instances)} judges")

    # Create flagging config
    flagging_config = FlaggingConfig(
        min_kendall_tau=min_kendall_tau,
        min_majority_vote=min_majority_vote,
    )

    # Create ranking strategy
    click.echo(f"Using ranking strategy: {strategy}")

    if strategy == "per-angle":
        ranking_strategy = PerAngleRankingStrategy(
            judges=judge_instances,
            screenshots_dir=screenshots_dir,
            flagging_config=flagging_config,
            max_concurrent_judges=3,
            sequential_judges=sequential,
            max_image_size=max_image_size,
        )
    else:  # full
        ranking_strategy = FullRankingStrategy(
            judges=judge_instances,
            screenshots_dir=screenshots_dir,
            flagging_config=flagging_config,
            max_concurrent_judges=3,
            sequential_judges=sequential,
            max_angles=max_angles,
            max_image_size=max_image_size,
        )

    # Log image reduction settings
    if strategy == "full" and (max_angles < 4 or max_image_size):
        click.echo(f"Image reduction: max_angles={max_angles}, max_image_size={max_image_size or 'unlimited'}")
    elif max_image_size:
        click.echo(f"Image reduction: max_image_size={max_image_size}")

    # Compute effective settings
    effective_max_concurrent = 1 if sequential else max_concurrent
    effective_delay = delay if delay > 0 else (2.0 if sequential else 0.0)

    if sequential:
        click.echo(f"Running in sequential mode (1 task, 1 judge at a time, {effective_delay}s delay) to avoid rate limits")

    # Progress callback
    def progress(task_id: str, current: int, total: int):
        if verbose or current % 10 == 0 or current == total:
            click.echo(f"[{current}/{total}] Processed {task_id}")

    # Load existing results if resuming
    completed_tasks = {}
    output_path = Path(output)

    if resume and output_path.exists():
        click.echo(f"Resuming from existing file: {output}")
        try:
            with open(output_path, 'r') as f:
                existing_data = json.load(f)
            existing_output = RankingOutput.from_dict(existing_data)
            completed_tasks = existing_output.task_rankings
            click.echo(f"Loaded {len(completed_tasks)} completed tasks")
        except Exception as e:
            click.echo(f"Warning: Could not load existing results: {e}", err=True)
            click.echo("Starting fresh...")
            completed_tasks = {}

    # Create save callback for progressive saving
    def save_progress(results_dict):
        """Save current results to output file."""
        flagged = [task_id for task_id, result in results_dict.items() if result.needs_human_review]

        partial_output = RankingOutput(
            metadata={
                "judges": [j.judge_name for j in judge_instances],
                "total_tasks": len(results_dict),
                "tasks_flagged": len(flagged),
                "screenshots_dir": screenshots_dir,
                "ranking_strategy": strategy,
                "status": "in_progress",
                "flagging_config": {
                    "min_kendall_tau": min_kendall_tau,
                    "min_majority_vote": min_majority_vote,
                },
                "image_settings": {
                    "max_angles": max_angles if strategy == "full" else "N/A (per-angle)",
                    "max_image_size": max_image_size,
                },
            },
            task_rankings=results_dict,
            flagged_for_review=flagged,
            summary={
                "total_tasks": len(results_dict),
                "flagged_count": len(flagged),
                "flagged_percent": len(flagged) / len(results_dict) * 100 if results_dict else 0,
                "avg_agreement_score": (
                    sum(r.agreement_score for r in results_dict.values()) / len(results_dict)
                    if results_dict else 0
                ),
            },
        )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(partial_output.to_dict(), f, indent=2)

    # Run ranking
    pending_count = len(task_dict) - len(completed_tasks)
    click.echo(f"\nStarting ranking... ({pending_count} tasks to process)")

    async def run():
        return await ranking_strategy.rank_all_tasks(
            task_dict,
            max_concurrent_tasks=effective_max_concurrent,
            progress_callback=progress,
            delay_between_tasks=effective_delay,
            completed_tasks=completed_tasks,
            save_callback=save_progress,
        )

    results = asyncio.run(run())

    # Compile output
    flagged = [task_id for task_id, result in results.items() if result.needs_human_review]

    ranking_output = RankingOutput(
        metadata={
            "judges": [j.judge_name for j in judge_instances],
            "total_tasks": len(results),
            "tasks_flagged": len(flagged),
            "screenshots_dir": screenshots_dir,
            "ranking_strategy": strategy,
            "status": "complete",
            "flagging_config": {
                "min_kendall_tau": min_kendall_tau,
                "min_majority_vote": min_majority_vote,
            },
            "image_settings": {
                "max_angles": max_angles if strategy == "full" else "N/A (per-angle)",
                "max_image_size": max_image_size,
            },
        },
        task_rankings=results,
        flagged_for_review=flagged,
        summary={
            "total_tasks": len(results),
            "flagged_count": len(flagged),
            "flagged_percent": len(flagged) / len(results) * 100 if results else 0,
            "avg_agreement_score": (
                sum(r.agreement_score for r in results.values()) / len(results)
                if results else 0
            ),
        },
    )

    # Save final output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w') as f:
        json.dump(ranking_output.to_dict(), f, indent=2)

    click.echo(f"\n{'='*60}")
    click.echo("Ranking Complete!")
    click.echo(f"{'='*60}")
    click.echo(f"Total tasks:        {len(results)}")
    click.echo(f"Tasks flagged:      {len(flagged)} ({len(flagged)/len(results)*100:.1f}%)")
    click.echo(f"Avg agreement:      {ranking_output.summary['avg_agreement_score']:.3f}")
    click.echo(f"Output saved to:    {output}")
    click.echo(f"{'='*60}\n")


@cli.command("export-flagged")
@click.option(
    "--results", "-r",
    required=True,
    type=click.Path(exists=True),
    help="Path to ranking results JSON file",
)
@click.option(
    "--output", "-o",
    required=True,
    type=click.Path(),
    help="Output file for flagged task queue",
)
def export_flagged_cmd(results: str, output: str):
    """Export flagged tasks to HumanEvaluationApp queue.

    Example:
        python -m llm_ranking export-flagged -r results.json -o HumanEvaluationApp/llm_flagged_queue.json
    """
    # Load ranking output
    with open(results, 'r') as f:
        data = json.load(f)

    ranking_output = RankingOutput.from_dict(data)

    # Export flagged tasks
    count = export_flagged_tasks(ranking_output, output)

    click.echo(f"Exported {count} flagged tasks to {output}")


@cli.command("analyze-agreement")
@click.option(
    "--results", "-r",
    required=True,
    type=click.Path(exists=True),
    help="Path to ranking results JSON file",
)
@click.option(
    "--format", "-f",
    type=click.Choice(["text", "json"]),
    default="text",
    help="Output format",
)
def analyze_agreement(results: str, format: str):
    """Analyze judge agreement from ranking results.

    Example:
        python -m llm_ranking analyze-agreement -r results.json
    """
    # Load ranking output
    with open(results, 'r') as f:
        data = json.load(f)

    ranking_output = RankingOutput.from_dict(data)

    # Compute statistics
    task_results = list(ranking_output.task_rankings.values())

    if not task_results:
        click.echo("No results to analyze")
        return

    # Collect metrics
    tau_values = [r.agreement_metrics.kendall_tau_avg for r in task_results]
    majority_values = [r.agreement_metrics.majority_vote_percent for r in task_results]
    variance_values = [r.agreement_metrics.rank_variance for r in task_results]
    agreement_scores = [r.agreement_score for r in task_results]

    # Count flag reasons
    reason_counts = {}
    for result in task_results:
        for reason in result.flag_reasons:
            reason_counts[reason.value] = reason_counts.get(reason.value, 0) + 1

    # Judge agreement matrix (average across all tasks)
    judge_names = set()
    for result in task_results:
        for jr in result.judge_rankings:
            judge_names.add(jr.judge_name)

    judge_names = sorted(judge_names)

    stats = {
        "total_tasks": len(task_results),
        "flagged_tasks": len(ranking_output.flagged_for_review),
        "judges": list(judge_names),
        "kendall_tau": {
            "mean": sum(tau_values) / len(tau_values),
            "min": min(tau_values),
            "max": max(tau_values),
        },
        "majority_vote_percent": {
            "mean": sum(majority_values) / len(majority_values),
            "min": min(majority_values),
            "max": max(majority_values),
        },
        "rank_variance": {
            "mean": sum(variance_values) / len(variance_values),
            "min": min(variance_values),
            "max": max(variance_values),
        },
        "agreement_score": {
            "mean": sum(agreement_scores) / len(agreement_scores),
            "min": min(agreement_scores),
            "max": max(agreement_scores),
        },
        "flag_reasons": reason_counts,
    }

    if format == "json":
        click.echo(json.dumps(stats, indent=2))
    else:
        click.echo("=" * 60)
        click.echo("LLM Judge Agreement Analysis")
        click.echo("=" * 60)
        click.echo(f"\nTasks Analyzed:  {stats['total_tasks']}")
        click.echo(f"Tasks Flagged:   {stats['flagged_tasks']} ({stats['flagged_tasks']/stats['total_tasks']*100:.1f}%)")
        click.echo(f"Judges Used:     {', '.join(stats['judges'])}")

        click.echo("\nAgreement Metrics:")
        click.echo(f"  Kendall's Tau:   {stats['kendall_tau']['mean']:.3f} (min: {stats['kendall_tau']['min']:.3f}, max: {stats['kendall_tau']['max']:.3f})")
        click.echo(f"  Majority Vote:   {stats['majority_vote_percent']['mean']:.1f}% (min: {stats['majority_vote_percent']['min']:.1f}%, max: {stats['majority_vote_percent']['max']:.1f}%)")
        click.echo(f"  Rank Variance:   {stats['rank_variance']['mean']:.3f} (min: {stats['rank_variance']['min']:.3f}, max: {stats['rank_variance']['max']:.3f})")
        click.echo(f"  Overall Score:   {stats['agreement_score']['mean']:.3f} (min: {stats['agreement_score']['min']:.3f}, max: {stats['agreement_score']['max']:.3f})")

        if reason_counts:
            click.echo("\nFlag Reasons:")
            for reason, count in sorted(reason_counts.items(), key=lambda x: -x[1]):
                click.echo(f"  {reason}: {count}")

        click.echo("=" * 60)


@cli.command("list-judges")
def list_judges():
    """List all available LLM judges.

    Example:
        python -m llm_ranking list-judges
    """
    available = JudgeRegistry.list_available()
    click.echo("Available LLM Judges:")
    click.echo("-" * 40)
    for judge in sorted(available):
        click.echo(f"  {judge}")
    click.echo("-" * 40)
    click.echo(f"Total: {len(available)} judges")


@cli.command("review-queue")
@click.option(
    "--queue-file", "-q",
    required=True,
    type=click.Path(exists=True),
    help="Path to flagged queue JSON file",
)
def review_queue(queue_file: str):
    """Show statistics for the flagged task review queue.

    Example:
        python -m llm_ranking review-queue -q llm_flagged_queue.json
    """
    queue = load_flagged_tasks(queue_file)
    stats = queue.get_statistics()

    click.echo("=" * 60)
    click.echo("Flagged Task Review Queue")
    click.echo("=" * 60)
    click.echo(f"\nTotal Tasks:     {stats['total']}")
    click.echo(f"Pending Review:  {stats['pending']}")
    click.echo(f"Resolved:        {stats['resolved']}")
    click.echo(f"Avg Agreement:   {stats['avg_agreement_score']:.3f}")

    if stats['flag_reasons']:
        click.echo("\nFlag Reasons:")
        for reason, count in sorted(stats['flag_reasons'].items(), key=lambda x: -x[1]):
            click.echo(f"  {reason}: {count}")

    click.echo("=" * 60)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
