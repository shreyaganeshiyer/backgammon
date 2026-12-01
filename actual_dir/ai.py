import random
from rules import legal_turns, apply_unchecked
from scoring import get_winner
from bearoff import bearoff_term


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
def phase_progress(game):
    """0.0 at the start of the game, 1.0 when all 30 checkers are off."""
    return (game.borne_off[1] + game.borne_off[-1]) / 30.0


def evaluate_side(game, player):
    """
    Evaluate a position from one player's perspective.
    Higher scores represent better positions.
    Weights shift with game phase: early = structure, late = race.
    """
    score = 0.0

    progress = phase_progress(game)   # 0 early, 1 late
    early = 1.0 - progress

    # 1. Pip count: matters more as the race gets close.
    score -= WEIGHTS["pip"] * (0.5 + progress) * pip_count(game, player)

    # 2. Checkers already borne off.
    score += WEIGHTS["borne_off"] * game.borne_off[player]

    # 3. Checkers waiting on the bar.
    score -= WEIGHTS["bar"] * game.bar[player]

    # 4. Made points: matter most early.
    score += WEIGHTS["made_point"] * (0.5 + early) * count_made_points(game, player)

    # 5. Strong home board: matters more late.
    score += WEIGHTS["home_point"] * (0.5 + progress) * count_home_points(game, player)

    # 6. Defensive anchors.
    score += WEIGHTS["anchor"] * count_anchors(game, player)

    # 7. Prime formation: matters most early.
    prime_length = longest_prime(game, player)
    if prime_length >= 2:
        score += WEIGHTS["prime"] * (0.5 + early) * (prime_length - 1) ** 2

    # 8. Exposed blots.
    score -= WEIGHTS["blot"] * count_blots(game, player)

    # 9. Vulnerability to direct hits.
    score -= 3.0 * blot_threats(game, player)

    # 10. Bearing-off efficiency.
    score += bearoff_term(game, player)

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
    hit_bonus = (WEIGHTS["hit"]* game.bar[-player])

    return own_score - opponent_score + hit_bonus


# ============================================================
# LEVEL 2 - EXPECTIMINIMAX (2-ply with dice probabilities)
# ============================================================

ROLLS = [
    ((a, b), 1 if a == b else 2)
    for a in range(1, 7)
    for b in range(a, 7)
]

SEARCH_WIDTH = 6   # best heuristic turns that get the deeper search
_TABLE = {}        # transposition table


def _dice_for(a, b):
    return [a, a, a, a] if a == b else [a, b]


def position_key(game):
    return (
        tuple(game.board),
        game.bar[1], game.bar[-1],
        game.borne_off[1], game.borne_off[-1],
        game.current_player,
    )


def expected_value(game, player):
    """Opponent picks the reply worst for `player`; average over 21 rolls."""
    if get_winner(game) is not None:
        return evaluate_position(game, player)

    # player has already won!
    key = (position_key(game), player)
    if key in _TABLE:
        return _TABLE[key]

    opponent = -player
    total = 0.0

    for (a, b), weight in ROLLS:
        state = game.clone()
        state.current_player = opponent
        state.dice = _dice_for(a, b)

        # changed this -- If the opponent has no legal moves for some roll - the loop never runs, means our current position itself is the worst for us 
        worst = evaluate_position(state, player)
        seen = set()

        for turn in legal_turns(state, opponent):
            reply = state.clone()
            for move in turn:
                apply_unchecked(reply, move, opponent)

            rkey = position_key(reply)
            if rkey in seen:
                continue
            seen.add(rkey)

            worst = min(worst, evaluate_position(reply, player))

        total += weight * worst

    value = total / 36.0

    #adding to the cache table
    if len(_TABLE) > 50000:
        _TABLE.clear()
    _TABLE[key] = value

    return value


# ============================================================
# AI MOVE SELECTION
# ============================================================

def choose_turn(game, player=None, rng=None, level=2):
    """level 1: heuristic only. level 2: heuristic shortlist + lookahead."""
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

    if rng is None:
        rng = random.Random()

    scored = {}
    for turn in possible_turns:
        simulated = game.clone()
        for move in turn:
            apply_unchecked(simulated, move, player)
    
        key = position_key(simulated)
        if key in scored:
            continue
        scored[key] = (evaluate_position(simulated, player), turn, simulated)

    candidates = sorted(scored.values(), key=lambda item: -item[0])

    if level >= 2 and len(candidates) > 1:
        rescored = []

        for heuristic, turn, simulated in candidates[:SEARCH_WIDTH]:
            value = expected_value(simulated, player) + 0.1 * heuristic
            rescored.append((value, turn))

        best_value = max(v for v, _ in rescored)
        best_turns = [t for v, t in rescored if v == best_value]

        return list(rng.choice(best_turns))

    best_score = candidates[0][0]
    best_turns = [t for s, t, _ in candidates if s == best_score]
    return list(rng.choice(best_turns))
