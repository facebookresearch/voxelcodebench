"""Ranking result schemas for LLM-based screenshot evaluation."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class FlagReason(Enum):
    """Reasons for flagging a task for human review."""
    LOW_KENDALL_TAU = "low_kendall_tau"
    LOW_MAJORITY_VOTE = "low_majority_vote"
    HIGH_RANK_VARIANCE = "high_rank_variance"
    JUDGE_ERROR = "judge_error"


@dataclass
class AngleRanking:
    """A judge's ranking for a specific angle."""
    angle: str  # e.g., "000deg", "090deg"
    ranking: List[str]  # Model names in order (best to worst)
    confidence: float
    reasoning: str
    quality_scores: Dict[str, float] = field(default_factory=dict)
    faithfulness_scores: Dict[str, float] = field(default_factory=dict)


@dataclass
class JudgeRanking:
    """A single judge's ranking for a task."""
    judge_name: str
    ranking: List[str]  # Model names in order (best to worst)
    confidence: float  # 0-1 confidence score
    reasoning: str
    quality_scores: Dict[str, float] = field(default_factory=dict)  # Model -> quality score
    faithfulness_scores: Dict[str, float] = field(default_factory=dict)  # Model -> faithfulness score
    error: Optional[str] = None  # Error message if evaluation failed
    per_angle_rankings: Optional[List[AngleRanking]] = None  # Per-angle details (for per-angle strategy)


@dataclass
class AgreementMetrics:
    """Metrics measuring agreement between judges."""
    kendall_tau_avg: float  # Average pairwise Kendall's tau
    kendall_tau_matrix: Dict[str, Dict[str, float]]  # Pairwise tau values
    majority_vote_percent: float  # % of judges agreeing on first place
    rank_variance: float  # Average variance in rank assignments
    borda_scores: Dict[str, float]  # Borda count for each model


@dataclass
class TaskRankingResult:
    """Complete ranking result for a single task."""
    task_id: str
    prompt: str
    models_evaluated: List[str]
    final_ranking: List[str]  # Aggregated ranking (best to worst)
    judge_rankings: List[JudgeRanking]
    agreement_metrics: AgreementMetrics
    agreement_score: float  # Overall agreement (0-1)
    needs_human_review: bool
    flag_reasons: List[FlagReason] = field(default_factory=list)
    human_resolution: Optional[Dict[str, Any]] = None  # Filled in by human review


@dataclass
class RankingOutput:
    """Complete output from the ranking pipeline."""
    metadata: Dict[str, Any]
    task_rankings: Dict[str, TaskRankingResult]
    flagged_for_review: List[str]  # Task IDs needing human review
    summary: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "metadata": self.metadata,
            "task_rankings": {
                task_id: {
                    "task_id": result.task_id,
                    "prompt": result.prompt,
                    "models_evaluated": result.models_evaluated,
                    "final_ranking": result.final_ranking,
                    "judge_rankings": [
                        {
                            "judge_name": jr.judge_name,
                            "ranking": jr.ranking,
                            "confidence": jr.confidence,
                            "reasoning": jr.reasoning,
                            "quality_scores": jr.quality_scores,
                            "faithfulness_scores": jr.faithfulness_scores,
                            "error": jr.error,
                            "per_angle_rankings": [
                                {
                                    "angle": ar.angle,
                                    "ranking": ar.ranking,
                                    "confidence": ar.confidence,
                                    "reasoning": ar.reasoning,
                                    "quality_scores": ar.quality_scores,
                                    "faithfulness_scores": ar.faithfulness_scores,
                                }
                                for ar in jr.per_angle_rankings
                            ] if jr.per_angle_rankings else None,
                        }
                        for jr in result.judge_rankings
                    ],
                    "agreement_metrics": {
                        "kendall_tau_avg": result.agreement_metrics.kendall_tau_avg,
                        "kendall_tau_matrix": result.agreement_metrics.kendall_tau_matrix,
                        "majority_vote_percent": result.agreement_metrics.majority_vote_percent,
                        "rank_variance": result.agreement_metrics.rank_variance,
                        "borda_scores": result.agreement_metrics.borda_scores,
                    },
                    "agreement_score": result.agreement_score,
                    "needs_human_review": result.needs_human_review,
                    "flag_reasons": [fr.value for fr in result.flag_reasons],
                    "human_resolution": result.human_resolution,
                }
                for task_id, result in self.task_rankings.items()
            },
            "flagged_for_review": self.flagged_for_review,
            "summary": self.summary,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RankingOutput":
        """Create from dictionary."""
        task_rankings = {}
        for task_id, result_data in data.get("task_rankings", {}).items():
            judge_rankings = []
            for jr in result_data.get("judge_rankings", []):
                # Parse per-angle rankings if present
                per_angle_rankings = None
                if jr.get("per_angle_rankings"):
                    per_angle_rankings = [
                        AngleRanking(
                            angle=ar["angle"],
                            ranking=ar["ranking"],
                            confidence=ar["confidence"],
                            reasoning=ar["reasoning"],
                            quality_scores=ar.get("quality_scores", {}),
                            faithfulness_scores=ar.get("faithfulness_scores", {}),
                        )
                        for ar in jr["per_angle_rankings"]
                    ]

                judge_rankings.append(JudgeRanking(
                    judge_name=jr["judge_name"],
                    ranking=jr["ranking"],
                    confidence=jr["confidence"],
                    reasoning=jr["reasoning"],
                    quality_scores=jr.get("quality_scores", {}),
                    faithfulness_scores=jr.get("faithfulness_scores", {}),
                    error=jr.get("error"),
                    per_angle_rankings=per_angle_rankings,
                ))

            metrics_data = result_data.get("agreement_metrics", {})
            agreement_metrics = AgreementMetrics(
                kendall_tau_avg=metrics_data.get("kendall_tau_avg", 0.0),
                kendall_tau_matrix=metrics_data.get("kendall_tau_matrix", {}),
                majority_vote_percent=metrics_data.get("majority_vote_percent", 0.0),
                rank_variance=metrics_data.get("rank_variance", 0.0),
                borda_scores=metrics_data.get("borda_scores", {}),
            )

            task_rankings[task_id] = TaskRankingResult(
                task_id=result_data["task_id"],
                prompt=result_data.get("prompt", ""),
                models_evaluated=result_data.get("models_evaluated", []),
                final_ranking=result_data.get("final_ranking", []),
                judge_rankings=judge_rankings,
                agreement_metrics=agreement_metrics,
                agreement_score=result_data.get("agreement_score", 0.0),
                needs_human_review=result_data.get("needs_human_review", False),
                flag_reasons=[FlagReason(fr) for fr in result_data.get("flag_reasons", [])],
                human_resolution=result_data.get("human_resolution"),
            )

        return cls(
            metadata=data.get("metadata", {}),
            task_rankings=task_rankings,
            flagged_for_review=data.get("flagged_for_review", []),
            summary=data.get("summary", {}),
        )
