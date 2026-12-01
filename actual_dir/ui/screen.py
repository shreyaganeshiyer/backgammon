# ui/screen.py
import pygame
from scoring import get_game_result
from .board_view import draw_bear_off, draw_board
from .controls import draw_controls, draw_open_list
from .panel_view import draw_button, draw_card, draw_dice, draw_message_box
from .theme import LAYOUT, PALETTE, draw_label


def draw_winner(surface, fonts, game):
    result = get_game_result(game)
    if result is None:
        return
    veil = pygame.Surface((LAYOUT.board_w, LAYOUT.board_h), pygame.SRCALPHA)
    veil.fill((0, 0, 0, 170))
    surface.blit(veil, (LAYOUT.board_x, LAYOUT.board_y))
    cx = LAYOUT.board_x + LAYOUT.board_w // 2
    cy = LAYOUT.board_y + LAYOUT.board_h // 2
    name = "Player 1" if result["winner"] == 1 else "AI"
    draw_label(surface, fonts.title, f"{name} wins!", (cx, cy - 14), PALETTE.gold, center=True)
    detail = f"{result['type']}  -  {result['points']} point(s).  Click New Game to play again, or Esc to quit."
    draw_label(surface, fonts.body, detail, (cx, cy + 20), PALETTE.text, center=True)


def draw_game(surface, fonts, ctrl):
    """Render a GameController. All game logic lives in controller.py."""
    surface.fill(PALETTE.bg)
    board = ctrl.board()
    targets = set()
    if ctrl.selected is not None:
        start = None if ctrl.selected == "bar" else ctrl.selected
        targets = {m.end for m in ctrl.available() if m.start == start}

    moveable = set()  # highlight moveable points for the human
    if ctrl.is_human_turn() and ctrl.winner() is None:
        moveable = {"bar" if m.start is None else m.start for m in ctrl.available()}

    draw_board(surface, fonts, board, ctrl.game.current_player, targets, ctrl.selected, moveable)
    draw_bear_off(surface, fonts, board, targets)
    draw_message_box(surface, fonts, ctrl.message)

    draw_label(surface, fonts.title, "Backgammon", (LAYOUT.panel_x, LAYOUT.board_y))
    for sign, rect in LAYOUT.card_rects.items():
        draw_card(surface, fonts, sign, rect, board, ctrl.game.current_player == sign)

    draw_label(surface, fonts.small, "Dice", (LAYOUT.panel_x, LAYOUT.dice_y), PALETTE.muted)
    draw_dice(surface, fonts, ctrl.game.dice, board.dice)

    draw_button(surface, fonts, LAYOUT.button_rects["roll"], "Roll  (R)", ctrl.can_roll())
    draw_button(surface, fonts, LAYOUT.button_rects["pass"], "Pass  (P)", ctrl.can_pass())
    draw_button(surface, fonts, LAYOUT.button_rects["undo"], "Undo  (U)", ctrl.can_undo())

    draw_controls(surface, fonts, ctrl)  # New Game button + level dropdown box
    draw_label(surface, fonts.small, "Quit  (Esc)", (LAYOUT.panel_x, 690), PALETTE.muted)

    if ctrl.winner() is not None:
        draw_winner(surface, fonts, ctrl.game)

    draw_open_list(surface, fonts, ctrl)  # last, so the open list sits on top
