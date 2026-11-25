from types import SimpleNamespace
import pygame
from UI import BackgammonUI, LAYOUT, target_at

KEY_ACTIONS = {
    pygame.K_r: "roll",
    pygame.K_p: "pass",
    pygame.K_u: "undo",
}


def load_fonts():
    return SimpleNamespace(
        title=pygame.font.SysFont("helvetica,arial", 26, bold=True),
        body=pygame.font.SysFont("helvetica,arial", 18),
        body_bold=pygame.font.SysFont("helvetica,arial", 18, bold=True),
        small=pygame.font.SysFont("helvetica,arial", 14),
    )


def run_game():
    pygame.init()
    screen = pygame.display.set_mode((LAYOUT.width, LAYOUT.height))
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
                elif event.key in KEY_ACTIONS:
                    ui.button(KEY_ACTIONS[event.key])
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for name, rect in LAYOUT.button_rects.items():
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
    run_game()
