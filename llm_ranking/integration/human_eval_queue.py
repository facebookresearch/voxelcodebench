"""Integration with HumanEvaluationApp for flagged task review."""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

from ..schemas.ranking import RankingOutput, TaskRankingResult, FlagReason


@dataclass
class FlaggedTask:
    """A task flagged for human review."""
    task_id: str
    prompt: str
    flag_reasons: List[str]
    judge_rankings: List[Dict[str, Any]]
    final_ranking: List[str]
    agreement_score: float
    agreement_metrics: Dict[str, Any]
    models: List[str]
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    resolved: bool = False
    resolution: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "task_id": self.task_id,
            "prompt": self.prompt,
            "flag_reasons": self.flag_reasons,
            "judge_rankings": self.judge_rankings,
            "final_ranking": self.final_ranking,
            "agreement_score": self.agreement_score,
            "agreement_metrics": self.agreement_metrics,
            "models": self.models,
            "created_at": self.created_at,
            "resolved": self.resolved,
            "resolution": self.resolution,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FlaggedTask":
        """Create from dictionary."""
        return cls(
            task_id=data["task_id"],
            prompt=data["prompt"],
            flag_reasons=data["flag_reasons"],
            judge_rankings=data["judge_rankings"],
            final_ranking=data["final_ranking"],
            agreement_score=data["agreement_score"],
            agreement_metrics=data["agreement_metrics"],
            models=data["models"],
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            resolved=data.get("resolved", False),
            resolution=data.get("resolution"),
        )


class FlaggedTaskQueue:
    """Manages the queue of flagged tasks for human review."""

    def __init__(self, queue_file: str = "llm_flagged_queue.json"):
        """Initialize queue.

        Args:
            queue_file: Path to the queue JSON file
        """
        self.queue_file = Path(queue_file)
        self.tasks: Dict[str, FlaggedTask] = {}
        self._load()

    def _load(self):
        """Load queue from file."""
        if self.queue_file.exists():
            with open(self.queue_file, 'r') as f:
                data = json.load(f)
                for task_data in data.get("tasks", []):
                    task = FlaggedTask.from_dict(task_data)
                    self.tasks[task.task_id] = task

    def _save(self):
        """Save queue to file."""
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "total_tasks": len(self.tasks),
            "pending": sum(1 for t in self.tasks.values() if not t.resolved),
            "resolved": sum(1 for t in self.tasks.values() if t.resolved),
            "tasks": [t.to_dict() for t in self.tasks.values()],
        }
        self.queue_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.queue_file, 'w') as f:
            json.dump(data, f, indent=2)

    def add_from_ranking_result(self, result: TaskRankingResult):
        """Add a task from ranking result if it needs review.

        Args:
            result: Task ranking result
        """
        if not result.needs_human_review:
            return

        flagged_task = FlaggedTask(
            task_id=result.task_id,
            prompt=result.prompt,
            flag_reasons=[fr.value for fr in result.flag_reasons],
            judge_rankings=[
                {
                    "judge_name": jr.judge_name,
                    "ranking": jr.ranking,
                    "confidence": jr.confidence,
                    "reasoning": jr.reasoning,
                    "quality_scores": jr.quality_scores,
                    "faithfulness_scores": jr.faithfulness_scores,
                    "error": jr.error,
                }
                for jr in result.judge_rankings
            ],
            final_ranking=result.final_ranking,
            agreement_score=result.agreement_score,
            agreement_metrics={
                "kendall_tau_avg": result.agreement_metrics.kendall_tau_avg,
                "majority_vote_percent": result.agreement_metrics.majority_vote_percent,
                "rank_variance": result.agreement_metrics.rank_variance,
                "borda_scores": result.agreement_metrics.borda_scores,
            },
            models=result.models_evaluated,
        )

        self.tasks[result.task_id] = flagged_task
        self._save()

    def add_from_ranking_output(self, output: RankingOutput):
        """Add all flagged tasks from ranking output.

        Args:
            output: Complete ranking output
        """
        for task_id in output.flagged_for_review:
            if task_id in output.task_rankings:
                self.add_from_ranking_result(output.task_rankings[task_id])

    def get_pending_tasks(self) -> List[FlaggedTask]:
        """Get all pending (unresolved) tasks.

        Returns:
            List of pending flagged tasks
        """
        return [t for t in self.tasks.values() if not t.resolved]

    def get_task(self, task_id: str) -> Optional[FlaggedTask]:
        """Get a specific task.

        Args:
            task_id: Task identifier

        Returns:
            FlaggedTask or None
        """
        return self.tasks.get(task_id)

    def resolve_task(
        self,
        task_id: str,
        human_ranking: List[str],
        best_model: str,
        notes: str = "",
    ):
        """Resolve a flagged task with human decision.

        Args:
            task_id: Task identifier
            human_ranking: Human-provided ranking
            best_model: Human-selected best model
            notes: Optional notes
        """
        if task_id not in self.tasks:
            return

        self.tasks[task_id].resolved = True
        self.tasks[task_id].resolution = {
            "human_ranking": human_ranking,
            "best_model": best_model,
            "notes": notes,
            "resolved_at": datetime.utcnow().isoformat(),
        }
        self._save()

    def get_statistics(self) -> Dict[str, Any]:
        """Get queue statistics.

        Returns:
            Dict with statistics
        """
        pending = [t for t in self.tasks.values() if not t.resolved]
        resolved = [t for t in self.tasks.values() if t.resolved]

        # Count reasons
        reason_counts: Dict[str, int] = {}
        for task in pending:
            for reason in task.flag_reasons:
                reason_counts[reason] = reason_counts.get(reason, 0) + 1

        return {
            "total": len(self.tasks),
            "pending": len(pending),
            "resolved": len(resolved),
            "avg_agreement_score": (
                sum(t.agreement_score for t in pending) / len(pending)
                if pending else 0.0
            ),
            "flag_reasons": reason_counts,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Export queue as dictionary.

        Returns:
            Queue data as dict
        """
        stats = self.get_statistics()
        return {
            "metadata": {
                "updated_at": datetime.utcnow().isoformat(),
                **stats,
            },
            "tasks": [t.to_dict() for t in self.tasks.values()],
        }


def export_flagged_tasks(
    ranking_output: RankingOutput,
    output_file: str,
) -> int:
    """Export flagged tasks to a file for HumanEvaluationApp.

    Args:
        ranking_output: Complete ranking output
        output_file: Path to output file

    Returns:
        Number of tasks exported
    """
    queue = FlaggedTaskQueue(output_file)
    queue.add_from_ranking_output(ranking_output)
    return len(queue.get_pending_tasks())


def load_flagged_tasks(queue_file: str) -> FlaggedTaskQueue:
    """Load flagged tasks from file.

    Args:
        queue_file: Path to queue file

    Returns:
        FlaggedTaskQueue instance
    """
    return FlaggedTaskQueue(queue_file)
