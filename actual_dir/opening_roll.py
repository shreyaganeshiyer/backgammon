import random


def opening_roll():
    while True:
        player_one_die = random.randint(1, 6)
        player_two_die = random.randint(1, 6)
        if player_one_die != player_two_die:
            break

    first = 1 if player_one_die > player_two_die else -1
    return first, [player_one_die, player_two_die]