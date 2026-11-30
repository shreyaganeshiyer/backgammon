import random

from state import GameState, initialize_board
from dice import opening_roll, start_turn
from rules import apply_turn, apply_unchecked, legal_turns
from scoring import get_game_result, get_winner
from ai import choose_turn


class GameController:
    # AI animation timings (milliseconds)
    AI_DICE_DELAY = 1200
    AI_MOVE_DELAY = 900

    def __init__(self, rng=None, human_player=1, vs_ai=True, ai_level=1):
        self.rng = rng if rng is not None else random.Random()
        self.ai_level = ai_level

        self.vs_ai = vs_ai
        self.human_player = human_player
        self.ai_player = -human_player if vs_ai else None

        self.game = GameState(board=initialize_board())

        # Opening roll
        first, dice = opening_roll(self.rng)
        self.game.current_player = first
        self.game.dice = dice

        self.turns = legal_turns(self.game)
        self.chosen = []
        self.selected = None
        self.work = self.game.clone()

        p1_die, p2_die = dice
        starter = self.player_name(first)

        self.message = (
            f"Opening roll: Player 1 rolled {p1_die}, "
            f"Player 2 rolled {p2_die}. "
            f"{starter} starts and plays both dice."
        )

        # AI animation state
        self.ai_turn_active = False
        self.ai_move_queue = []
        self.ai_next_action_ms = None

        # If AI wins the opening roll, prepare its turn.
        self._begin_ai_turn()

    # --------------------------------------------------------
    # PLAYER INFORMATION
    # --------------------------------------------------------

    def is_human_turn(self):
        if not self.vs_ai:
            return True
        return self.game.current_player == self.human_player

    def is_ai_turn(self):
        return (
            self.vs_ai
            and self.game.current_player == self.ai_player
        )

    def player_name(self, player):
        if self.vs_ai and player == self.ai_player:
            return "AI"
        return "Player 1" if player == 1 else "Player 2"

    # --------------------------------------------------------
    # QUERIES
    # --------------------------------------------------------

    def winner(self):
        return get_winner(self.game)

    def board(self):
        return self.work if self.work is not None else self.game

    def available(self):
        if not self.is_human_turn():
            return []

        n = len(self.chosen)
        moves = []

        for turn in self.turns:
            if len(turn) > n and turn[:n] == self.chosen:
                if turn[n] not in moves:
                    moves.append(turn[n])

        return moves

    def can_roll(self):
        return (
            self.winner() is None
            and not self.game.dice
            and self.is_human_turn()
        )

    def can_pass(self):
        return (
            self.is_human_turn()
            and self.turns == [[]]
        )

    def can_undo(self):
        return self.is_human_turn() and bool(self.chosen)

    def result(self):
        return get_game_result(self.game)

    # --------------------------------------------------------
    # HUMAN ACTIONS
    # --------------------------------------------------------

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
        if not self.can_pass():
            return

        apply_turn(self.game, [])
        self.after_turn()

    def undo(self):
        if not self.can_undo():
            return

        self.chosen.pop()
        self.work = self.game.clone()

        for move in self.chosen:
            apply_unchecked(
                self.work,
                move,
                self.game.current_player
            )

        self.selected = None
        self.message = "Move undone."

        def new_game(self):
            self.__init__(self.rng, self.human_player, self.vs_ai, self.ai_level)

    def toggle_level(self):
        self.ai_level = 2 if self.ai_level == 1 else 1

    def level_name(self):
        return "Standard" if self.ai_level == 1 else "Lookahead"

    @staticmethod
    def describe(move):
        src = "bar" if move.start is None else f"point {move.start + 1}"
        dst = "off" if move.end is None else f"point {move.end + 1}"
        return f"{src} to {dst}"

    
    #button handler improved to handle level change
    def new_game(self):
        self.__init__(self.rng, self.human_player, self.vs_ai, self.ai_level)

    def toggle_level(self):
        self.ai_level = 2 if self.ai_level == 1 else 1

    def level_name(self):
        return "Standard" if self.ai_level == 1 else "Lookahead"

    @staticmethod
    def describe(move):
        src = "bar" if move.start is None else f"point {move.start + 1}"
        dst = "off" if move.end is None else f"point {move.end + 1}"
        return f"{src} to {dst}"

    def button(self, name):
        actions = {
            "roll": self.roll,
            "pass": self.pass_turn,
            "undo": self.undo,
            "new": self.new_game,
            "level": self.toggle_level,
        }

        if name in actions:
            actions[name]()

    def on_click(self, target):
        if not self.is_human_turn():
            return

        if not self.turns or self.can_pass():
            return

        options = self.available()

        if self.selected is not None:
            start = None if self.selected == "bar" else self.selected
            end = None if target == "off" else target

            matches = [
                move for move in options
                if move.start == start and move.end == end
            ]

            if matches:
                self.apply_move(matches[0])
                return

        source = None if target == "bar" else target

        if any(move.start == source for move in options):
            self.selected = target
            self.message = "Now click where it should go."
        else:
            self.selected = None
            self.message = "No legal move from there."

    def apply_move(self, move):
        if not self.is_human_turn():
            return

        apply_unchecked(
            self.work,
            move,
            self.game.current_player
        )

        self.chosen.append(move)
        self.selected = None

        if len(self.chosen) == len(self.turns[0]):
            apply_turn(self.game, self.chosen)
            self.after_turn()
        else:
            self.message = "Choose the next move."

    # --------------------------------------------------------
    # AI TURN PREPARATION
    # --------------------------------------------------------

    def _begin_ai_turn(self):
        if not self.is_ai_turn() or self.winner() is not None:
            return

        # Roll automatically if this isn't the opening turn.
        if not self.game.dice:
            start_turn(self.game, self.rng)

        self.turns = legal_turns(self.game, self.ai_player)

        self.chosen = []
        self.selected = None
        self.work = self.game.clone()

        self.ai_turn_active = True
        self.ai_next_action_ms = None

        # No legal moves: AI will pass after the dice display delay.
        if self.turns == [[]]:
            self.ai_move_queue = []
            self.message = "AI rolled. No legal moves — passing soon."
            return

        # AI chooses its best turn and queues the moves for animation.
        best_turn = choose_turn(
            self.game,
            self.ai_player,
            self.rng,
            self.ai_level
        )

        self.ai_move_queue = list(best_turn)
        self.message = "AI rolled. Watch its dice..."

    # --------------------------------------------------------
    # AI ANIMATION — CALLED BY MAIN.PY
    # --------------------------------------------------------

    def update(self, now_ms):
        """
        Advance the AI turn when its timer expires.
        Call this every frame from the Pygame game loop.
        """

        if not self.ai_turn_active:
            return

        # Start the dice display timer.
        if self.ai_next_action_ms is None:
            self.ai_next_action_ms = now_ms + self.AI_DICE_DELAY
            return

        # Wait until the scheduled action time.
        if now_ms < self.ai_next_action_ms:
            return

        # AI has no legal moves: pass.
        if not self.ai_move_queue:
            apply_turn(self.game, [])
            self._finish_ai_turn("AI had no legal moves and passed.")
            return

        # Execute exactly ONE move on the displayed work board.
        move = self.ai_move_queue.pop(0)

        apply_unchecked(
            self.work,
            move,
            self.ai_player
        )

        self.chosen.append(move)

        #message updated to show the move made by AI
        self.message = (
            f"AI moved {self.describe(move)} "
            f"using die {move.die}."
        )

        # All AI moves are now displayed.
        if not self.ai_move_queue:
            apply_turn(self.game, self.chosen)
            self._finish_ai_turn(
                f"AI completed {len(self.chosen)} move(s)."
            )
            return

        # Schedule the next checker move.
        self.ai_next_action_ms = now_ms + self.AI_MOVE_DELAY

    def _finish_ai_turn(self, description):
        self.ai_turn_active = False
        self.ai_move_queue = []
        self.ai_next_action_ms = None

        self.turns = []
        self.chosen = []
        self.selected = None
        self.work = None

        result = self.result()

        if result is not None:
            name = self.player_name(result["winner"])
            self.message = (
                f"{name} wins {result['type']}, "
                f"{result['points']} point(s)."
            )
            return

        self.message = f"{description} Your turn — press R to roll."

    # --------------------------------------------------------
    # TURN MANAGEMENT
    # --------------------------------------------------------

    def after_turn(self):
        self.turns = []
        self.chosen = []
        self.work = None
        self.selected = None

        result = self.result()

        if result is not None:
            name = self.player_name(result["winner"])
            self.message = (
                f"{name} wins {result['type']}, "
                f"{result['points']} point(s)."
            )
            return

        if self.is_ai_turn():
            self._begin_ai_turn()
        else:
            self.message = "Turn finished. Press R to roll."