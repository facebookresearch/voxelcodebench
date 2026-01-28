"""Full ranking strategy using single multimodal prompt."""

import asyncio
from typing import Dict, List, Optional, Tuple, Any

from ..judges.base import BaseJudge
from ..schemas.ranking import JudgeRanking, TaskRankingResult, AgreementMetrics
from ..utils.image_loader import ImageLoader
from ..consistency.aggregator import aggregate_rankings
from ..consistency.flagging import check_needs_review, FlaggingConfig


class FullRankingStrategy:
    """Rank all models in a single prompt per judge."""

    def __init__(
        self,
        judges: List[BaseJudge],
        screenshots_dir: str,
        flagging_config: Optional[FlaggingConfig] = None,
        max_concurrent_judges: int = 3,
        sequential_judges: bool = False,
        max_angles: int = 4,
        max_image_size: Optional[int] = None,
    ):
        """Initialize full ranking strategy.

        Args:
            judges: List of LLM judges to use
            screenshots_dir: Directory containing screenshots
            flagging_config: Configuration for flagging
            max_concurrent_judges: Maximum concurrent judge evaluations
            sequential_judges: If True, run judges one at a time (helps with rate limits)
            max_angles: Maximum number of angles per model (1-4, reduces input size)
            max_image_size: Maximum image dimension in pixels (resizes larger images)
        """
        self.judges = judges
        self.image_loader = ImageLoader(
            screenshots_dir,
            max_angles=max_angles,
            max_image_size=max_image_size,
        )
        self.flagging_config = flagging_config or FlaggingConfig()
        self.max_concurrent = 1 if sequential_judges else max_concurrent_judges
        self.sequential_judges = sequential_judges

    async def rank_task(
        self,
        task_id: str,
        task_prompt: str,
        models: Optional[List[str]] = None,
    ) -> TaskRankingResult:
        """Rank screenshots for a single task.

        Args:
            task_id: Task identifier
            task_prompt: The original task prompt
            models: Optional list of model names to evaluate

        Returns:
            Complete ranking result for the task
        """
        print(f"[DEBUG] Loading images for task {task_id}...")
        # Load images for all models
        model_images = self.image_loader.load_task_images_all_models(task_id, models)

        if not model_images:
            print(f"[DEBUG] No images found for task {task_id}")
            return TaskRankingResult(
                task_id=task_id,
                prompt=task_prompt,
                models_evaluated=[],
                final_ranking=[],
                judge_rankings=[],
                agreement_metrics=AgreementMetrics(
                    kendall_tau_avg=0.0,
                    kendall_tau_matrix={},
                    majority_vote_percent=0.0,
                    rank_variance=0.0,
                    borda_scores={},
                ),
                agreement_score=0.0,
                needs_human_review=True,
                flag_reasons=[],
            )

        models_to_rank = list(model_images.keys())
        print(f"[DEBUG] Found {len(models_to_rank)} models with images: {models_to_rank}")

        # Run all judges concurrently
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def run_judge(judge: BaseJudge) -> JudgeRanking:
            async with semaphore:
                print(f"[DEBUG] Running judge {judge.judge_name}...")
                result = await judge.rank_screenshots(task_prompt, model_images)
                print(f"[DEBUG] Judge {judge.judge_name} completed")
                return result

        judge_tasks = [run_judge(judge) for judge in self.judges]
        judge_rankings = await asyncio.gather(*judge_tasks)

        # Aggregate rankings
        final_ranking, agreement_metrics, agreement_score = aggregate_rankings(
            list(judge_rankings), models_to_rank
        )

        # Check if needs human review
        needs_review, flag_reasons = check_needs_review(
            agreement_metrics, list(judge_rankings), self.flagging_config
        )

        return TaskRankingResult(
            task_id=task_id,
            prompt=task_prompt,
            models_evaluated=models_to_rank,
            final_ranking=final_ranking,
            judge_rankings=list(judge_rankings),
            agreement_metrics=agreement_metrics,
            agreement_score=agreement_score,
            needs_human_review=needs_review,
            flag_reasons=flag_reasons,
        )

    async def rank_all_tasks(
        self,
        tasks: Dict[str, str],  # task_id -> prompt
        models: Optional[List[str]] = None,
        max_concurrent_tasks: int = 5,
        progress_callback: Optional[callable] = None,
        delay_between_tasks: float = 0.0,
        completed_tasks: Optional[Dict[str, TaskRankingResult]] = None,
        save_callback: Optional[callable] = None,
    ) -> Dict[str, TaskRankingResult]:
        """Rank all tasks.

        Args:
            tasks: Dict mapping task_id -> task_prompt
            models: Optional list of model names to evaluate
            max_concurrent_tasks: Maximum concurrent task evaluations
            progress_callback: Optional callback(task_id, current, total)
            delay_between_tasks: Delay in seconds between tasks (helps with rate limits)
            completed_tasks: Optional dict of already completed tasks (for resume)
            save_callback: Optional callback(results_dict) called after each task

        Returns:
            Dict mapping task_id -> TaskRankingResult
        """
        # Start with completed tasks if resuming
        results = dict(completed_tasks) if completed_tasks else {}
        skipped = len(results)

        # Filter out already completed tasks
        pending_tasks = {
            task_id: prompt
            for task_id, prompt in tasks.items()
            if task_id not in results
        }

        if skipped > 0:
            print(f"[RESUME] Skipping {skipped} already completed tasks, {len(pending_tasks)} remaining")

        if not pending_tasks:
            print("[RESUME] All tasks already completed")
            return results

        print(f"[DEBUG] rank_all_tasks called with {len(pending_tasks)} pending tasks, max_concurrent={max_concurrent_tasks}, delay={delay_between_tasks}")
        semaphore = asyncio.Semaphore(max_concurrent_tasks)
        total = len(tasks)
        completed = skipped

        async def process_task(task_id: str, prompt: str) -> Tuple[str, TaskRankingResult]:
            nonlocal completed
            print(f"[DEBUG] process_task waiting for semaphore: {task_id}")
            async with semaphore:
                print(f"[DEBUG] process_task acquired semaphore: {task_id}")
                # Add delay if sequential mode (helps with rate limits)
                if delay_between_tasks > 0 and completed > skipped:
                    print(f"[DEBUG] Waiting {delay_between_tasks}s before processing {task_id}")
                    await asyncio.sleep(delay_between_tasks)
                result = await self.rank_task(task_id, prompt, models)
                completed += 1
                if progress_callback:
                    progress_callback(task_id, completed, total)
                return task_id, result

        task_coroutines = [
            process_task(task_id, prompt)
            for task_id, prompt in pending_tasks.items()
        ]

        for coro in asyncio.as_completed(task_coroutines):
            task_id, result = await coro
            results[task_id] = result

            # Save progress after each task
            if save_callback:
                try:
                    save_callback(results)
                except Exception as e:
                    print(f"[WARNING] Failed to save progress: {e}")

        return results


async def rank_task(
    task_id: str,
    task_prompt: str,
    judges: List[BaseJudge],
    screenshots_dir: str,
    models: Optional[List[str]] = None,
    flagging_config: Optional[FlaggingConfig] = None,
) -> TaskRankingResult:
    """Convenience function to rank a single task.

    Args:
        task_id: Task identifier
        task_prompt: The original task prompt
        judges: List of judges to use
        screenshots_dir: Directory containing screenshots
        models: Optional list of model names
        flagging_config: Optional flagging configuration

    Returns:
        Task ranking result
    """
    strategy = FullRankingStrategy(
        judges=judges,
        screenshots_dir=screenshots_dir,
        flagging_config=flagging_config,
    )
    return await strategy.rank_task(task_id, task_prompt, models)
