from scoring import get_winner


def offer_double(game, player):
    if get_winner(game) is not None:
        return False
    if player != game.current_player:
        return False
    if game.dice:
        return False
    if game.double_pending_by is not None:
        return False
    if game.cube_owner not in (None, player):
        return False
    if game.cube_value >= 64:
        return False

    game.double_pending_by = player
    return True


def accept_double(game, player):
    offerer = game.double_pending_by
    if offerer is None or player != -offerer:
        return False

    game.cube_value *= 2
    game.cube_owner = player
    game.double_pending_by = None
    return True


def reject_double(game, player):
    offerer = game.double_pending_by
    if offerer is None or player != -offerer:
        return False

    game.winner_override = offerer
    game.double_pending_by = None
    return True
