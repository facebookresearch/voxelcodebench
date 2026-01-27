"""Consistency metrics and aggregation for LLM rankings."""

from .metrics import (
    kendall_tau,
    compute_pairwise_kendall_tau,
    borda_count,
    rank_variance,
    majority_vote_percent,
)
from .aggregator import RankingAggregator, aggregate_rankings
from .flagging import FlaggingConfig, FlaggingEngine, check_needs_review

__all__ = [
    "kendall_tau",
    "compute_pairwise_kendall_tau",
    "borda_count",
    "rank_variance",
    "majority_vote_percent",
    "RankingAggregator",
    "aggregate_rankings",
    "FlaggingConfig",
    "FlaggingEngine",
    "check_needs_review",
]
