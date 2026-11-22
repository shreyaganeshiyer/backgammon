from types import SimpleNamespace
import pygame
import gameL_2 as bg

# ---------------------------------------------------------------- layout
WIDTH, HEIGHT = 1000, 700
MARGIN = 28
FRAME_PAD = 18
POINT_W, POINT_H = 52, 232
BAR_W = 56
GAP = 44                       # space between the two halves of the board
CHECKER_R = 21
MAX_SHOWN = 5                  # checkers drawn before a count badge replaces them

BOARD_X, BOARD_Y = MARGIN, MARGIN
BOARD_W = 12 * POINT_W + BAR_W + 2 * FRAME_PAD
BOARD_H = 2 * POINT_H + GAP + 2 * FRAME_PAD
LEFT = BOARD_X + FRAME_PAD
TOP = BOARD_Y + FRAME_PAD
BOTTOM_TOP = TOP + POINT_H + GAP
BAR_X = LEFT + 6 * POINT_W
BAR_RECT = pygame.Rect(BAR_X, TOP, BAR_W, 2 * POINT_H + GAP)

PANEL_X = BOARD_X + BOARD_W + 24
PANEL_W = WIDTH - PANEL_X - MARGIN
CARD_RECTS = {
    1: pygame.Rect(PANEL_X, 84, PANEL_W, 70),
    -1: pygame.Rect(PANEL_X, 166, PANEL_W, 70),
}
OFF_RECT = pygame.Rect(PANEL_X, 250, PANEL_W, 64)
DICE_Y = 340
BUTTON_RECTS = {
    "roll": pygame.Rect(PANEL_X, 426, PANEL_W, 40),
    "pass": pygame.Rect(PANEL_X, 474, PANEL_W, 40),
    "undo": pygame.Rect(PANEL_X, 522, PANEL_W, 40),
}
MESSAGE_RECT = pygame.Rect(PANEL_X, 580, PANEL_W, 72)

BG = (20, 22, 28)
FRAME = (88, 54, 32)
FELT = (30, 88, 60)
BAR_COLOUR = (22, 62, 42)
POINT_A = (150, 74, 46)
POINT_B = (214, 182, 130)
IVORY = (246, 240, 226)
IVORY_EDGE = (176, 164, 142)
IVORY_SHINE = (255, 255, 255)
EBONY = (42, 40, 46)
EBONY_EDGE = (12, 12, 14)
EBONY_SHINE = (100, 98, 108)
SHADOW = (12, 14, 12)
GOLD = (245, 200, 60)
TEXT = (236, 236, 240)
MUTED = (140, 146, 162)
CARD = (34, 37, 46)
BUTTON = (62, 70, 90)
BUTTON_HOVER = (84, 96, 122)
BUTTON_OFF = (44, 48, 58)
DIE_BG = (250, 248, 242)
DIE_DIM = (120, 116, 110)
DIE_PIP = (30, 30, 34)

# Pip positions on a 4x4 grid for each die face
PIPS = {
    1: [(2, 2)],
    2: [(1, 1), (3, 3)],
    3: [(1, 1), (2, 2), (3, 3)],
    4: [(1, 1), (3, 1), (1, 3), (3, 3)],
    5: [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)],
    6: [(1, 1), (3, 1), (1, 2), (3, 2), (1, 3), (3, 3)],
}


def column_of(index):
    """Column 0..11 from the left, and whether the point is in the top half."""
    if index >= 12:
        return index - 12, True
    return 11 - index, False


def point_rect(index):
    col, top = column_of(index)
    x = LEFT + col * POINT_W + (BAR_W if col >= 6 else 0)
    y = TOP if top else BOTTOM_TOP
    return pygame.Rect(x, y, POINT_W, POINT_H)


def slot_center(rect, top, slot):
    """Centre of the checker in position ``slot`` counting from the board edge."""
    offset = CHECKER_R + 2 * CHECKER_R * slot
    x = rect.centerx
    return (x, rect.top + offset) if top else (x, rect.bottom - offset)


def target_at(pos):
    """'bar', 'off', a point index, or None for empty space."""
    if OFF_RECT.collidepoint(pos):
        return "off"
    if BAR_RECT.collidepoint(pos):
        return "bar"
    for index in range(24):
        if point_rect(index).collidepoint(pos):
            return index
    return None


# ---------------------------------------------------------------- drawing helpers
def draw_checker(surface, center, sign, radius=CHECKER_R):
    x, y = center
    if sign > 0:
        base, edge, shine = IVORY, IVORY_EDGE, IVORY_SHINE
    else:
        base, edge, shine = EBONY, EBONY_EDGE, EBONY_SHINE
    pygame.draw.circle(surface, SHADOW, (x + 2, y + 3), radius)
    pygame.draw.circle(surface, base, (x, y), radius)
    pygame.draw.circle(surface, edge, (x, y), radius, 2)
    pygame.draw.circle(surface, shine, (x - radius // 3, y - radius // 3), radius // 3)


def draw_badge(surface, fonts, center, count):
    label = fonts.small.render(str(count), True, BG)
    pill = label.get_rect(center=center).inflate(14, 6)
    pygame.draw.rect(surface, GOLD, pill, border_radius=8)
    surface.blit(label, label.get_rect(center=center))


def draw_stack(surface, fonts, rect, top, value):
    count = abs(value)
    if count == 0:
        return
    sign = 1 if value > 0 else -1
    for slot in range(min(count, MAX_SHOWN)):
        draw_checker(surface, slot_center(rect, top, slot), sign)
    if count > MAX_SHOWN:
        draw_badge(surface, fonts, slot_center(rect, top, MAX_SHOWN - 1), count)


def draw_ring(surface, center, colour=GOLD):
    pygame.draw.circle(surface, colour, center, CHECKER_R + 3, 3)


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
    """For each rolled die: True if still available this turn, False if already used."""
    left = list(remaining)
    states = []
    for die in rolled:
        if die in left:
            left.remove(die)
            states.append(True)
        else:
            states.append(False)
    return states


# ---------------------------------------------------------------- board
def draw_board(surface, fonts, board, mover, targets, selected):
    frame = pygame.Rect(BOARD_X, BOARD_Y, BOARD_W, BOARD_H)
    pygame.draw.rect(surface, FRAME, frame, border_radius=16)
    pygame.draw.rect(surface, FELT, frame.inflate(-12, -12), border_radius=10)
    pygame.draw.rect(surface, BAR_COLOUR, BAR_RECT)

    for index in range(24):
        rect = point_rect(index)
        top = column_of(index)[1]
        colour = POINT_A if index % 2 == 0 else POINT_B
        if top:
            points = [(rect.left, rect.top), (rect.right, rect.top), (rect.centerx, rect.bottom)]
        else:
            points = [(rect.left, rect.bottom), (rect.right, rect.bottom), (rect.centerx, rect.top)]
        pygame.draw.polygon(surface, colour, points)

        value = board.board[index]
        draw_stack(surface, fonts, rect, top, value)

        if index in targets:
            # A hit lands on the single enemy checker; otherwise the new checker goes on top
            slot = 0 if value * mover < 0 else min(abs(value), MAX_SHOWN - 1)
            draw_ring(surface, slot_center(rect, top, slot))
        elif selected == index:
            draw_ring(surface, slot_center(rect, top, min(abs(value), MAX_SHOWN) - 1))

        number = fonts.small.render(str(index + 1), True, MUTED)
        number_y = rect.top - 10 if top else rect.bottom + 10
        surface.blit(number, number.get_rect(center=(rect.centerx, number_y)))

    draw_stack(surface, fonts, pygame.Rect(BAR_X, TOP, BAR_W, POINT_H), True, board.bar[1])
    draw_stack(surface, fonts, pygame.Rect(BAR_X, BOTTOM_TOP, BAR_W, POINT_H), False, -board.bar[-1])
    if selected == "bar":
        pygame.draw.rect(surface, GOLD, BAR_RECT, 3, border_radius=8)


# ---------------------------------------------------------------- side panel
def draw_button(surface, fonts, rect, label, enabled):
    hovered = rect.collidepoint(pygame.mouse.get_pos())
    if not enabled:
        colour = BUTTON_OFF
    else:
        colour = BUTTON_HOVER if hovered else BUTTON
    pygame.draw.rect(surface, colour, rect, border_radius=10)
    text = fonts.body.render(label, True, TEXT if enabled else MUTED)
    surface.blit(text, text.get_rect(center=rect.center))


def draw_card(surface, fonts, sign, rect, board, is_turn):
    pygame.draw.rect(surface, CARD, rect, border_radius=12)
    if is_turn:
        pygame.draw.rect(surface, GOLD, rect, 2, border_radius=12)
    draw_checker(surface, (rect.x + 30, rect.centery), sign, radius=13)
    name = "Player 1" if sign == 1 else "Player 2"
    surface.blit(fonts.body_bold.render(name, True, TEXT), (rect.x + 56, rect.y + 14))
    detail = f"Off {board.borne_off[sign]}/15   Pips {pip_count(board, sign)}"
    surface.blit(fonts.small.render(detail, True, MUTED), (rect.x + 56, rect.y + 40))


def draw_dice(surface, fonts, rolled, remaining):
    size, gap = 44, 6
    if not rolled:
        surface.blit(fonts.small.render("Press R to roll", True, MUTED), (PANEL_X, DICE_Y + 26))
        return
    states = dice_active(rolled, remaining)
    for n, (die, active) in enumerate(zip(rolled, states)):
        rect = pygame.Rect(PANEL_X + n * (size + gap), DICE_Y + 22, size, size)
        pygame.draw.rect(surface, DIE_BG if active else DIE_DIM, rect, border_radius=9)
        for gx, gy in PIPS[die]:
            centre = (rect.x + rect.w * gx // 4, rect.y + rect.h * gy // 4)
            pygame.draw.circle(surface, DIE_PIP, centre, 4)


# ---------------------------------------------------------------- game controller
class BackgammonUI:
    def __init__(self):
        self.game = bg.GameState(board=bg.initialize_board())
        self.turns = []        # legal turns for this roll (lists of Move)
        self.chosen = []       # moves picked so far this turn
        self.work = None       # board after the chosen moves (display only)
        self.selected = None   # 'bar' or a point index
        self.message = "Press R or click Roll to start."
        first, dice = bg.opening_roll()
        self.game.current_player = first
        self.game.dice = dice
        self.turns = bg.legal_turns(self.game)
        self.work = self.game.clone()
        p1_die, p2_die = dice
        starter = "Player 1" if first == 1 else "Player 2"
        self.message = (f"Opening roll: Player 1 rolled {p1_die}, Player 2 rolled {p2_die}. "
                        f"{starter} starts and plays both dice.")

    # --- state helpers
    def winner(self):
        return bg.get_winner(self.game)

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

    # --- actions
    def roll(self):
        if not self.can_roll():
            return
        bg.start_turn(self.game)
        self.turns = bg.legal_turns(self.game)
        self.chosen = []
        self.selected = None
        self.work = self.game.clone()
        if self.can_pass():
            self.message = "No legal moves with these dice. Pass to continue."
        else:
            self.message = "Click a checker, then where it goes."

    def pass_turn(self):
        if self.can_pass():
            bg.apply_turn(self.game, [])
            self.after_turn()

    def undo(self):
        if not self.can_undo():
            return
        self.chosen.pop()
        self.work = self.game.clone()
        for move in self.chosen:
            bg.apply_unchecked(self.work, move, self.game.current_player)
        self.selected = None
        self.message = "Move undone."

    def button(self, name):
        if name == "roll":
            self.roll()
        elif name == "pass":
            self.pass_turn()
        elif name == "undo":
            self.undo()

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
        bg.apply_unchecked(self.work, move, self.game.current_player)
        self.chosen.append(move)
        self.selected = None
        if len(self.chosen) == len(self.turns[0]):
            bg.apply_turn(self.game, self.chosen)   # validated against the real game
            self.after_turn()
        else:
            self.message = "Choose the next move."

    def after_turn(self):
          self.turns = []
          self.chosen = []
          self.work = None
          self.selected = None
          result = bg.get_game_result(self.game)
          if result is None:
              self.message = "Turn finished. Press R to roll."
          else:
              name = "Player 1" if result["winner"] == 1 else "Player 2"
              self.message = f"{name} wins {result['type']}, {result['points']} point(s)."

    # --- drawing
    def draw(self, surface, fonts):
        surface.fill(BG)
        board = self.board()
        targets = set()
        if self.selected is not None:
            start = None if self.selected == "bar" else self.selected
            targets = {m.end for m in self.available() if m.start == start}

        draw_board(surface, fonts, board, self.game.current_player, targets, self.selected)
        if None in targets:
            pygame.draw.rect(surface, GOLD, OFF_RECT, 3, border_radius=12)

        surface.blit(fonts.title.render("Backgammon", True, TEXT), (PANEL_X, 28))
        for sign, rect in CARD_RECTS.items():
            draw_card(surface, fonts, sign, rect, board, self.game.current_player == sign)

        pygame.draw.rect(surface, CARD, OFF_RECT, border_radius=12)
        label = "Click to bear off" if None in targets else "Bear off"
        surface.blit(fonts.body.render(label, True, TEXT), (PANEL_X + 14, OFF_RECT.y + 10))
        surface.blit(fonts.small.render(
            f"X {board.borne_off[1]}   O {board.borne_off[-1]}", True, MUTED),
            (PANEL_X + 14, OFF_RECT.y + 36))

        surface.blit(fonts.small.render("Dice", True, MUTED), (PANEL_X, DICE_Y))
        draw_dice(surface, fonts, self.game.dice, board.dice)

        draw_button(surface, fonts, BUTTON_RECTS["roll"], "Roll  (R)", self.can_roll())
        draw_button(surface, fonts, BUTTON_RECTS["pass"], "Pass  (P)", self.can_pass())
        draw_button(surface, fonts, BUTTON_RECTS["undo"], "Undo  (U)", self.can_undo())

        pygame.draw.rect(surface, CARD, MESSAGE_RECT, border_radius=12)
        for n, line in enumerate(wrap(self.message, fonts.small, MESSAGE_RECT.w - 20)[:3]):
            surface.blit(fonts.small.render(line, True, TEXT), (MESSAGE_RECT.x + 10, MESSAGE_RECT.y + 10 + n * 18))

        hint = "Click a checker, then its destination   -   R roll   P pass   U undo   Esc quit"
        surface.blit(fonts.small.render(hint, True, MUTED), (MARGIN, HEIGHT - 26))

        if self.winner() is not None:
            self.draw_winner(surface, fonts)

    def draw_winner(self, surface, fonts):
          result = bg.get_game_result(self.game)
          if result is None:
              return
          veil = pygame.Surface((BOARD_W, BOARD_H), pygame.SRCALPHA)
          veil.fill((0, 0, 0, 170))
          surface.blit(veil, (BOARD_X, BOARD_Y))
          name = "Player 1" if result["winner"] == 1 else "Player 2"
          title = fonts.title.render(f"{name} wins!", True, GOLD)
          surface.blit(title, title.get_rect(center=(BOARD_X + BOARD_W // 2, BOARD_Y + BOARD_H // 2 - 14)))
          detail = fonts.body.render(f"{result['type']}  -  {result['points']} point(s).  Press Esc to quit.", True, TEXT)
          surface.blit(detail, detail.get_rect(center=(BOARD_X + BOARD_W // 2, BOARD_Y + BOARD_H // 2 + 20)))


def load_fonts():
    return SimpleNamespace(
        title=pygame.font.SysFont("helvetica,arial", 26, bold=True),
        body=pygame.font.SysFont("helvetica,arial", 18),
        body_bold=pygame.font.SysFont("helvetica,arial", 18, bold=True),
        small=pygame.font.SysFont("helvetica,arial", 14),
    )


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Backgammon")
    fonts = load_fonts()
    ui = BackgammonUI()
    clock = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    ui.button("roll")
                elif event.key == pygame.K_p:
                    ui.button("pass")
                elif event.key == pygame.K_u:
                    ui.button("undo")
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for name, rect in BUTTON_RECTS.items():
                    if rect.collidepoint(event.pos):
                        ui.button(name)
                        break
                else:
                    target = target_at(event.pos)
                    if target is not None:
                        ui.on_click(target)

        ui.draw(screen, fonts)
        pygame.display.flip()
        clock.tick(30)

    pygame.quit()


if __name__ == "__main__":
    main()