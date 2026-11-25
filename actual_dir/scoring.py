def get_winner(game):
    if game.winner_override is not None:
        return game.winner_override
    for player in (1, -1):
        if game.borne_off[player] == 15:
            return player
    return None


def get_game_result(game):
    winner = get_winner(game)
    if winner is None:
        return None
    loser = -winner

    if game.winner_override is not None:
        return {
            "winner": winner,
            "loser": loser,
            "type": "Drop",
            "points": game.cube_value,
        }

    multiplier = 1
    result_type = "Single"

    if game.borne_off[loser] == 0:
        if winner == 1:
            loser_in_winner_home = any(game.board[i] < 0 for i in range(18, 24))
        else:
            loser_in_winner_home = any(game.board[i] > 0 for i in range(0, 6))

        if game.bar[loser] > 0 or loser_in_winner_home:
            multiplier = 3
            result_type = "Backgammon"
        else:
            multiplier = 2
            result_type = "Gammon"

    return {
        "winner": winner,
        "loser": loser,
        "type": result_type,
        "points": multiplier * game.cube_value,
    }
