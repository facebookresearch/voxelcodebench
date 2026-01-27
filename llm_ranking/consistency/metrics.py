"""Statistical metrics for measuring ranking agreement."""

from typing import Dict, List, Tuple
import itertools


def kendall_tau(ranking1: List[str], ranking2: List[str]) -> float:
    """Calculate Kendall's tau rank correlation coefficient.

    Kendall's tau measures the ordinal association between two rankings.
    Values range from -1 (complete disagreement) to 1 (complete agreement).

    Args:
        ranking1: First ranking (list of items best to worst)
        ranking2: Second ranking (list of items best to worst)

    Returns:
        Kendall's tau coefficient (-1 to 1)
    """
    # Get the union of items
    items = list(set(ranking1) | set(ranking2))

    if len(items) < 2:
        return 1.0  # Trivially agree with 0 or 1 item

    # Create rank maps (position in ranking, lower = better)
    def get_rank_map(ranking: List[str]) -> Dict[str, int]:
        # Items not in ranking get worst rank
        rank_map = {item: len(ranking) for item in items}
        for i, item in enumerate(ranking):
            rank_map[item] = i
        return rank_map

    rank1 = get_rank_map(ranking1)
    rank2 = get_rank_map(ranking2)

    # Count concordant and discordant pairs
    concordant = 0
    discordant = 0

    for i, j in itertools.combinations(items, 2):
        # Compare relative ordering
        diff1 = rank1[i] - rank1[j]
        diff2 = rank2[i] - rank2[j]

        if diff1 * diff2 > 0:
            concordant += 1
        elif diff1 * diff2 < 0:
            discordant += 1
        # Ties (diff1 * diff2 == 0) don't count

    n_pairs = len(items) * (len(items) - 1) // 2

    if n_pairs == 0:
        return 1.0

    # Kendall's tau-a
    tau = (concordant - discordant) / n_pairs
    return tau


def compute_pairwise_kendall_tau(
    rankings: Dict[str, List[str]]
) -> Tuple[Dict[str, Dict[str, float]], float]:
    """Compute pairwise Kendall's tau between all judge rankings.

    Args:
        rankings: Dict mapping judge_name -> ranking

    Returns:
        Tuple of (pairwise_tau_matrix, average_tau)
    """
    judge_names = list(rankings.keys())
    n_judges = len(judge_names)

    if n_judges < 2:
        # Only one judge, perfect agreement with itself
        matrix = {judge_names[0]: {judge_names[0]: 1.0}} if judge_names else {}
        return matrix, 1.0

    # Compute pairwise tau
    tau_matrix: Dict[str, Dict[str, float]] = {j: {} for j in judge_names}
    tau_values = []

    for i, j1 in enumerate(judge_names):
        tau_matrix[j1][j1] = 1.0  # Self-correlation

        for j2 in judge_names[i + 1:]:
            tau = kendall_tau(rankings[j1], rankings[j2])
            tau_matrix[j1][j2] = tau
            tau_matrix[j2][j1] = tau
            tau_values.append(tau)

    avg_tau = sum(tau_values) / len(tau_values) if tau_values else 1.0

    return tau_matrix, avg_tau


def borda_count(rankings: List[List[str]], items: List[str]) -> Dict[str, float]:
    """Calculate Borda count scores for ranked items.

    Higher scores indicate better (higher) rankings across judges.

    Args:
        rankings: List of rankings from different judges
        items: List of all items being ranked

    Returns:
        Dict mapping item -> Borda score (normalized 0-1)
    """
    n_items = len(items)

    if n_items == 0:
        return {}

    # Initialize scores
    scores = {item: 0.0 for item in items}

    # For each ranking, give points based on position
    # Best position gets n-1 points, worst gets 0
    for ranking in rankings:
        for pos, item in enumerate(ranking):
            if item in scores:
                points = n_items - 1 - pos
                scores[item] += max(0, points)  # Ensure non-negative

    # Normalize by maximum possible score
    max_score = (n_items - 1) * len(rankings)
    if max_score > 0:
        scores = {item: score / max_score for item, score in scores.items()}

    return scores


def rank_variance(rankings: List[List[str]], items: List[str]) -> float:
    """Calculate average variance in rank assignments across judges.

    Lower variance indicates more agreement on relative positions.

    Args:
        rankings: List of rankings from different judges
        items: List of all items being ranked

    Returns:
        Average rank variance across items
    """
    if not rankings or not items:
        return 0.0

    n_items = len(items)

    # Get rank of each item in each ranking
    def get_rank(ranking: List[str], item: str) -> int:
        try:
            return ranking.index(item)
        except ValueError:
            return n_items  # Not in ranking = worst

    variances = []

    for item in items:
        ranks = [get_rank(r, item) for r in rankings]
        if len(ranks) > 1:
            mean_rank = sum(ranks) / len(ranks)
            variance = sum((r - mean_rank) ** 2 for r in ranks) / len(ranks)
            variances.append(variance)

    return sum(variances) / len(variances) if variances else 0.0


def majority_vote_percent(rankings: List[List[str]]) -> float:
    """Calculate percentage of judges agreeing on first place.

    Args:
        rankings: List of rankings from different judges

    Returns:
        Percentage (0-100) of judges who chose the most common first place
    """
    if not rankings:
        return 0.0

    # Count first-place votes
    first_place_votes: Dict[str, int] = {}

    for ranking in rankings:
        if ranking:
            winner = ranking[0]
            first_place_votes[winner] = first_place_votes.get(winner, 0) + 1

    if not first_place_votes:
        return 0.0

    # Find the maximum votes
    max_votes = max(first_place_votes.values())
    percentage = (max_votes / len(rankings)) * 100

    return percentage
