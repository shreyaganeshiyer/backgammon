from state import Move
from scoring import get_winner


def is_valid_destination(board, destination, player):
    if not 0 <= destination < 24:
        return False

    value = board[destination]

    if value == 0:
        return True
    if value * player > 0:
        return True
    if value == -player:
        return True
    return False


def all_checkers_in_home(game, player):
    if game.bar[player] > 0:
        return False

    if player == 1:
        for i in range(18):
            if game.board[i] > 0:
                return False
    else:
        for i in range(6, 24):
            if game.board[i] < 0:
                return False

    return True


def has_checker_beyond(game, start, player):
    if player == 1:
        for i in range(0, start):
            if game.board[i] > 0:
                return True
    else:
        for i in range(start + 1, 24):
            if game.board[i] < 0:
                return True
    return False


def get_entry_position(player, die):
    if player == 1:
        return die - 1
    return 24 - die


def get_single_moves(game, player):
    board = game.board
    moves = []

    if game.bar[player] > 0:
        for die in sorted(set(game.dice)):
            destination = get_entry_position(player, die)
            if is_valid_destination(board, destination, player):
                moves.append(Move(None, destination, die))
        return moves

    for start in range(24):
        if board[start] * player <= 0:
            continue

        for die in sorted(set(game.dice)):
            destination = start + (die * player)
            if 0 <= destination < 24:
                if is_valid_destination(board, destination, player):
                    moves.append(Move(start, destination, die))
                continue

            if not all_checkers_in_home(game, player):
                continue

            distance = (24 - start) if player == 1 else (start + 1)

            if die == distance:
                moves.append(Move(start, None, die))
            elif die > distance and not has_checker_beyond(game, start, player):
                moves.append(Move(start, None, die))

    return moves


def apply_unchecked(game, move, player):
    board = game.board
    start = move.start
    destination = move.end
    die = move.die

    if start is None:
        game.bar[player] -= 1
    else:
        board[start] -= player

    if destination is None:
        game.borne_off[player] += 1
    else:
        if board[destination] == -player:
            board[destination] = 0
            game.bar[-player] += 1
        board[destination] += player

    game.dice.remove(die)


def legal_turns(game, player=None):
    if player is None:
        player = game.current_player

    if player not in (1, -1):
        raise ValueError("Player must be 1 or -1.")

    if player != game.current_player:
        raise ValueError("It is not this player's turn.")

    if get_winner(game) is not None:
        return []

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
            for sequence in search(next_state):
                results.append([move] + sequence)
        return results

    all_sequences = search(game)

    max_moves = max(len(sequence) for sequence in all_sequences)
    all_sequences = [seq for seq in all_sequences if len(seq) == max_moves]

    if (
        len(original_dice) == 2
        and original_dice[0] != original_dice[1]
        and max_moves == 1
    ):
        higher_die = max(original_dice)
        higher_die_sequences = [seq for seq in all_sequences if seq[0].die == higher_die]
        if higher_die_sequences:
            all_sequences = higher_die_sequences

    unique = {tuple(sequence): sequence for sequence in all_sequences}
    return list(unique.values())


def get_legal_moves(game):
    turns = legal_turns(game)
    moves = {seq[0] for seq in turns if seq}
    return sorted(
        moves,
        key=lambda move: (
            -1 if move.start is None else move.start,
            -1 if move.end is None else move.end,
            move.die,
        ),
    )


def apply_turn(game, moves):
    if get_winner(game) is not None:
        raise ValueError("Game has already ended.")

    valid_turns = legal_turns(game)
    chosen = tuple(moves)

    if chosen not in [tuple(seq) for seq in valid_turns]:
        raise ValueError("Illegal turn.")

    player = game.current_player
    for move in chosen:
        apply_unchecked(game, move, player)

    game.dice = []

    if get_winner(game) is None:
        game.current_player *= -1

    return game
