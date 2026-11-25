import random
from scoring import get_winner


def roll_dice():
    d1 = random.randint(1, 6)
    d2 = random.randint(1, 6)
    if d1 == d2:
        return [d1, d1, d1, d1]
    return [d1, d2]


def opening_roll():
    while True:
        player_one_die = random.randint(1, 6)
        player_two_die = random.randint(1, 6)
        if player_one_die != player_two_die:
            break

    first = 1 if player_one_die > player_two_die else -1
    return first, [player_one_die, player_two_die]


def start_turn(game):
    if get_winner(game) is not None:
        raise ValueError("Game has already ended.")

    if game.dice:
        raise ValueError("Current turn already has dice.")

    if game.double_pending_by is not None:
        raise ValueError("Double must be accepted or rejected first.")

    game.dice = roll_dice()
    return game.dice
