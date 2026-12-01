"""
Bearing-off heuristics.

Only active once every one of the player's checkers is inside their
home board (or already off). Before that, these functions return 0,
so they don't interfere with the normal evaluation.

Two penalties:
  gap   - an empty home point below a higher occupied point. Dice
          that would have borne off a checker from that point are wasted.
  stack - checkers piled on the high points beyond two per point.
          They need big dice to clear, which slows bearing off.
"""

BEAROFF_WEIGHTS = {
    "gap": 6.0,
    "stack": 2.0,
}


def _home_indices(player):
    return range(18, 24) if player == 1 else range(0, 6)


def _distance(index, player):
    """Pips from the checker to bearing off (1 to 6 inside home)."""
    return 24 - index if player == 1 else index + 1


def outside_home_count(game, player):
    """Checkers still on the bar or outside the home board."""
    count = game.bar[player]
    home = set(_home_indices(player))

    for index, value in enumerate(game.board):
        if value * player > 0 and index not in home:
            count += value * player

    return count


def is_bearing_off_phase(game, player):
    return outside_home_count(game, player) == 0


def distance_counts(game, player):
    """
    counts[d] = number of our checkers at distance d (d = 1..6).
    Index 0 is unused so counts[d] reads naturally.
    """
    counts = [0] * 7

    for index in _home_indices(player):
        value = game.board[index] * player
        if value > 0:
            counts[_distance(index, player)] += value

    return counts


def gap_count(counts):
    """
    Empty distances below the highest occupied distance.
    Example: counts at distances 6 and 3 only -> gaps at 4 and 5 -> 2.
    """
    highest = 0
    for d in range(1, 7):
        if counts[d] > 0:
            highest = d

    return sum(1 for d in range(1, highest) if counts[d] == 0)


def stack_excess(counts):
    """Checkers beyond two on each point, weighted toward high distances."""
    return sum(
        max(0, counts[d] - 2) * d
        for d in range(1, 7)
    )


def bearoff_term(game, player):
    """
    Score contribution for bearing-off play.
    Returns 0.0 unless the player is in the bearing-off phase.
    Always zero or negative: efficiency is only ever penalized here.
    Bearing checkers off is already rewarded by WEIGHTS["borne_off"].
    """
    if not is_bearing_off_phase(game, player):
        return 0.0

    counts = distance_counts(game, player)

    penalty = (
        BEAROFF_WEIGHTS["gap"] * gap_count(counts)
        + BEAROFF_WEIGHTS["stack"] * stack_excess(counts)
    )

    return -penalty