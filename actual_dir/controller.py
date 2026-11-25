import random

from state import GameState, initialize_board
from dice import opening_roll, start_turn
from rules import apply_turn, apply_unchecked, legal_turns
from scoring import get_game_result, get_winner


class GameController:
    def __init__(self, rng=None):
        self.rng = rng if rng is not None else random.Random()
        self.game = GameState(board=initialize_board())
        first, dice = opening_roll(self.rng)
        self.game.current_player = first
        self.game.dice = dice
        self.turns = legal_turns(self.game)
        self.chosen = []
        self.selected = None
        self.work = self.game.clone()
        p1_die, p2_die = dice
        starter = "Player 1" if first == 1 else "Player 2"
        self.message = (
            f"Opening roll: Player 1 rolled {p1_die}, Player 2 rolled {p2_die}. "
            f"{starter} starts and plays both dice."
        )

    # ------------------------------------------------------------ queries
    def winner(self):
        return get_winner(self.game)

    def board(self):
        return self.work if self.work is not None else self.game

    def available(self):
        """Next possible single moves, given the moves already chosen this turn."""
        n = len(self.chosen)
        moves = []
        for turn in self.turns:
            if len(turn) > n and turn[:n] == self.chosen and turn[n] not in moves:
                moves.append(turn[n])
        return moves

    def can_roll(self):
        return self.winner() is None and not self.game.dice

    def can_pass(self):
        return self.turns == [[]]

    def can_undo(self):
        return bool(self.chosen)

    def result(self):
        return get_game_result(self.game)

    # ------------------------------------------------------------ actions
    def roll(self):
        if not self.can_roll():
            return
        start_turn(self.game, self.rng)
        self.turns = legal_turns(self.game)
        self.chosen = []
        self.selected = None
        self.work = self.game.clone()
        self.message = (
            "No legal moves with these dice. Pass to continue."
            if self.can_pass()
            else "Click a checker, then where it goes."
        )

    def pass_turn(self):
        if self.can_pass():
            apply_turn(self.game, [])
            self.after_turn()

    def undo(self):
        if not self.can_undo():
            return
        self.chosen.pop()
        self.work = self.game.clone()
        for move in self.chosen:
            apply_unchecked(self.work, move, self.game.current_player)
        self.selected = None
        self.message = "Move undone."

    def button(self, name):
        actions = {"roll": self.roll, "pass": self.pass_turn, "undo": self.undo}
        if name in actions:
            actions[name]()

    def on_click(self, target):
        if not self.turns or self.can_pass():
            return

        options = self.available()
        if self.selected is not None:
            start = None if self.selected == "bar" else self.selected
            end = None if target == "off" else target
            matches = [m for m in options if m.start == start and m.end == end]
            if matches:
                self.apply_move(matches[0])
                return

        source = None if target == "bar" else target
        if any(m.start == source for m in options):
            self.selected = target
            self.message = "Now click where it should go."
        else:
            self.selected = None
            self.message = "No legal move from there."

    def apply_move(self, move):
        apply_unchecked(self.work, move, self.game.current_player)
        self.chosen.append(move)
        self.selected = None
        if len(self.chosen) == len(self.turns[0]):
            apply_turn(self.game, self.chosen)
            self.after_turn()
        else:
            self.message = "Choose the next move."

    def after_turn(self):
        self.turns = []
        self.chosen = []
        self.work = None
        self.selected = None
        result = self.result()
        if result is None:
            self.message = "Turn finished. Press R to roll."
        else:
            name = "Player 1" if result["winner"] == 1 else "Player 2"
            self.message = f"{name} wins {result['type']}, {result['points']} point(s)."