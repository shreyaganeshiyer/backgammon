import random
from rules import legal_turns, apply_unchecked


# ============================================================
# CONFIGURATION
# ============================================================

# These weights control how important each strategic feature is.
WEIGHTS = {
    "pip": 1.0,
    "borne_off": 25.0,
    "bar": 35.0,
    "blot": 12.0,
    "hit": 18.0,
    "made_point": 4.0,
    "home_point": 3.0,
    "prime": 5.0,
    "anchor": 6.0,
}


# ============================================================
# BASIC POSITION FEATURES
# ============================================================

def pip_count(game, player):
    """
    Calculate the total distance of a player's checkers
    from being borne off.
    """

    total = game.bar[player] * 25

    for index, value in enumerate(game.board):

        if value * player > 0:

            distance = (
                24 - index
                if player == 1
                else index + 1
            )

            total += abs(value) * distance

    return total


def count_made_points(game, player):
    """
    A made point contains at least two of our checkers.
    """
    return sum(
        1
        for value in game.board
        if value * player >= 2
    )


def count_home_points(game, player):
    """
    Count made points in our home board.
    """

    if player == 1:
        home = range(18, 24)
    else:
        home = range(0, 6)

    return sum(
        1
        for index in home
        if game.board[index] * player >= 2
    )


def count_blots(game, player):
    """
    Count our exposed single checkers.
    """

    return sum(
        1
        for value in game.board
        if value * player == 1
    )


def count_anchors(game, player):
    """
    Count made points in the opponent's home board.
    These points are valuable defensive anchors.
    """

    if player == 1:
        opponent_home = range(0, 6)
    else:
        opponent_home = range(18, 24)

    return sum(
        1
        for index in opponent_home
        if game.board[index] * player >= 2
    )


# ============================================================
# PRIME EVALUATION
# ============================================================

def longest_prime(game, player):
    """
    Find the longest consecutive sequence of made points.
    A prime is a sequence of consecutive blocked points.
    """

    longest = 0
    current = 0

    for value in game.board:

        if value * player >= 2:
            current += 1
            longest = max(longest, current)

        else:
            current = 0

    return longest


# ============================================================
# BLOT SAFETY
# ============================================================

def blot_threats(game, player):
    """
    Estimate how many different opponent die values
    can directly hit each of our blots.

    This is a simple one-die threat estimate.
    """

    opponent = -player
    total_threats = 0

    for target, value in enumerate(game.board):

        if value * player != 1:
            continue

        threatened_by = set()

        for source, opponent_checkers in enumerate(game.board):

            if opponent_checkers * opponent <= 0:
                continue

            for die in range(1, 7):

                destination = source + die * opponent

                if destination == target:
                    threatened_by.add(die)

        total_threats += len(threatened_by)

    return total_threats


# ============================================================
# POSITION EVALUATION
# ============================================================

def evaluate_side(game, player):
    """
    Evaluate a position from one player's perspective.

    Higher scores represent better positions.
    """

    score = 0.0

    # 1. Pip count: fewer remaining pips is better.
    score -= WEIGHTS["pip"] * pip_count(game, player)

    # 2. Checkers already borne off.
    score += WEIGHTS["borne_off"] * game.borne_off[player]

    # 3. Checkers waiting on the bar.
    score -= WEIGHTS["bar"] * game.bar[player]

    # 4. Made points.
    score += WEIGHTS["made_point"] * count_made_points(game, player)

    # 5. Strong home board.
    score += WEIGHTS["home_point"] * count_home_points(game, player)

    # 6. Defensive anchors.
    score += WEIGHTS["anchor"] * count_anchors(game, player)

    # 7. Prime formation.
    prime_length = longest_prime(game, player)

    if prime_length >= 2:
        score += WEIGHTS["prime"] * (prime_length - 1) ** 2

    # 8. Exposed blots.
    score -= WEIGHTS["blot"] * count_blots(game, player)

    # 9. Vulnerability to direct hits.
    score -= 3.0 * blot_threats(game, player)

    return score


def evaluate_position(game, player):
    """
    Evaluate the complete board from the given player's
    perspective.

    Positive score = advantage for player.
    Negative score = advantage for opponent.
    """

    if game.borne_off[player] == 15:
        return 100000.0

    if game.borne_off[-player] == 15:
        return -100000.0

    own_score = evaluate_side(game, player)
    opponent_score = evaluate_side(game, -player)

    # Reward hitting the opponent by putting checkers on the bar.
    hit_bonus = (
        WEIGHTS["hit"]
        * game.bar[-player]
    )

    return own_score - opponent_score + hit_bonus


# ============================================================
# AI MOVE SELECTION
# ============================================================

def choose_turn(game, player=None, rng=None):
    """
    Find the best complete legal turn using heuristic evaluation.

    Returns:
        A list of Move objects representing the selected turn.

    The original game state is never modified.
    """

    if player is None:
        player = game.current_player

    if player not in (1, -1):
        raise ValueError("Player must be 1 or -1.")

    if player != game.current_player:
        raise ValueError("It is not this player's turn.")

    if not game.dice:
        return []

    if game.borne_off[player] == 15 or game.borne_off[-player] == 15:
        return []

    possible_turns = legal_turns(game, player)

    if not possible_turns:
        return []

    best_score = float("-inf")
    best_turns = []

    for turn in possible_turns:

        # Never modify the actual game.
        simulated = game.clone()

        # Simulate the complete legal turn.
        for move in turn:
            apply_unchecked(simulated, move, player)

        # Evaluate the resulting position.
        score = evaluate_position(simulated, player)

        if score > best_score:
            best_score = score
            best_turns = [turn]

        elif score == best_score:
            best_turns.append(turn)

    # Randomize equally scoring moves to avoid repetitive play.
    if rng is None:
        rng = random.Random()

    return list(rng.choice(best_turns))
