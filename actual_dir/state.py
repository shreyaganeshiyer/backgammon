from dataclasses import dataclass, field
from typing import NamedTuple, Optional
import copy


class Move(NamedTuple):
    start: Optional[int]
    end: Optional[int]
    die: int


@dataclass
class GameState:
    board: list = field(default_factory=lambda: [0] * 24)
    bar: dict = field(default_factory=lambda: {1: 0, -1: 0})
    borne_off: dict = field(default_factory=lambda: {1: 0, -1: 0})
    current_player: int = 1
    dice: list = field(default_factory=list)
    cube_value: int = 1
    cube_owner: Optional[int] = None
    double_pending_by: Optional[int] = None
    winner_override: Optional[int] = None

    def clone(self):
        return copy.deepcopy(self)


def initialize_board():
    board = [0] * 24

    # Player 1: positive checkers
    board[0] = 2
    board[11] = 5
    board[16] = 3
    board[18] = 5

    # Player 2: negative checkers
    board[5] = -5
    board[7] = -3
    board[12] = -5
    board[23] = -2

    return board


def new_game():
    return GameState(board=initialize_board())


def validate_state(game):
    if len(game.board) != 24:
        return False

    if game.current_player not in (1, -1):
        return False

    for player in (1, -1):
        if game.bar[player] < 0 or game.borne_off[player] < 0 or game.borne_off[player] > 15:
            return False

        board_count = sum(
            abs(value)
            for value in game.board
            if value * player > 0
        )
        total = board_count + game.bar[player] + game.borne_off[player]
        if total != 15:
            return False

    for die in game.dice:
        if not 1 <= die <= 6:
            return False

    return True
