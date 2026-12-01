import os
from types import SimpleNamespace

import pygame

from controller import GameController
from ui import LAYOUT, draw_game, handle_click, target_at


try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


KEY_ACTIONS = {
    pygame.K_r: "roll",
    pygame.K_p: "pass",
    pygame.K_u: "undo",
    pygame.K_n: "new",
    pygame.K_d: "level",
}


def load_fonts():
    return SimpleNamespace(
        title=pygame.font.SysFont("helvetica,arial", 26, bold=True),
        body=pygame.font.SysFont("helvetica,arial", 18),
        body_bold=pygame.font.SysFont("helvetica,arial", 18, bold=True),
        small=pygame.font.SysFont("helvetica,arial", 14),
    )


def handle_event(event, ctrl):

    if event.type == pygame.QUIT:
        return False

    if event.type == pygame.KEYDOWN:

        if event.key == pygame.K_ESCAPE:
            return False

        if event.key in KEY_ACTIONS:
            ctrl.button(KEY_ACTIONS[event.key])

    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:

        # Dropdown and New Game button get the click first.
        if handle_click(event.pos, ctrl):
            return True

        for name, rect in LAYOUT.button_rects.items():
            if rect.collidepoint(event.pos):
                ctrl.button(name)
                return True

        target = target_at(event.pos)

        if target is not None:
            ctrl.on_click(target)

    return True


def run_game():

    width = int(os.getenv("WINDOW_WIDTH", LAYOUT.width))
    height = int(os.getenv("WINDOW_HEIGHT", LAYOUT.height))
    fps = int(os.getenv("FPS", 30))

    pygame.init()

    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("Backgammon")

    fonts = load_fonts()
    ctrl = GameController()

    clock = pygame.time.Clock()

    running = True

    while running:

        # 1. Handle keyboard and mouse events.
        for event in pygame.event.get():

            running = handle_event(event, ctrl)

            if not running:
                break

        # 2. Advance AI animation without freezing the window.
        ctrl.update(pygame.time.get_ticks())

        # 3. Draw the current board.
        draw_game(screen, fonts, ctrl)

        pygame.display.flip()

        # 4. Maintain the frame rate.
        clock.tick(fps)

    pygame.quit()


if __name__ == "__main__":
    run_game()