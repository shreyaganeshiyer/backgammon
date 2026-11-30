import pygame
from .theme import (
    LAYOUT,
    MAX_SHOWN,
    PALETTE,
    column_of,
    draw_label,
    point_rect,
    slot_center,
)


def draw_checker(surface, center, sign, radius=LAYOUT.checker_r):
    x, y = center
    base, edge, shine = (
        (PALETTE.ivory, PALETTE.ivory_edge, PALETTE.ivory_shine)
        if sign > 0
        else (PALETTE.ebony, PALETTE.ebony_edge, PALETTE.ebony_shine)
    )
    pygame.draw.circle(surface, PALETTE.shadow, (x + 2, y + 3), radius)
    pygame.draw.circle(surface, base, (x, y), radius)
    pygame.draw.circle(surface, edge, (x, y), radius, 2)
    pygame.draw.circle(surface, shine, (x - radius // 3, y - radius // 3), radius // 3)


def draw_stack(surface, fonts, rect, top, value):
    count = abs(value)
    if count == 0:
        return
    sign = 1 if value > 0 else -1
    for slot in range(min(count, MAX_SHOWN)):
        draw_checker(surface, slot_center(rect, top, slot), sign)
    if count > MAX_SHOWN:
        center = slot_center(rect, top, MAX_SHOWN - 1)
        label = fonts.small.render(str(count), True, PALETTE.bg)
        pygame.draw.rect(
            surface,
            PALETTE.gold,
            label.get_rect(center=center).inflate(14, 6),
            border_radius=8,
        )
        draw_label(surface, fonts.small, str(count), center, PALETTE.bg, center=True)


def draw_ring(surface, center, colour=PALETTE.ring_target):
    pygame.draw.circle(surface, colour, center, LAYOUT.checker_r + 3, 3)

#added highlighting of moveable points for AI
def draw_board(surface, fonts, board, mover, targets, selected,moveable=()):
    frame = pygame.Rect(LAYOUT.board_x, LAYOUT.board_y, LAYOUT.board_w, LAYOUT.board_h)
    pygame.draw.rect(surface, PALETTE.frame, frame, border_radius=16)
    pygame.draw.rect(surface, PALETTE.felt, frame.inflate(-12, -12), border_radius=10)
    pygame.draw.rect(surface, PALETTE.bar, LAYOUT.bar_rect)

    for index in range(24):
        rect = point_rect(index)
        top = column_of(index)[1]
        colour = PALETTE.point_a if index % 2 == 0 else PALETTE.point_b
        points = (
            [(rect.left, rect.top), (rect.right, rect.top), (rect.centerx, rect.bottom)]
            if top
            else [(rect.left, rect.bottom), (rect.right, rect.bottom), (rect.centerx, rect.top)]
        )
        pygame.draw.polygon(surface, colour, points)

        value = board.board[index]
        draw_stack(surface, fonts, rect, top, value)

        if index in targets:
            slot = 0 if value * mover < 0 else min(abs(value), MAX_SHOWN - 1)
            draw_ring(surface, slot_center(rect, top, slot), PALETTE.ring_target)
        elif selected == index and value != 0:
            slot = min(abs(value), MAX_SHOWN) - 1
            draw_ring(surface, slot_center(rect, top, slot), PALETTE.ring_selected)
        elif index in moveable: #added this for highlight
            slot=min(abs(value), MAX_SHOWN) - 1
            draw_ring(surface, slot_center(rect, top, slot), PALETTE.gold)    

        number_y = rect.top - 10 if top else rect.bottom + 10
        draw_label(
            surface, fonts.small, str(index + 1), (rect.centerx, number_y), PALETTE.muted, center=True
        )

    top_bar = pygame.Rect(LAYOUT.bar_x, LAYOUT.top, LAYOUT.bar_w, LAYOUT.point_h)
    bottom_bar = pygame.Rect(LAYOUT.bar_x, LAYOUT.bottom_top, LAYOUT.bar_w, LAYOUT.point_h)
    draw_stack(surface, fonts, top_bar, True, board.bar[1])
    draw_stack(surface, fonts, bottom_bar, False, -board.bar[-1])

    if selected == "bar":
        pygame.draw.rect(surface, PALETTE.ring_selected, LAYOUT.bar_rect, 3, border_radius=8)
    elif "bar" in moveable:  #highlight bar if moveable
        pygame.draw.rect(surface, PALETTE.gold, LAYOUT.bar_rect, 3, border_radius=8)   

    top_y = LAYOUT.board_y - 16
    bottom_y = LAYOUT.board_y + LAYOUT.board_h + 15
    outer_x = LAYOUT.left + 3 * LAYOUT.point_w
    home_x = LAYOUT.bar_x + LAYOUT.bar_w + 3 * LAYOUT.point_w

    draw_label(surface, fonts.body_bold, "White's outer board", (outer_x, top_y), PALETTE.muted, center=True)
    draw_label(surface, fonts.body_bold, "White's home board", (home_x, top_y), PALETTE.muted, center=True)
    draw_label(surface, fonts.body_bold, "Black's outer board", (outer_x, bottom_y), PALETTE.muted, center=True)
    draw_label(surface, fonts.body_bold, "Black's home board", (home_x, bottom_y), PALETTE.muted, center=True)


def draw_bear_off(surface, fonts, board, targets):
    rect = LAYOUT.off_rect
    clickable = None in targets
    pygame.draw.rect(surface, PALETTE.frame, rect, border_radius=12)
    if clickable:
        pygame.draw.rect(surface, PALETTE.ring_target, rect, 3, border_radius=12)

    piece_w, piece_h, step = rect.w - 24, 8, 10
    x = rect.x + 12

    x_count = board.borne_off[1]
    o_count = board.borne_off[-1]

    for n in range(min(x_count, 15)):
        y = rect.y + 56 + n * step
        pygame.draw.rect(surface, PALETTE.ivory, (x, y, piece_w, piece_h), border_radius=3)
        pygame.draw.rect(surface, PALETTE.ivory_edge, (x, y, piece_w, piece_h), 1, border_radius=3)

    for n in range(min(o_count, 15)):
        y = rect.bottom - 56 - piece_h - n * step
        pygame.draw.rect(surface, PALETTE.ebony, (x, y, piece_w, piece_h), border_radius=3)
        pygame.draw.rect(surface, PALETTE.ebony_edge, (x, y, piece_w, piece_h), 1, border_radius=3)

    draw_label(surface, fonts.body_bold, f"{x_count}/15", (rect.centerx, rect.y + 24), PALETTE.text, center=True)
    draw_label(surface, fonts.body_bold, f"{o_count}/15", (rect.centerx, rect.bottom - 24), PALETTE.text, center=True)
    draw_label(
        surface,
        fonts.small,
        "Bear off" if not clickable else "Click",
        (rect.centerx, rect.centery),
        PALETTE.muted,
        center=True,
    )
