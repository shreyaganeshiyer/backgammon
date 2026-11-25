from types import SimpleNamespace
import pygame
from state import GameState, initialize_board
from dice import opening_roll, start_turn
from rules import apply_turn, apply_unchecked, legal_turns
from scoring import get_game_result, get_winner

MAX_SHOWN = 5

LAYOUT = SimpleNamespace(
    width=1000,
    height=700,
    margin=28,
    frame_pad=18,
    point_w=52,
    point_h=232,
    bar_w=56,
    gap=44,
    checker_r=21,
    dice_y=340,
)
LAYOUT.board_x = LAYOUT.margin
LAYOUT.board_y = LAYOUT.margin
LAYOUT.board_w = 12 * LAYOUT.point_w + LAYOUT.bar_w + 2 * LAYOUT.frame_pad
LAYOUT.board_h = 2 * LAYOUT.point_h + LAYOUT.gap + 2 * LAYOUT.frame_pad
LAYOUT.left = LAYOUT.board_x + LAYOUT.frame_pad
LAYOUT.top = LAYOUT.board_y + LAYOUT.frame_pad
LAYOUT.bottom_top = LAYOUT.top + LAYOUT.point_h + LAYOUT.gap
LAYOUT.bar_x = LAYOUT.left + 6 * LAYOUT.point_w
LAYOUT.bar_rect = pygame.Rect(
    LAYOUT.bar_x, LAYOUT.top, LAYOUT.bar_w, 2 * LAYOUT.point_h + LAYOUT.gap
)
LAYOUT.panel_x = LAYOUT.board_x + LAYOUT.board_w + 24
LAYOUT.panel_w = LAYOUT.width - LAYOUT.panel_x - LAYOUT.margin
LAYOUT.card_rects = {
    1: pygame.Rect(LAYOUT.panel_x, 84, LAYOUT.panel_w, 70),
    -1: pygame.Rect(LAYOUT.panel_x, 166, LAYOUT.panel_w, 70),
}
LAYOUT.off_rect = pygame.Rect(LAYOUT.panel_x, 250, LAYOUT.panel_w, 64)
LAYOUT.button_rects = {
    "roll": pygame.Rect(LAYOUT.panel_x, 426, LAYOUT.panel_w, 40),
    "pass": pygame.Rect(LAYOUT.panel_x, 474, LAYOUT.panel_w, 40),
    "undo": pygame.Rect(LAYOUT.panel_x, 522, LAYOUT.panel_w, 40),
}
LAYOUT.message_rect = pygame.Rect(LAYOUT.panel_x, 580, LAYOUT.panel_w, 72)

PALETTE = SimpleNamespace(
    bg=(20, 22, 28),
    frame=(88, 54, 32),
    felt=(30, 88, 60),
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


# ---------------------------------------------------------------- geometry & helpers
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
        pygame.draw.rect(surface, PALETTE.gold, label.get_rect(center=center).inflate(14, 6), border_radius=8)
        draw_label(surface, fonts.small, str(count), center, PALETTE.bg, center=True)


def draw_ring(surface, center, colour=PALETTE.gold):
    pygame.draw.circle(surface, colour, center, LAYOUT.checker_r + 3, 3)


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


# ---------------------------------------------------------------- board & panel
def draw_board(surface, fonts, board, mover, targets, selected):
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
            draw_ring(surface, slot_center(rect, top, slot))
        elif selected == index:
            draw_ring(surface, slot_center(rect, top, min(abs(value), MAX_SHOWN) - 1))

        number_y = rect.top - 10 if top else rect.bottom + 10
        draw_label(surface, fonts.small, str(index + 1), (rect.centerx, number_y), PALETTE.muted, center=True)

    draw_stack(surface, fonts, pygame.Rect(LAYOUT.bar_x, LAYOUT.top, LAYOUT.bar_w, LAYOUT.point_h), True, board.bar[1])
    draw_stack(surface, fonts, pygame.Rect(LAYOUT.bar_x, LAYOUT.bottom_top, LAYOUT.bar_w, LAYOUT.point_h), False, -board.bar[-1])
    if selected == "bar":
        pygame.draw.rect(surface, PALETTE.gold, LAYOUT.bar_rect, 3, border_radius=8)


def draw_button(surface, fonts, rect, label, enabled):
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    colour = PALETTE.button_off if not enabled else (PALETTE.button_hover if hovered else PALETTE.button)
    pygame.draw.rect(surface, colour, rect, border_radius=10)
    draw_label(surface, fonts.body, label, rect.center, PALETTE.text if enabled else PALETTE.muted, center=True)


def draw_card(surface, fonts, sign, rect, board, is_turn):
    draw_panel_box(surface, rect, PALETTE.gold if is_turn else None)
    draw_checker(surface, (rect.x + 30, rect.centery), sign, radius=13)
    name = "Player 1" if sign == 1 else "Player 2"
    detail = f"Off {board.borne_off[sign]}/15   Pips {pip_count(board, sign)}"
    draw_label(surface, fonts.body_bold, name, (rect.x + 56, rect.y + 14))
    draw_label(surface, fonts.small, detail, (rect.x + 56, rect.y + 40), PALETTE.muted)


def draw_dice(surface, fonts, rolled, remaining):
    size, gap = 44, 6
    if not rolled:
        draw_label(surface, fonts.small, "Press R to roll", (LAYOUT.panel_x, LAYOUT.dice_y + 26), PALETTE.muted)
        return
    for n, (die, active) in enumerate(zip(rolled, dice_active(rolled, remaining))):
        rect = pygame.Rect(LAYOUT.panel_x + n * (size + gap), LAYOUT.dice_y + 22, size, size)
        pygame.draw.rect(surface, PALETTE.die_bg if active else PALETTE.die_dim, rect, border_radius=9)
        for gx, gy in PIPS[die]:
            centre = (rect.x + rect.w * gx // 4, rect.y + rect.h * gy // 4)
            pygame.draw.circle(surface, PALETTE.die_pip, centre, 4)


# ---------------------------------------------------------------- game controller
class BackgammonUI:
    def __init__(self):
        self.game = GameState(board=initialize_board())
        self.turns = []
        self.chosen = []
        self.work = None
        self.selected = None
        first, dice = opening_roll()
        self.game.current_player = first
        self.game.dice = dice
        self.turns = legal_turns(self.game)
        self.work = self.game.clone()
        p1_die, p2_die = dice
        starter = "Player 1" if first == 1 else "Player 2"
        self.message = (
            f"Opening roll: Player 1 rolled {p1_die}, Player 2 rolled {p2_die}. "
            f"{starter} starts and plays both dice."
        )

    def winner(self):
        return get_winner(self.game)

    def board(self):
        return self.work if self.work is not None else self.game

    def available(self):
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

    def roll(self):
        if not self.can_roll():
            return
        start_turn(self.game)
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
        result = get_game_result(self.game)
        if result is None:
            self.message = "Turn finished. Press R to roll."
        else:
            name = "Player 1" if result["winner"] == 1 else "Player 2"
            self.message = f"{name} wins {result['type']}, {result['points']} point(s)."

    def draw(self, surface, fonts):
        surface.fill(PALETTE.bg)
        board = self.board()
        targets = set()
        if self.selected is not None:
            start = None if self.selected == "bar" else self.selected
            targets = {m.end for m in self.available() if m.start == start}

        draw_board(surface, fonts, board, self.game.current_player, targets, self.selected)
        if None in targets:
            pygame.draw.rect(surface, PALETTE.gold, LAYOUT.off_rect, 3, border_radius=12)

        draw_label(surface, fonts.title, "Backgammon", (LAYOUT.panel_x, 28))
        for sign, rect in LAYOUT.card_rects.items():
            draw_card(surface, fonts, sign, rect, board, self.game.current_player == sign)

        draw_panel_box(surface, LAYOUT.off_rect, PALETTE.gold if None in targets else None)
        label = "Click to bear off" if None in targets else "Bear off"
        draw_label(surface, fonts.body, label, (LAYOUT.panel_x + 14, LAYOUT.off_rect.y + 10))
        draw_label(
            surface,
            fonts.small,
            f"X {board.borne_off[1]}   O {board.borne_off[-1]}",
            (LAYOUT.panel_x + 14, LAYOUT.off_rect.y + 36),
            PALETTE.muted,
        )

        draw_label(surface, fonts.small, "Dice", (LAYOUT.panel_x, LAYOUT.dice_y), PALETTE.muted)
        draw_dice(surface, fonts, self.game.dice, board.dice)

        draw_button(surface, fonts, LAYOUT.button_rects["roll"], "Roll  (R)", self.can_roll())
        draw_button(surface, fonts, LAYOUT.button_rects["pass"], "Pass  (P)", self.can_pass())
        draw_button(surface, fonts, LAYOUT.button_rects["undo"], "Undo  (U)", self.can_undo())

        draw_panel_box(surface, LAYOUT.message_rect)
        for n, line in enumerate(wrap(self.message, fonts.small, LAYOUT.message_rect.w - 20)[:3]):
            draw_label(surface, fonts.small, line, (LAYOUT.message_rect.x + 10, LAYOUT.message_rect.y + 10 + n * 18))

        hint = "Click a checker, then its destination   -   R roll   P pass   U undo   Esc quit"
        draw_label(surface, fonts.small, hint, (LAYOUT.margin, LAYOUT.height - 26), PALETTE.muted)

        if self.winner() is not None:
            self.draw_winner(surface, fonts)

    def draw_winner(self, surface, fonts):
        result = get_game_result(self.game)
        if result is None:
            return
        veil = pygame.Surface((LAYOUT.board_w, LAYOUT.board_h), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 170))
        surface.blit(veil, (LAYOUT.board_x, LAYOUT.board_y))
        cx = LAYOUT.board_x + LAYOUT.board_w // 2
        cy = LAYOUT.board_y + LAYOUT.board_h // 2
        name = "Player 1" if result["winner"] == 1 else "Player 2"
        draw_label(surface, fonts.title, f"{name} wins!", (cx, cy - 14), PALETTE.gold, center=True)
        detail = f"{result['type']}  -  {result['points']} point(s).  Press Esc to quit."
        draw_label(surface, fonts.body, detail, (cx, cy + 20), PALETTE.text, center=True)
