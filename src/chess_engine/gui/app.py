"""Main Pygame application loop and event handling."""

from __future__ import annotations

from enum import Enum

import chess
import pygame

from chess_engine.controller.game_controller import GameController, GameMode
from chess_engine.gui.renderer import ChessRenderer, HitBoxes
from config.settings import FPS, WINDOW_HEIGHT, WINDOW_WIDTH, Difficulty


class ScreenState(str, Enum):
    """Top-level UI screen states."""

    MAIN_MENU = "main_menu"
    GAME = "game"


class ChessApp:
    """Pygame desktop application for Human vs AI chess."""

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Python Chess Engine")
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        self.clock = pygame.time.Clock()
        self.renderer = ChessRenderer()

        self.screen_state: ScreenState = ScreenState.MAIN_MENU
        self.menu_color: chess.Color = chess.WHITE
        self.menu_difficulty: Difficulty = Difficulty.MEDIUM
        self.menu_mode: GameMode = GameMode.PLAYER_VS_AI
        self.show_restart_confirm: bool = False
        self.running: bool = True

        self.controller = GameController(
            human_color=self.menu_color, difficulty=self.menu_difficulty
        )
        self._hits = HitBoxes()

    def run(self) -> None:
        """Run the main Pygame event loop until quit."""
        while self.running:
            self.step()
            self.clock.tick(FPS)
        pygame.quit()

    def step(self) -> None:
        """Process one frame: events, AI polling, timer update, and rendering."""
        for event in pygame.event.get():
            self.handle_event(event)

        if self.screen_state == ScreenState.GAME:
            self.controller.poll_ai_result()
            self.controller.update_timer()

        self.render()
        pygame.display.flip()

    def render(self) -> None:
        """Render the current screen and update clickable hitboxes."""
        mouse_pos = pygame.mouse.get_pos()
        if self.screen_state == ScreenState.MAIN_MENU:
            self._hits = self.renderer.render_main_menu(
                self.screen,
                self.menu_color,
                self.menu_difficulty,
                mouse_pos,
                selected_mode=self.menu_mode,
            )
        else:
            self._hits = self.renderer.render_game(
                self.screen,
                self.controller,
                mouse_pos,
                show_restart_confirm=self.show_restart_confirm,
            )

    def handle_event(self, event: pygame.event.Event) -> None:
        """Handle a single Pygame event."""
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.controller.pending_promotion is not None:
                    self.controller.cancel_promotion()
                elif self.show_restart_confirm:
                    self.show_restart_confirm = False
            elif (
                self.screen_state == ScreenState.GAME
                and event.key == pygame.K_z
                and (event.mod & pygame.KMOD_CTRL)
            ):
                self.controller.undo_move()
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._handle_click(event.pos)

    def _handle_click(self, pos: tuple[int, int]) -> None:
        if self.screen_state == ScreenState.MAIN_MENU:
            self._handle_menu_click(pos)
            return

        # Modal priorities on Game screen
        if self.controller.pending_promotion is not None:
            for pt, rect in self._hits.promo_btns.items():
                if rect.collidepoint(pos):
                    self.controller.complete_promotion(pt)
                    return
            return

        if self.show_restart_confirm:
            if self._hits.confirm_restart_btn and self._hits.confirm_restart_btn.collidepoint(pos):
                self.show_restart_confirm = False
                self.controller.new_game()
            elif self._hits.cancel_restart_btn and self._hits.cancel_restart_btn.collidepoint(pos):
                self.show_restart_confirm = False
            return

        if self.controller.is_game_over:
            if self._hits.gameover_play_again_btn and self._hits.gameover_play_again_btn.collidepoint(pos):
                self.controller.new_game()
                return
            if self._hits.gameover_menu_btn and self._hits.gameover_menu_btn.collidepoint(pos):
                self.screen_state = ScreenState.MAIN_MENU
                return

        # Sidebar buttons
        if self._hits.undo_btn and self._hits.undo_btn.collidepoint(pos):
            self.controller.undo_move()
            return
        if self._hits.restart_btn and self._hits.restart_btn.collidepoint(pos):
            self.show_restart_confirm = True
            return
        if self._hits.new_game_btn and self._hits.new_game_btn.collidepoint(pos):
            self.screen_state = ScreenState.MAIN_MENU
            return

        for diff, rect in self._hits.sidebar_diff_btns.items():
            if rect.collidepoint(pos):
                self.menu_difficulty = diff
                self.controller.set_difficulty(diff)
                return

        # Board square click
        sq = self.renderer.pos_to_square(pos)
        if sq is not None:
            self.controller.select_square(sq)

    def _handle_menu_click(self, pos: tuple[int, int]) -> None:
        if self._hits.menu_pvai_btn and self._hits.menu_pvai_btn.collidepoint(pos):
            self.menu_mode = GameMode.PLAYER_VS_AI
            return
        if self._hits.menu_pvp_btn and self._hits.menu_pvp_btn.collidepoint(pos):
            self.menu_mode = GameMode.PLAYER_VS_PLAYER
            return
        if self._hits.menu_white_btn and self._hits.menu_white_btn.collidepoint(pos):
            self.menu_color = chess.WHITE
            return
        if self._hits.menu_black_btn and self._hits.menu_black_btn.collidepoint(pos):
            self.menu_color = chess.BLACK
            return

        for diff, rect in self._hits.menu_diff_btns.items():
            if rect.collidepoint(pos):
                self.menu_difficulty = diff
                return

        if self._hits.menu_start_btn and self._hits.menu_start_btn.collidepoint(pos):
            self.controller.new_game(
                human_color=self.menu_color,
                difficulty=self.menu_difficulty,
                mode=self.menu_mode,
            )
            self.show_restart_confirm = False
            self.screen_state = ScreenState.GAME
