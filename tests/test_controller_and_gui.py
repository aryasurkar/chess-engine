"""Integration tests for GameController and headless Pygame GUI."""

from __future__ import annotations

import os
import time

import chess
import pygame
import pytest

from chess_engine.controller import GameController
from chess_engine.core.rules import GameStatus
from chess_engine.gui import ChessApp, ScreenState
from chess_engine.gui.renderer import ChessRenderer
from config.settings import Difficulty


def _wait_for_ai(controller: GameController, timeout: float = 5.0) -> bool:
    deadline = time.perf_counter() + timeout
    while controller.is_ai_thinking and time.perf_counter() < deadline:
        if controller.poll_ai_result():
            return True
        time.sleep(0.01)
    return controller.poll_ai_result()


class TestGameControllerIntegration:
    def test_selection_legal_and_illegal_moves_and_ai_response(self) -> None:
        ctrl = GameController(human_color=chess.WHITE, difficulty=Difficulty.EASY)

        # Select e2 pawn -> legal destinations {e3, e4}
        assert not ctrl.select_square(chess.E2)
        assert ctrl.selected_square == chess.E2
        assert ctrl.legal_destinations == {chess.E3, chess.E4}

        # Illegal destination e5 clears selection
        assert not ctrl.select_square(chess.E5)
        assert ctrl.selected_square is None
        assert not ctrl.legal_destinations

        # Legal move e2 -> e4 triggers AI thinking
        ctrl.select_square(chess.E2)
        assert ctrl.select_square(chess.E4)
        assert ctrl.is_ai_thinking
        assert len(ctrl.board.move_history) == 1

        # Wait for background AI response
        assert _wait_for_ai(ctrl)
        assert not ctrl.is_ai_thinking
        assert len(ctrl.board.move_history) == 2
        assert ctrl.board.turn == chess.WHITE

        # Undo restores back to initial White turn
        assert ctrl.undo_move()
        assert len(ctrl.board.move_history) == 0
        assert ctrl.board.turn == chess.WHITE

    def test_promotion_and_checkmate_termination(self) -> None:
        ctrl = GameController(human_color=chess.WHITE, difficulty=Difficulty.EASY)
        # White pawn on e7 can promote to e8# (checkmate!)
        ctrl.board.load_fen("7k/4P3/6K1/8/8/8/8/8 w - - 0 1")

        ctrl.select_square(chess.E7)
        assert not ctrl.select_square(chess.E8)
        assert ctrl.pending_promotion == (chess.E7, chess.E8)

        assert ctrl.complete_promotion(chess.QUEEN)
        assert ctrl.is_game_over
        assert ctrl.game_status == GameStatus.CHECKMATE
        assert not ctrl.is_ai_thinking


class TestHeadlessPygameGUI:
    @pytest.fixture
    def headless_app(self, monkeypatch: pytest.MonkeyPatch) -> ChessApp:
        monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
        monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
        app = ChessApp()
        yield app
        pygame.quit()

    def test_menu_board_clicks_undo_restart_and_modals(
        self, headless_app: ChessApp
    ) -> None:
        app = headless_app
        app.menu_difficulty = Difficulty.EASY
        app.render()
        assert app.screen_state == ScreenState.MAIN_MENU
        assert app._hits.menu_start_btn is not None

        # Click Start Game
        app.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"pos": app._hits.menu_start_btn.center, "button": 1},
            )
        )
        assert app.screen_state == ScreenState.GAME
        app.render()

        # Click e2 then e4 on the board
        e2_pos = ChessRenderer.square_to_rect(chess.E2).center
        e4_pos = ChessRenderer.square_to_rect(chess.E4).center
        app.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": e2_pos, "button": 1})
        )
        assert app.controller.selected_square == chess.E2

        app.handle_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": e4_pos, "button": 1})
        )
        assert len(app.controller.board.move_history) == 1

        # Step frames until AI responds
        deadline = time.perf_counter() + 5.0
        while app.controller.is_ai_thinking and time.perf_counter() < deadline:
            app.step()
            time.sleep(0.01)
        assert len(app.controller.board.move_history) == 2

        # Click Undo button
        assert app._hits.undo_btn is not None
        app.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, {"pos": app._hits.undo_btn.center, "button": 1}
            )
        )
        assert len(app.controller.board.move_history) == 0

        # Click Restart -> opens confirmation modal -> Confirm
        assert app._hits.restart_btn is not None
        app.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, {"pos": app._hits.restart_btn.center, "button": 1}
            )
        )
        assert app.show_restart_confirm
        app.render()
        assert app._hits.confirm_restart_btn is not None
        app.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"pos": app._hits.confirm_restart_btn.center, "button": 1},
            )
        )
        assert not app.show_restart_confirm

        # Render promotion & game-over modals cleanly
        app.controller.board.load_fen("7k/4P3/6K1/8/8/8/8/8 w - - 0 1")
        app.controller.pending_promotion = (chess.E7, chess.E8)
        app.render()
        assert chess.QUEEN in app._hits.promo_btns
        app.handle_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"pos": app._hits.promo_btns[chess.QUEEN].center, "button": 1},
            )
        )
        assert app.controller.is_game_over
        app.render()
        assert app._hits.gameover_play_again_btn is not None
