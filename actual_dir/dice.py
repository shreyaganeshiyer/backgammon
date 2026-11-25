import random
from scoring import get_winner


def _rng_or_default(rng):
    return rng if rng is not None else random.Random()


def roll_dice(rng=None):
    rng = _rng_or_default(rng)
    d1 = rng.randint(1, 6)
    d2 = rng.randint(1, 6)
    if d1 == d2:
        return [d1, d1, d1, d1]
    return [d1, d2]


def opening_roll(rng=None):
    rng = _rng_or_default(rng)
    while True:
        player_one_die = rng.randint(1, 6)
        player_two_die = rng.randint(1, 6)
        if player_one_die != player_two_die:
            break

    first = 1 if player_one_die > player_two_die else -1
    return first, [player_one_die, player_two_die]


def start_turn(game, rng=None):
    if get_winner(game) is not None:
        raise ValueError("Game has already ended.")

    if game.dice:
        raise ValueError("Current turn already has dice.")

    game.dice = roll_dice(rng)
    return game.dice