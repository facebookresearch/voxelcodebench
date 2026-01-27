"""Ranking aggregation from multiple judges."""

from typing import Dict, List, Tuple

from .metrics import (
    compute_pairwise_kendall_tau,
    borda_count,
    rank_variance,
    majority_vote_percent,
)
from ..schemas.ranking import JudgeRanking, AgreementMetrics


class RankingAggregator:
    """Aggregate rankings from multiple LLM judges."""

    def __init__(self):
        """Initialize aggregator."""
        pass

    def aggregate(
        self,
        judge_rankings: List[JudgeRanking],
        models: List[str],
    ) -> Tuple[List[str], AgreementMetrics, float]:
        """Aggregate multiple judge rankings into a final ranking.

        Args:
            judge_rankings: List of rankings from individual judges
            models: List of all models being ranked

        Returns:
            Tuple of (final_ranking, agreement_metrics, agreement_score)
        """
        if not judge_rankings:
            return (
                models,
                AgreementMetrics(
                    kendall_tau_avg=0.0,
                    kendall_tau_matrix={},
                    majority_vote_percent=0.0,
                    rank_variance=0.0,
                    borda_scores={},
                ),
                0.0,
            )

        # Extract rankings from judges (excluding those with errors)
        valid_rankings = {
            jr.judge_name: jr.ranking
            for jr in judge_rankings
            if jr.ranking and not jr.error
        }

        rankings_list = list(valid_rankings.values())

        if not rankings_list:
            return (
                models,
                AgreementMetrics(
                    kendall_tau_avg=0.0,
                    kendall_tau_matrix={},
                    majority_vote_percent=0.0,
                    rank_variance=0.0,
                    borda_scores={},
                ),
                0.0,
            )

        # Compute agreement metrics
        tau_matrix, avg_tau = compute_pairwise_kendall_tau(valid_rankings)
        borda_scores = borda_count(rankings_list, models)
        variance = rank_variance(rankings_list, models)
        majority_pct = majority_vote_percent(rankings_list)

        # Aggregate final ranking using Borda scores
        final_ranking = sorted(
            models,
            key=lambda m: borda_scores.get(m, 0),
            reverse=True  # Higher scores first
        )

        # Calculate overall agreement score (0-1)
        # Combine multiple factors
        agreement_score = self._compute_agreement_score(
            avg_tau, majority_pct, variance, len(models)
        )

        agreement_metrics = AgreementMetrics(
            kendall_tau_avg=avg_tau,
            kendall_tau_matrix=tau_matrix,
            majority_vote_percent=majority_pct,
            rank_variance=variance,
            borda_scores=borda_scores,
        )

        return final_ranking, agreement_metrics, agreement_score

    def _compute_agreement_score(
        self,
        avg_tau: float,
        majority_pct: float,
        variance: float,
        n_models: int,
    ) -> float:
        """Compute an overall agreement score.

        Args:
            avg_tau: Average Kendall's tau
            majority_pct: Majority vote percentage (0-100)
            variance: Rank variance
            n_models: Number of models

        Returns:
            Agreement score (0-1)
        """
        # Normalize components
        tau_score = (avg_tau + 1) / 2  # Map -1,1 to 0,1
        majority_score = majority_pct / 100  # Map 0-100 to 0-1

        # Variance score: lower is better
        # Max variance is (n-1)^2 for completely random rankings
        max_variance = (n_models - 1) ** 2 if n_models > 1 else 1
        variance_score = 1 - min(variance / max_variance, 1)

        # Weighted combination
        score = (
            0.4 * tau_score +
            0.35 * majority_score +
            0.25 * variance_score
        )

        return max(0.0, min(1.0, score))


def aggregate_rankings(
    judge_rankings: List[JudgeRanking],
    models: List[str],
) -> Tuple[List[str], AgreementMetrics, float]:
    """Convenience function to aggregate rankings.

    Args:
        judge_rankings: List of rankings from individual judges
        models: List of all models being ranked

    Returns:
        Tuple of (final_ranking, agreement_metrics, agreement_score)
    """
    aggregator = RankingAggregator()
    return aggregator.aggregate(judge_rankings, models)
