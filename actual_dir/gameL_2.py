from dataclasses import dataclass, field
from typing import NamedTuple, Optional
import random
import copy


# A move consists of:
# start point, destination point, dice used.
#
# start = None means moving from the bar.
# end = None means bearing off.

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
    def clone(self):
        return copy.deepcopy(self)
    cube_value: int = 1
    cube_owner: Optional[int] = None
    double_pending_by: Optional[int] = None
    winner_override: Optional[int] = None


# --------------------------------------------------
# 1. BOARD INITIALIZATION
# --------------------------------------------------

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
    return GameState(
        board=initialize_board()
    )


# --------------------------------------------------
# 2. DICE
# --------------------------------------------------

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


# --------------------------------------------------
# 3. BASIC BOARD VALIDATION
# --------------------------------------------------

def is_valid_destination(board, destination, player):
    if not 0 <= destination < 24:
        return False

    value = board[destination]

    # Empty point
    if value == 0:
      return True

    # Our own checkers
    if value * player > 0:
      return True

    # One opponent checker can be hit
    if value == -player:
      return True

    # Two or more opponent checkers block the point
    return False


# --------------------------------------------------
# 4. HOME BOARD CHECK
# --------------------------------------------------

def all_checkers_in_home(game, player):
    # Checkers on bar prevent bearing off
    if game.bar[player] > 0:
        return False

    if player == 1:
        # Player 1 home: points 19-24
        for i in range(18):
            if game.board[i] > 0:
                return False
    else:
        # Player 2 home: points 1-6
        for i in range(6, 24):
            if game.board[i] < 0:
                return False

    return True


def has_checker_beyond(game, start, player):
    if player == 1:
        # Player 1 bears off past point 24, so checkers on lower-numbered
        # points are farther from the exit
        for i in range(0, start):
            if game.board[i] > 0:
                return True

    else:
        # Player 2 bears off past point 1, so checkers on higher-numbered
        # points are farther from the exit
        for i in range(start + 1, 24):
            if game.board[i] < 0:
                return True
    return False

# --------------------------------------------------
# 5. BAR ENTRY
# --------------------------------------------------

def get_entry_position(player, die):
    if player == 1:
        return die - 1
    return 24 - die

# --------------------------------------------------
# 6. GENERATE SINGLE LEGAL MOVES  important function!!!

def get_single_moves(game, player):
    board = game.board
    moves = []
    # BAR PRIORITY
    # If we have checkers on the bar,
    # only bar entry moves are permitted.
    if game.bar[player] > 0:
        for die in sorted(set(game.dice)):
            destination = get_entry_position(player, die)
            if is_valid_destination(board, destination, player):
                moves.append(Move(None, destination, die))
        return moves

    # NORMAL MOVEMENT
    for start in range(24):
        # Skip empty points and opponent points
        if board[start] * player <= 0:
            continue

        for die in sorted(set(game.dice)):
            destination = start + (die * player)
            if 0 <= destination < 24:
                if is_valid_destination(board, destination, player):
                    moves.append(Move(start, destination, die))
                continue

            # --------------------------------
            # BEARING OFF
            # --------------------------------
            if not all_checkers_in_home(game, player):
                continue

            #start the bearing off
            if player == 1:
              distance = 24 - start
            else:
              distance = start + 1

            # Exact bear off
            if die == distance:
              moves.append(Move(start, None, die))

            # Oversized die
            elif die > distance:
                # Can only use an oversized die if
                # no checker is farther from the exit.
                if not has_checker_beyond(game, start, player):
                  moves.append(Move(start, None, die))

    return moves

# --------------------------------------------------
# 7. EXECUTE ONE MOVE INTERNALLY

def apply_unchecked(game, move, player):
    board = game.board
    start = move.start
    destination = move.end
    die = move.die

    # Remove checker from its starting position
    if start is None:
        game.bar[player] -= 1
    else:
      board[start] -= player

    # BEARING OFF
    if destination is None:
        game.borne_off[player] += 1
    else:
        # HIT OPPONENT
        if board[destination] == -player:
            board[destination] = 0
            game.bar[-player] += 1

        # Place our checker
        board[destination] += player

    # Consume exactly one occurrence of the die
    game.dice.remove(die)

# --------------------------------------------------
# 8. GENERATE ALL COMPLETE LEGAL TURNS !important 2!

def legal_turns(game, player=None):
    if player is None:
        player = game.current_player

    if player not in (1, -1):
        raise ValueError("Player must be 1 or -1.")

    if player != game.current_player:
        raise ValueError("It is not this player's turn.")

    if get_winner(game) is not None:
        return [] # ended!

    if not game.dice:
      return []

    original_dice = list(game.dice)

    def search(state):
        if not state.dice:
            return [[]]
        possible = get_single_moves(state, player)

        if not possible:
            return [[]]
        results = []

        for move in possible:
            next_state = state.clone()
            apply_unchecked(next_state, move, player)
            remaining_sequences = search(next_state) # recursion?

            for sequence in remaining_sequences:
              results.append([move] + sequence)

        return results

    all_sequences = search(game)

    # --------------------------------
    # MUST USE MAXIMUM NUMBER OF DICE
    max_moves = max(len(sequence) for sequence in all_sequences)

    all_sequences = [
        sequence
        for sequence in all_sequences
        if len(sequence) == max_moves
    ]

    # --------------------------------
    # HIGHER DIE RULE
    # --------------------------------

    if (
        len(original_dice) == 2
        and original_dice[0] != original_dice[1]
        and max_moves == 1
    ):
        higher_die = max(original_dice)
        higher_die_sequences = [
            sequence
            for sequence in all_sequences
            if sequence[0].die == higher_die
        ]

        if higher_die_sequences:
            all_sequences = higher_die_sequences

    # Remove duplicate sequences
    unique = {}

    for sequence in all_sequences:
        key = tuple(sequence)
        unique[key] = sequence

    return list(unique.values())


# --------------------------------------------------
# 9. GET AVAILABLE FIRST MOVES
# --------------------------------------------------

def get_legal_moves(game):
    turns = legal_turns(game)
    moves = set()

    for sequence in turns:
        if sequence:
          moves.add(sequence[0])

    return sorted(
        moves,
        key=lambda move: (
            -1 if move.start is None else move.start,
            -1 if move.end is None else move.end,
            move.die
        )
    )

# --------------------------------------------------
# 10. APPLY A COMPLETE TURN
# --------------------------------------------------

def apply_turn(game, moves):
    if get_winner(game) is not None:
        raise ValueError("Game has already ended.")

    valid_turns = legal_turns(game)

    chosen = tuple(moves)

    if chosen not in [
        tuple(sequence)
        for sequence in valid_turns
    ]:
        raise ValueError("Illegal turn.")

    player = game.current_player

    for move in chosen:
        apply_unchecked(game, move, player)

    # Clear unused dice
    game.dice = []

    # Switch player unless game has ended
    if get_winner(game) is None:
        game.current_player *= -1

    return game

# --------------------------------------------------
# 11. WIN DETECTION
def get_winner(game):
    if game.winner_override is not None:
      return game.winner_override
    for player in (1, -1):
        if game.borne_off[player] == 15:
            return player
    return None

# --------------------------------------------------
# 12. GAME RESULT AND SCORING
# --------------------------------------------------

def get_game_result(game):
    
    winner = get_winner(game)
    if winner is None:
        return None
    loser = -winner

    if game.winner_override is not None:
          return {
              "winner": winner,
              "loser": -winner,
              "type": "Drop",
              "points": game.cube_value
          }

    # Default: single game
    multiplier = 1
    result_type = "Single"

    if game.borne_off[loser] == 0:
        # Check for backgammon
        loser_in_winner_home = False

        if winner == 1:
            loser_in_winner_home = any(
                game.board[i] < 0
                for i in range(18, 24)
            )
        else:
            loser_in_winner_home = any(
                game.board[i] > 0
                for i in range(0, 6)
            )

        if (game.bar[loser] > 0 or loser_in_winner_home):
            multiplier = 3
            result_type = "Backgammon"

        else:
            multiplier = 2
            result_type = "Gammon"

    return {
        "winner": winner,
        "loser": loser,
        "type": result_type,
        "points": multiplier * game.cube_value
    }


# --------------------------------------------------
# 13. STATE VALIDATION
# --------------------------------------------------

def validate_state(game):
    if len(game.board) != 24:
        return False

    if game.current_player not in (1, -1):
        return False

    for player in (1, -1):

        if game.bar[player] < 0:
            return False

        if game.borne_off[player] < 0:
            return False

        if game.borne_off[player] > 15:
            return False

        board_count = sum(
            abs(value)
            for value in game.board
            if value * player > 0
        )

        total = (
            board_count
            + game.bar[player]
            + game.borne_off[player]
        )

        if total != 15:
            return False

    for die in game.dice:

        if not 1 <= die <= 6:
            return False

    return True


# --------------------------------------------------
# 14. DISPLAY BOARD IN TERMINAL
# --------------------------------------------------

def print_board(game):
    print("\n" + "=" * 45)
    for i in range(24):
        value = game.board[i]
        if value > 0:
            owner = "P1"
        elif value < 0:
            owner = "P2"
        else:
            owner = "--"
        print(
            f"Point {i + 1:02}: "
            f"{owner} ({abs(value)})"
        )

    print("\nBar:", game.bar)
    print("Borne off:", game.borne_off)
    print("Current player:", game.current_player)
    print("Remaining dice:", game.dice)

    print("=" * 45)






## new extra doubling the feature 

def offer_double(game, player):
    if get_winner(game) is not None:
        return False

    if player != game.current_player:
        return False

    # Doubling must happen before rolling
    if game.dice:
      return False

    if game.double_pending_by is not None:
        return False

    # Only the cube owner can redouble
    if game.cube_owner not in (None, player):
        return False

    if game.cube_value >= 64:
        return False

    game.double_pending_by = player

    return True


def accept_double(game, player):

    offerer = game.double_pending_by

    if offerer is None:
        return False

    if player != -offerer:
        return False

    game.cube_value *= 2

    # Cube belongs to the player accepting
    game.cube_owner = player

    game.double_pending_by = None

    return True


def reject_double(game, player):

    offerer = game.double_pending_by

    if offerer is None:
        return False

    if player != -offerer:
        return False

    game.winner_override = offerer

    game.double_pending_by = None

    return True