"""Flagging logic for identifying tasks needing human review."""

from dataclasses import dataclass
from typing import List, Tuple

from ..schemas.ranking import FlagReason, AgreementMetrics, JudgeRanking


@dataclass
class FlaggingConfig:
    """Configuration for flagging thresholds."""

    # Minimum Kendall's tau average before flagging
    min_kendall_tau: float = 0.6

    # Minimum majority vote percentage before flagging
    min_majority_vote: float = 60.0

    # Maximum rank variance before flagging
    max_rank_variance: float = 1.5

    # Minimum number of judges required
    min_judges: int = 2

    # Flag if any judge had an error
    flag_on_judge_error: bool = True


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

        # Check for judge errors
        if self.config.flag_on_judge_error:
            error_judges = [jr for jr in judge_rankings if jr.error]
            if error_judges:
                reasons.append(FlagReason.JUDGE_ERROR)

        # Check number of valid judges
        valid_judges = [jr for jr in judge_rankings if not jr.error and jr.ranking]
        if len(valid_judges) < self.config.min_judges:
            reasons.append(FlagReason.JUDGE_ERROR)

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
