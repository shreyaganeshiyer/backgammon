import pygame
from .board_view import draw_checker
from .theme import LAYOUT, PALETTE, PIPS, draw_label, draw_panel_box, wrap


def pip_count(board, sign):
    total = board.bar[sign] * 25
    for index, value in enumerate(board.board):
        if value * sign > 0:
            distance = 24 - index if sign == 1 else index + 1
            total += value * sign * distance
    return total


def dice_active(rolled, remaining):
    left = list(remaining)
    states = []
    for die in rolled:
        if die in left:
            left.remove(die)
            states.append(True)
        else:
            states.append(False)
    return states


def draw_button(surface, fonts, rect, label, enabled):
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    colour = PALETTE.button_off if not enabled else (PALETTE.button_hover if hovered else PALETTE.button)
    pygame.draw.rect(surface, colour, rect, border_radius=10)
    draw_label(surface, fonts.body, label, rect.center, PALETTE.text if enabled else PALETTE.muted, center=True)


def draw_card(surface, fonts, sign, rect, board, is_turn):
    draw_panel_box(surface, rect, PALETTE.gold if is_turn else None)
    draw_checker(surface, (rect.x + 36, rect.centery), sign, radius=15)
    name = "Player 1" if sign == 1 else "Player 2"
    detail = f"Off {board.borne_off[sign]}/15   Pips {pip_count(board, sign)}"
    draw_label(surface, fonts.body_bold, name, (rect.x + 68, rect.y + 16))
    draw_label(surface, fonts.small, detail, (rect.x + 68, rect.y + 46), PALETTE.muted)


def draw_dice(surface, fonts, rolled, remaining):
    size, gap = 48, 8
    if not rolled:
        draw_label(surface, fonts.small, "Press R to roll", (LAYOUT.panel_x, LAYOUT.dice_y + 30), PALETTE.muted)
        return
    for n, (die, active) in enumerate(zip(rolled, dice_active(rolled, remaining))):
        rect = pygame.Rect(LAYOUT.panel_x + n * (size + gap), LAYOUT.dice_y + 26, size, size)
        pygame.draw.rect(surface, PALETTE.die_bg if active else PALETTE.die_dim, rect, border_radius=9)
        for gx, gy in PIPS[die]:
            centre = (rect.x + rect.w * gx // 4, rect.y + rect.h * gy // 4)
            pygame.draw.circle(surface, PALETTE.die_pip, centre, 5)


def draw_message_box(surface, fonts, message):
    rect = LAYOUT.message_rect
    is_no_move = "no legal" in message.lower()
    border = PALETTE.red if is_no_move else PALETTE.button_hover
    colour = PALETTE.red if is_no_move else PALETTE.text
    font = fonts.body_bold if is_no_move else fonts.body

    draw_panel_box(surface, rect, border_colour=border, radius=10)
    lines = wrap(message, font, rect.w - 28)[:2]
    line_h = font.get_linesize()
    start_y = rect.centery - (len(lines) * line_h) // 2
    for n, line in enumerate(lines):
        draw_label(surface, font, line, (rect.centerx, start_y + n * line_h + line_h // 2), colour, center=True)
