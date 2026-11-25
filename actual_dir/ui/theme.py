from types import SimpleNamespace
import pygame

MAX_SHOWN = 5

LAYOUT = SimpleNamespace(
    width=1200,
    height=765,
    margin=28,
    board_top_margin=36,
    frame_pad=20,
    point_w=56,
    point_h=260,
    bar_w=60,
    gap=52,
    checker_r=23,
    tray_w=96,
    tray_gap=12,
    panel_gap=20,
)
LAYOUT.board_x = LAYOUT.margin
LAYOUT.board_y = LAYOUT.board_top_margin
LAYOUT.board_w = 12 * LAYOUT.point_w + LAYOUT.bar_w + 2 * LAYOUT.frame_pad
LAYOUT.board_h = 2 * LAYOUT.point_h + LAYOUT.gap + 2 * LAYOUT.frame_pad
LAYOUT.left = LAYOUT.board_x + LAYOUT.frame_pad
LAYOUT.top = LAYOUT.board_y + LAYOUT.frame_pad
LAYOUT.bottom_top = LAYOUT.top + LAYOUT.point_h + LAYOUT.gap
LAYOUT.bar_x = LAYOUT.left + 6 * LAYOUT.point_w
LAYOUT.bar_rect = pygame.Rect(
    LAYOUT.bar_x, LAYOUT.top, LAYOUT.bar_w, 2 * LAYOUT.point_h + LAYOUT.gap
)

LAYOUT.tray_x = LAYOUT.board_x + LAYOUT.board_w + LAYOUT.tray_gap
LAYOUT.off_rect = pygame.Rect(LAYOUT.tray_x, LAYOUT.board_y, LAYOUT.tray_w, LAYOUT.board_h)

LAYOUT.panel_x = LAYOUT.tray_x + LAYOUT.tray_w + LAYOUT.panel_gap
LAYOUT.panel_w = LAYOUT.width - LAYOUT.panel_x - LAYOUT.margin
LAYOUT.card_rects = {
    1: pygame.Rect(LAYOUT.panel_x, 88, LAYOUT.panel_w, 78),
    -1: pygame.Rect(LAYOUT.panel_x, 178, LAYOUT.panel_w, 78),
}
LAYOUT.dice_y = 304
LAYOUT.button_rects = {
    "roll": pygame.Rect(LAYOUT.panel_x, 394, LAYOUT.panel_w, 42),
    "pass": pygame.Rect(LAYOUT.panel_x, 446, LAYOUT.panel_w, 42),
    "undo": pygame.Rect(LAYOUT.panel_x, 498, LAYOUT.panel_w, 42),
}
LAYOUT.message_rect = pygame.Rect(
    LAYOUT.board_x,
    LAYOUT.board_y + LAYOUT.board_h + 32,
    LAYOUT.board_w,
    56,
)

PALETTE = SimpleNamespace(
    bg=(20, 22, 28),
    frame=(88, 54, 32),
    felt=(30, 88, 60),
    red=(232, 72, 72),
    bar=(22, 62, 42),
    point_a=(150, 74, 46),
    point_b=(214, 182, 130),
    ivory=(246, 240, 226),
    ivory_edge=(176, 164, 142),
    ivory_shine=(255, 255, 255),
    ebony=(42, 40, 46),
    ebony_edge=(12, 12, 14),
    ebony_shine=(100, 98, 108),
    shadow=(12, 14, 12),
    gold=(245, 200, 60),
    ring_target=(56, 224, 255),
    ring_selected=(255, 255, 255),
    text=(236, 236, 240),
    muted=(140, 146, 162),
    card=(34, 37, 46),
    button=(62, 70, 90),
    button_hover=(84, 96, 122),
    button_off=(44, 48, 58),
    die_bg=(250, 248, 242),
    die_dim=(120, 116, 110),
    die_pip=(30, 30, 34),
)

PIPS = {
    1: [(2, 2)],
    2: [(1, 1), (3, 3)],
    3: [(1, 1), (2, 2), (3, 3)],
    4: [(1, 1), (3, 1), (1, 3), (3, 3)],
    5: [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)],
    6: [(1, 1), (3, 1), (1, 2), (3, 2), (1, 3), (3, 3)],
}


def column_of(index):
    if index >= 12:
        return index - 12, True
    return 11 - index, False


def point_rect(index):
    col, top = column_of(index)
    x = LAYOUT.left + col * LAYOUT.point_w + (LAYOUT.bar_w if col >= 6 else 0)
    y = LAYOUT.top if top else LAYOUT.bottom_top
    return pygame.Rect(x, y, LAYOUT.point_w, LAYOUT.point_h)


def slot_center(rect, top, slot):
    offset = LAYOUT.checker_r + 2 * LAYOUT.checker_r * slot
    return (rect.centerx, rect.top + offset) if top else (rect.centerx, rect.bottom - offset)


def target_at(pos):
    if LAYOUT.off_rect.collidepoint(pos):
        return "off"
    if LAYOUT.bar_rect.collidepoint(pos):
        return "bar"
    for index in range(24):
        if point_rect(index).collidepoint(pos):
            return index
    return None


def draw_label(surface, font, text, pos, colour=PALETTE.text, center=False):
    rendered = font.render(text, True, colour)
    rect = rendered.get_rect(center=pos) if center else rendered.get_rect(topleft=pos)
    surface.blit(rendered, rect)


def draw_panel_box(surface, rect, border_colour=None, radius=12):
    pygame.draw.rect(surface, PALETTE.card, rect, border_radius=radius)
    if border_colour:
        pygame.draw.rect(surface, border_colour, rect, 2, border_radius=radius)


def wrap(text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] <= width:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines
