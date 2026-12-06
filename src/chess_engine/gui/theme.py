"""Color palette and typography helpers for the Pygame chess GUI."""

from __future__ import annotations

from dataclasses import dataclass

import pygame


@dataclass(frozen=True)
class Theme:
    """Modern dark-slate desktop chess color palette."""

    bg: tuple[int, int, int] = (30, 33, 38)
    panel_bg: tuple[int, int, int] = (39, 43, 50)
    panel_border: tuple[int, int, int] = (58, 64, 74)
    light_square: tuple[int, int, int] = (238, 238, 210)
    dark_square: tuple[int, int, int] = (118, 150, 86)
    selected_square: tuple[int, int, int] = (186, 202, 68)
    last_move_light: tuple[int, int, int] = (246, 246, 105)
    last_move_dark: tuple[int, int, int] = (186, 202, 43)
    check_highlight: tuple[int, int, int] = (224, 79, 95)
    legal_dot: tuple[int, int, int, int] = (30, 33, 38, 85)
    text_primary: tuple[int, int, int] = (240, 242, 245)
    text_muted: tuple[int, int, int] = (154, 163, 178)
    accent: tuple[int, int, int] = (78, 154, 241)
    accent_hover: tuple[int, int, int] = (102, 172, 250)
    button_bg: tuple[int, int, int] = (54, 60, 70)
    button_hover: tuple[int, int, int] = (70, 78, 90)
    danger: tuple[int, int, int] = (205, 72, 82)
    warning: tuple[int, int, int] = (235, 178, 72)
    overlay: tuple[int, int, int, int] = (18, 20, 24, 185)


THEME = Theme()


class Fonts:
    """Lazy-initialized font cache for Pygame rendering."""

    def __init__(self) -> None:
        self.title = pygame.font.SysFont("segoeui,arial", 34, bold=True)
        self.heading = pygame.font.SysFont("segoeui,arial", 20, bold=True)
        self.body = pygame.font.SysFont("segoeui,arial", 16)
        self.small = pygame.font.SysFont("segoeui,arial", 13)
        self.mono = pygame.font.SysFont("consolas,couriernew", 15)
        self.coord = pygame.font.SysFont("segoeui,arial", 12, bold=True)
