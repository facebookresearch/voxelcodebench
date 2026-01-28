"""Flagging logic for identifying tasks needing human review."""

from dataclasses import dataclass
from typing import List, Tuple

from ..schemas.ranking import FlagReason, AgreementMetrics, JudgeRanking


@dataclass
class FlaggingConfig:
    """Configuration for flagging thresholds."""

    # Minimum Kendall's tau average before flagging (full mode only)
    min_kendall_tau: float = 0.6

    # Minimum majority vote percentage before flagging (full mode only)
    min_majority_vote: float = 50.0

    # Maximum rank variance before flagging (full mode only)
    max_rank_variance: float = 1.5

    # Minimum number of valid judges required
    min_judges: int = 2

    # Use simplified flagging (only flag if no majority on top-1)
    # If True: only flags when judges can't agree on #1 model
    # If False: uses full metrics (Kendall tau, variance, etc.)
    top1_majority_only: bool = True


class FlaggingEngine:
    """Determine if tasks need human review based on agreement metrics."""

    def __init__(self, config: FlaggingConfig = None):
        """Initialize flagging engine.

        Args:
            config: Flagging configuration (uses defaults if None)
        """
        self.config = config or FlaggingConfig()

    def check_needs_review(
        self,
        agreement_metrics: AgreementMetrics,
        judge_rankings: List[JudgeRanking],
    ) -> Tuple[bool, List[FlagReason]]:
        """Check if a task needs human review.

        Args:
            agreement_metrics: Computed agreement metrics
            judge_rankings: List of judge rankings

        Returns:
            Tuple of (needs_review, list_of_reasons)
        """
        reasons = []

        # Get valid judges (no errors, has ranking)
        valid_judges = [jr for jr in judge_rankings if not jr.error and jr.ranking]

        # Only flag for judge errors if majority of judges failed
        total_judges = len(judge_rankings)
        if total_judges > 0 and len(valid_judges) < total_judges / 2:
            reasons.append(FlagReason.JUDGE_ERROR)
            return True, reasons

        # Need at least min_judges valid judges
        if len(valid_judges) < self.config.min_judges:
            reasons.append(FlagReason.JUDGE_ERROR)
            return True, reasons

        # Simplified mode: only check if majority agrees on top-1
        if self.config.top1_majority_only:
            # Count top-1 votes among valid judges
            top1_votes = {}
            for jr in valid_judges:
                if jr.ranking:
                    winner = jr.ranking[0]
                    top1_votes[winner] = top1_votes.get(winner, 0) + 1

            # Check if any model has majority among valid judges
            total_votes = len(valid_judges)
            has_majority = any(
                votes > total_votes / 2
                for votes in top1_votes.values()
            )

            if not has_majority:
                reasons.append(FlagReason.LOW_MAJORITY_VOTE)

            # Return result
            needs_review = len(reasons) > 0
            return needs_review, reasons

        # Full mode: check all metrics
        # Check Kendall's tau
        if agreement_metrics.kendall_tau_avg < self.config.min_kendall_tau:
            reasons.append(FlagReason.LOW_KENDALL_TAU)

        # Check majority vote
        if agreement_metrics.majority_vote_percent < self.config.min_majority_vote:
            reasons.append(FlagReason.LOW_MAJORITY_VOTE)

        # Check rank variance
        if agreement_metrics.rank_variance > self.config.max_rank_variance:
            reasons.append(FlagReason.HIGH_RANK_VARIANCE)

        # Deduplicate reasons
        reasons = list(set(reasons))

        needs_review = len(reasons) > 0
        return needs_review, reasons


def check_needs_review(
    agreement_metrics: AgreementMetrics,
    judge_rankings: List[JudgeRanking],
    config: FlaggingConfig = None,
) -> Tuple[bool, List[FlagReason]]:
    """Convenience function to check if task needs review.

    Args:
        agreement_metrics: Computed agreement metrics
        judge_rankings: List of judge rankings
        config: Optional flagging configuration

    Returns:
        Tuple of (needs_review, list_of_reasons)
    """
    engine = FlaggingEngine(config)
    return engine.check_needs_review(agreement_metrics, judge_rankings)
