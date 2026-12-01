# ui/__init__.py
from .screen import draw_game
from .theme import LAYOUT, PALETTE, target_at
from .controls import handle_click

__all__ = ["LAYOUT", "PALETTE", "draw_game", "target_at", "handle_click"]
