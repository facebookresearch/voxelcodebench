"""Per-angle ranking strategy: rank models separately for each angle, then aggregate."""

import asyncio
from typing import Dict, List, Optional, Tuple, Any

from ..judges.base import BaseJudge
from ..schemas.ranking import JudgeRanking, TaskRankingResult, AgreementMetrics, AngleRanking
from ..utils.image_loader import ImageLoader
from ..consistency.aggregator import aggregate_rankings
from ..consistency.flagging import check_needs_review, FlaggingConfig


class PerAngleRankingStrategy:
    """Rank models separately for each angle, then aggregate results.

    This strategy:
    1. For each angle (000deg, 090deg, etc.), shows all model screenshots at that angle
    2. Judge ranks models for each angle separately
    3. Aggregates per-angle rankings to get final model ranking

    Benefits:
    - Reduces images per prompt (11 models × 1 angle vs 11 models × 4 angles)
    - More focused comparison at each angle
    - Can identify models that perform differently at different angles
    """

    ANGLES = ['000deg', '090deg', '180deg', '270deg']

    def __init__(
        self,
        judges: List[BaseJudge],
        screenshots_dir: str,
        flagging_config: Optional[FlaggingConfig] = None,
        max_concurrent_judges: int = 3,
        sequential_judges: bool = False,
        max_image_size: Optional[int] = None,
    ):
        """Initialize per-angle ranking strategy.

        Args:
            judges: List of LLM judges to use
            screenshots_dir: Directory containing screenshots
            flagging_config: Configuration for flagging
            max_concurrent_judges: Maximum concurrent judge evaluations
            sequential_judges: If True, run judges one at a time
            max_image_size: Maximum image dimension in pixels (resizes larger images)
        """
        self.judges = judges
        # Use max_angles=1 since we load one angle at a time
        self.image_loader = ImageLoader(
            screenshots_dir,
            max_angles=4,  # We'll filter by angle manually
            max_image_size=max_image_size,
        )
        self.screenshots_dir = screenshots_dir
        self.flagging_config = flagging_config or FlaggingConfig()
        self.max_concurrent = 1 if sequential_judges else max_concurrent_judges
        self.sequential_judges = sequential_judges
        self.max_image_size = max_image_size

    def _load_single_angle_images(
        self,
        task_id: str,
        angle: str,
        models: Optional[List[str]] = None,
    ) -> Dict[str, List[Tuple[str, str]]]:
        """Load images for a specific angle from all models.

        Args:
            task_id: Task identifier
            angle: Angle to load (e.g., '000deg')
            models: Optional list of model names

        Returns:
            Dict mapping model_name -> list with single (base64_data, media_type) tuple
        """
        from pathlib import Path

        if models is None:
            models = self.image_loader.find_model_directories()

        result = {}
        for model_name in models:
            model_dir = Path(self.screenshots_dir) / model_name

            if not model_dir.exists():
                continue

            # Look for the specific angle image
            for ext in self.image_loader.SUPPORTED_EXTENSIONS:
                pattern = f"{task_id}_Horizontal_{angle}{ext}"
                img_path = model_dir / pattern
                if img_path.exists():
                    base64_data, media_type = self.image_loader.load_image_base64(img_path)
                    result[model_name] = [(base64_data, media_type)]
                    break

        return result

    async def _rank_single_angle(
        self,
        task_id: str,
        task_prompt: str,
        angle: str,
        model_images: Dict[str, List[Tuple[str, str]]],
    ) -> Dict[str, JudgeRanking]:
        """Rank models for a single angle.

        Args:
            task_id: Task identifier
            task_prompt: The original task prompt
            angle: Angle being ranked
            model_images: Images for this angle

        Returns:
            Dict mapping judge_name -> JudgeRanking for this angle
        """
        if not model_images:
            return {}

        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def run_judge(judge: BaseJudge) -> Tuple[str, JudgeRanking]:
            async with semaphore:
                # Add angle context to prompt
                angle_prompt = f"{task_prompt}\n\n[Evaluating view angle: {angle}]"
                result = await judge.rank_screenshots(angle_prompt, model_images)
                return judge.judge_name, result

        judge_tasks = [run_judge(judge) for judge in self.judges]
        results = await asyncio.gather(*judge_tasks)

        return dict(results)

    def _aggregate_angle_rankings(
        self,
        angle_rankings: Dict[str, Dict[str, JudgeRanking]],
        models: List[str],
    ) -> Tuple[List[str], AgreementMetrics, float, List[JudgeRanking]]:
        """Aggregate rankings from all angles into final ranking.

        For each judge, we combine their per-angle rankings using Borda count,
        then aggregate across judges.

        Args:
            angle_rankings: Dict mapping angle -> (judge_name -> JudgeRanking)
            models: List of all models

        Returns:
            Tuple of (final_ranking, agreement_metrics, agreement_score, combined_judge_rankings)
        """
        from ..consistency.metrics import borda_count

        # For each judge, aggregate their per-angle rankings
        judge_combined_rankings = {}
        judge_per_angle_details = {}  # Store per-angle details for each judge

        for judge in self.judges:
            judge_name = judge.judge_name
            # Collect all rankings and reasoning for this judge across angles
            all_rankings = []
            per_angle_list = []

            for angle in self.ANGLES:
                if angle in angle_rankings and judge_name in angle_rankings[angle]:
                    jr = angle_rankings[angle][judge_name]
                    if jr.ranking:
                        all_rankings.append(jr.ranking)
                        # Store per-angle details
                        per_angle_list.append(AngleRanking(
                            angle=angle,
                            ranking=jr.ranking,
                            confidence=jr.confidence,
                            reasoning=jr.reasoning,
                            quality_scores=jr.quality_scores,
                            faithfulness_scores=jr.faithfulness_scores,
                        ))

            if all_rankings:
                # Use Borda count to aggregate per-angle rankings
                borda_scores = borda_count(all_rankings, models)
                # Sort by Borda score (descending)
                combined_ranking = sorted(
                    models,
                    key=lambda m: borda_scores.get(m, 0),
                    reverse=True
                )
                judge_combined_rankings[judge_name] = combined_ranking
                judge_per_angle_details[judge_name] = per_angle_list

        # Create JudgeRanking objects for aggregated results
        combined_judge_rankings = []
        for judge_name, ranking in judge_combined_rankings.items():
            per_angle_list = judge_per_angle_details.get(judge_name, [])

            # Build combined reasoning from per-angle reasoning
            reasoning_parts = []
            angle_winners = {}

            for ar in per_angle_list:
                if ar.ranking:
                    winner = ar.ranking[0]
                    angle_winners[winner] = angle_winners.get(winner, 0) + 1

                    # Extract key insight from reasoning (first sentence or main point)
                    if ar.reasoning and not ar.reasoning.startswith("Error"):
                        # Take first sentence up to 150 chars
                        short_reasoning = ar.reasoning[:150]
                        if '.' in short_reasoning:
                            short_reasoning = short_reasoning.split('.')[0]
                        reasoning_parts.append(f"• {ar.angle}: {winner} wins - {short_reasoning}")
                    else:
                        reasoning_parts.append(f"• {ar.angle}: {winner} wins")

            # Count how many angles each model won
            winner_summary = []
            for model, count in sorted(angle_winners.items(), key=lambda x: -x[1]):
                if count > 1:
                    winner_summary.append(f"{model} ({count} angles)")
                else:
                    winner_summary.append(f"{model} (1 angle)")

            # Calculate average confidence
            avg_confidence = sum(ar.confidence for ar in per_angle_list) / len(per_angle_list) if per_angle_list else 0.5

            # Build overall reasoning
            if ranking:
                overall_reasoning = (
                    f"OVERALL WINNER: {ranking[0]}\n"
                    f"Method: Borda count aggregation across {len(per_angle_list)} angles\n"
                    f"Confidence: {avg_confidence:.2f}\n\n"
                    f"ANGLE WINNERS: {', '.join(winner_summary)}\n\n"
                    f"DETAILS BY ANGLE:\n" + "\n".join(reasoning_parts) if reasoning_parts else "No angle details available"
                )
            else:
                overall_reasoning = "No valid rankings to aggregate"

            combined_judge_rankings.append(JudgeRanking(
                judge_name=judge_name,
                ranking=ranking,
                confidence=avg_confidence,
                reasoning=overall_reasoning,
                quality_scores={},
                faithfulness_scores={},
                per_angle_rankings=per_angle_list,
            ))

        # Now aggregate across judges
        if combined_judge_rankings:
            final_ranking, agreement_metrics, agreement_score = aggregate_rankings(
                combined_judge_rankings, models
            )
        else:
            final_ranking = models
            agreement_metrics = AgreementMetrics(
                kendall_tau_avg=0.0,
                kendall_tau_matrix={},
                majority_vote_percent=0.0,
                rank_variance=0.0,
                borda_scores={},
            )
            agreement_score = 0.0

        return final_ranking, agreement_metrics, agreement_score, combined_judge_rankings

    async def rank_task(
        self,
        task_id: str,
        task_prompt: str,
        models: Optional[List[str]] = None,
    ) -> TaskRankingResult:
        """Rank screenshots for a single task using per-angle strategy.

        Args:
            task_id: Task identifier
            task_prompt: The original task prompt
            models: Optional list of model names to evaluate

        Returns:
            Complete ranking result for the task
        """
        print(f"[DEBUG] Per-angle ranking for task {task_id}...")

        # Find available models
        if models is None:
            models = self.image_loader.find_model_directories()

        # Collect rankings for each angle
        angle_rankings = {}
        models_with_images = set()

        for angle in self.ANGLES:
            print(f"[DEBUG]   Ranking angle {angle}...")
            model_images = self._load_single_angle_images(task_id, angle, models)

            if model_images:
                models_with_images.update(model_images.keys())
                angle_rankings[angle] = await self._rank_single_angle(
                    task_id, task_prompt, angle, model_images
                )

        models_to_rank = sorted(models_with_images)

        if not models_to_rank:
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

        print(f"[DEBUG] Found {len(models_to_rank)} models with images")

        # Aggregate per-angle rankings
        final_ranking, agreement_metrics, agreement_score, combined_rankings = \
            self._aggregate_angle_rankings(angle_rankings, models_to_rank)

        # Check if needs human review
        needs_review, flag_reasons = check_needs_review(
            agreement_metrics, combined_rankings, self.flagging_config
        )

        return TaskRankingResult(
            task_id=task_id,
            prompt=task_prompt,
            models_evaluated=models_to_rank,
            final_ranking=final_ranking,
            judge_rankings=combined_rankings,
            agreement_metrics=agreement_metrics,
            agreement_score=agreement_score,
            needs_human_review=needs_review,
            flag_reasons=flag_reasons,
        )

    async def rank_all_tasks(
        self,
        tasks: Dict[str, str],
        models: Optional[List[str]] = None,
        max_concurrent_tasks: int = 5,
        progress_callback: Optional[callable] = None,
        delay_between_tasks: float = 0.0,
        completed_tasks: Optional[Dict[str, TaskRankingResult]] = None,
        save_callback: Optional[callable] = None,
    ) -> Dict[str, TaskRankingResult]:
        """Rank all tasks using per-angle strategy.

        Args:
            tasks: Dict mapping task_id -> task_prompt
            models: Optional list of model names to evaluate
            max_concurrent_tasks: Maximum concurrent task evaluations
            progress_callback: Optional callback(task_id, current, total)
            delay_between_tasks: Delay in seconds between tasks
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

        print(f"[DEBUG] Per-angle rank_all_tasks: {len(pending_tasks)} pending tasks")
        semaphore = asyncio.Semaphore(max_concurrent_tasks)
        total = len(tasks)
        completed = skipped

        async def process_task(task_id: str, prompt: str) -> Tuple[str, TaskRankingResult]:
            nonlocal completed
            async with semaphore:
                if delay_between_tasks > 0 and completed > skipped:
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
