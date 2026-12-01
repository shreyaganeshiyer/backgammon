# ui/controls.py
# Clickable controls: the AI level dropdown and the New Game button.
# main.py calls handle_click() on every left mouse click.
import pygame
from .panel_view import draw_button
from .theme import LAYOUT, PALETTE, draw_label

LEVEL_OPTIONS = [(1, "Standard"), (2, "Lookahead")]

NEW_RECT = pygame.Rect(LAYOUT.panel_x, 550, LAYOUT.panel_w, 42)
DROPDOWN_LABEL_Y = 606
DROPDOWN_RECT = pygame.Rect(LAYOUT.panel_x, 628, LAYOUT.panel_w, 36)
ROW_H = 36


def _option_rect(n):
    return pygame.Rect(DROPDOWN_RECT.x, DROPDOWN_RECT.bottom + n * ROW_H, DROPDOWN_RECT.w, ROW_H)


class LevelDropdown:
    def __init__(self):
        self.open = False

    def draw_box(self, surface, fonts, ctrl):
        draw_label(surface, fonts.small, "AI level", (LAYOUT.panel_x, DROPDOWN_LABEL_Y), PALETTE.muted)
        hint = "D to change"
        hint_x = LAYOUT.panel_x + LAYOUT.panel_w - fonts.small.size(hint)[0]
        draw_label(surface, fonts.small, hint, (hint_x, DROPDOWN_LABEL_Y), PALETTE.muted)

        hovered = DROPDOWN_RECT.collidepoint(pygame.mouse.get_pos())
        fill = PALETTE.button_hover if hovered else PALETTE.button
        border = PALETTE.gold if self.open else PALETTE.button
        pygame.draw.rect(surface, fill, DROPDOWN_RECT, border_radius=8)
        pygame.draw.rect(surface, border, DROPDOWN_RECT, 2, border_radius=8)

        text_y = DROPDOWN_RECT.centery - fonts.body.get_height() // 2
        draw_label(surface, fonts.body, ctrl.level_name(), (DROPDOWN_RECT.x + 14, text_y), PALETTE.text)

        cx, cy = DROPDOWN_RECT.right - 18, DROPDOWN_RECT.centery
        if self.open:
            points = [(cx - 6, cy + 3), (cx + 6, cy + 3), (cx, cy - 4)]
        else:
            points = [(cx - 6, cy - 3), (cx + 6, cy - 3), (cx, cy + 4)]
        pygame.draw.polygon(surface, PALETTE.text, points)

    def draw_list(self, surface, fonts, ctrl):
        if not self.open:
            return
        for n, (level, name) in enumerate(LEVEL_OPTIONS):
            rect = _option_rect(n)
            hovered = rect.collidepoint(pygame.mouse.get_pos())
            pygame.draw.rect(surface, PALETTE.button_hover if hovered else PALETTE.card, rect, border_radius=6)
            if ctrl.ai_level == level:
                pygame.draw.rect(surface, PALETTE.gold, rect, 2, border_radius=6)
            text_y = rect.centery - fonts.body.get_height() // 2
            draw_label(surface, fonts.body, name, (rect.x + 14, text_y), PALETTE.text)


DROPDOWN = LevelDropdown()


def draw_controls(surface, fonts, ctrl):
    """Draws the New Game button and the closed dropdown box."""
    draw_button(surface, fonts, NEW_RECT, "New Game  (N)", True)
    DROPDOWN.draw_box(surface, fonts, ctrl)


def draw_open_list(surface, fonts, ctrl):
    """Draws the open dropdown list. Call this last so it sits on top."""
    DROPDOWN.draw_list(surface, fonts, ctrl)


def handle_click(pos, ctrl):
    """
    Handles clicks on the New Game button and the level dropdown.
    Returns True if the click was used here, so the board should ignore it.
    """
    if DROPDOWN.open:
        for n, (level, _name) in enumerate(LEVEL_OPTIONS):
            if _option_rect(n).collidepoint(pos):
                ctrl.ai_level = level
                DROPDOWN.open = False
                return True
        # Clicked anywhere else: just close the list.
        DROPDOWN.open = False
        return True

    if DROPDOWN_RECT.collidepoint(pos):
        DROPDOWN.open = True
        return True

    if NEW_RECT.collidepoint(pos):
        ctrl.new_game()
        return True

    return False
