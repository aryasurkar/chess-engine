"""Pygame rendering for Main Menu, Chessboard, Sidebar, and Modals."""

from __future__ import annotations

from dataclasses import dataclass, field

import chess
import pygame

from chess_engine.controller.game_controller import GameController, GameMode
from chess_engine.core.rules import ChessRules, GameStatus
from chess_engine.gui.pieces import PieceRenderer
from chess_engine.gui.theme import THEME, Fonts
from config.settings import (
    BOARD_OFFSET_X,
    BOARD_OFFSET_Y,
    BOARD_SIZE,
    DIFFICULTY_PRESETS,
    SIDEBAR_WIDTH,
    SIDEBAR_X,
    SQUARE_SIZE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    Difficulty,
)


@dataclass
class HitBoxes:
    """Clickable UI regions returned by the renderer each frame."""

    menu_white_btn: pygame.Rect | None = None
    menu_black_btn: pygame.Rect | None = None
    menu_pvai_btn: pygame.Rect | None = None
    menu_pvp_btn: pygame.Rect | None = None
    menu_start_btn: pygame.Rect | None = None
    menu_diff_btns: dict[Difficulty, pygame.Rect] = field(default_factory=dict)

    new_game_btn: pygame.Rect | None = None
    undo_btn: pygame.Rect | None = None
    restart_btn: pygame.Rect | None = None
    sidebar_diff_btns: dict[Difficulty, pygame.Rect] = field(default_factory=dict)

    promo_btns: dict[chess.PieceType, pygame.Rect] = field(default_factory=dict)
    confirm_restart_btn: pygame.Rect | None = None
    cancel_restart_btn: pygame.Rect | None = None
    gameover_play_again_btn: pygame.Rect | None = None
    gameover_menu_btn: pygame.Rect | None = None


class ChessRenderer:
    """Renders all visual screens and overlays for the chess application."""

    def __init__(self) -> None:
        self.fonts = Fonts()
        self.pieces = PieceRenderer(SQUARE_SIZE)
        self.promo_pieces = PieceRenderer(72)

    def render_main_menu(
        self,
        screen: pygame.Surface,
        selected_color: chess.Color,
        selected_difficulty: Difficulty,
        mouse_pos: tuple[int, int],
        selected_mode: GameMode = GameMode.PLAYER_VS_AI,
    ) -> HitBoxes:
        """Draw the main menu screen and return clickable hitboxes."""
        screen.fill(THEME.bg)
        hits = HitBoxes()

        card = pygame.Rect((WINDOW_WIDTH - 520) // 2, 60, 520, 600)
        pygame.draw.rect(screen, THEME.panel_bg, card, border_radius=12)
        pygame.draw.rect(screen, THEME.panel_border, card, width=2, border_radius=12)

        title = self.fonts.title.render("Python Chess Engine", True, THEME.text_primary)
        screen.blit(title, title.get_rect(centerx=card.centerx, top=card.top + 26))

        subtitle = self.fonts.body.render(
            "Custom Alpha-Beta AI & Positional Evaluation", True, THEME.text_muted
        )
        screen.blit(subtitle, subtitle.get_rect(centerx=card.centerx, top=card.top + 70))

        # Game Mode selection
        mode_label = self.fonts.heading.render("Game Mode", True, THEME.text_primary)
        screen.blit(mode_label, (card.left + 40, card.top + 112))

        pvai_rect = pygame.Rect(card.left + 40, card.top + 144, 210, 42)
        pvp_rect = pygame.Rect(card.right - 250, card.top + 144, 210, 42)
        self._draw_button(
            screen, pvai_rect, "Player vs AI", mouse_pos, active=(selected_mode == GameMode.PLAYER_VS_AI)
        )
        self._draw_button(
            screen, pvp_rect, "Player vs Player", mouse_pos, active=(selected_mode == GameMode.PLAYER_VS_PLAYER)
        )
        hits.menu_pvai_btn = pvai_rect
        hits.menu_pvp_btn = pvp_rect

        # Side selection
        side_label = self.fonts.heading.render("Play As", True, THEME.text_primary)
        screen.blit(side_label, (card.left + 40, card.top + 202))

        white_rect = pygame.Rect(card.left + 40, card.top + 234, 210, 42)
        black_rect = pygame.Rect(card.right - 250, card.top + 234, 210, 42)
        self._draw_button(
            screen, white_rect, "White", mouse_pos, active=(selected_color == chess.WHITE)
        )
        self._draw_button(
            screen, black_rect, "Black", mouse_pos, active=(selected_color == chess.BLACK)
        )
        hits.menu_white_btn = white_rect
        hits.menu_black_btn = black_rect

        # Difficulty selection (5 presets)
        diff_label = self.fonts.heading.render("AI Difficulty", True, THEME.text_primary)
        screen.blit(diff_label, (card.left + 40, card.top + 292))

        for idx, diff in enumerate(Difficulty):
            col = idx % 2
            row = idx // 2
            w_btn = 440 if idx == 4 else 210
            btn = pygame.Rect(
                card.left + 40 + (0 if idx == 4 else col * 230),
                card.top + 324 + row * 52,
                w_btn,
                42,
            )
            self._draw_button(
                screen,
                btn,
                DIFFICULTY_PRESETS[diff].label,
                mouse_pos,
                active=(selected_difficulty == diff),
            )
            hits.menu_diff_btns[diff] = btn

        # Start button
        start_rect = pygame.Rect(card.left + 40, card.bottom - 76, 440, 50)
        self._draw_button(
            screen, start_rect, "Start Game", mouse_pos, primary=True
        )
        hits.menu_start_btn = start_rect

        return hits

    def render_game(
        self,
        screen: pygame.Surface,
        controller: GameController,
        mouse_pos: tuple[int, int],
        show_restart_confirm: bool = False,
    ) -> HitBoxes:
        """Draw the game screen, sidebar, and any active modals."""
        screen.fill(THEME.bg)
        hits = HitBoxes()

        self._draw_board(screen, controller)
        self._draw_sidebar(screen, controller, mouse_pos, hits)

        if controller.pending_promotion is not None:
            self._draw_promotion_modal(screen, controller, mouse_pos, hits)
        elif show_restart_confirm:
            self._draw_restart_modal(screen, mouse_pos, hits)
        elif controller.is_game_over:
            self._draw_gameover_modal(screen, controller, mouse_pos, hits)

        return hits

    def _draw_board(self, screen: pygame.Surface, controller: GameController) -> None:
        board = controller.board
        in_check = ChessRules.is_check(board)
        checked_king_sq = board.king_square(board.turn) if in_check else None

        # Board border
        border_rect = pygame.Rect(
            BOARD_OFFSET_X - 2, BOARD_OFFSET_Y - 2, BOARD_SIZE + 4, BOARD_SIZE + 4
        )
        pygame.draw.rect(screen, THEME.panel_border, border_rect, width=2)

        for rank in range(8):
            for file in range(8):
                sq = chess.square(file, rank)
                rect = self.square_to_rect(sq)
                is_light = (file + rank) % 2 == 1

                color = THEME.light_square if is_light else THEME.dark_square
                if controller.last_move and sq in (
                    controller.last_move.from_square,
                    controller.last_move.to_square,
                ):
                    color = THEME.last_move_light if is_light else THEME.last_move_dark
                if controller.selected_square == sq:
                    color = THEME.selected_square
                if checked_king_sq == sq:
                    color = THEME.check_highlight

                pygame.draw.rect(screen, color, rect)

                # Coordinate labels on bottom rank (rank 0) and left file (file 0)
                label_color = THEME.dark_square if is_light else THEME.light_square
                if rank == 0:
                    lbl = self.fonts.coord.render(chess.FILE_NAMES[file], True, label_color)
                    screen.blit(lbl, (rect.right - lbl.get_width() - 4, rect.bottom - lbl.get_height() - 2))
                if file == 0:
                    lbl = self.fonts.coord.render(str(rank + 1), True, label_color)
                    screen.blit(lbl, (rect.left + 4, rect.top + 2))

                # Legal move indicators
                if sq in controller.legal_destinations:
                    self._draw_legal_indicator(screen, rect, board.piece_at(sq) is not None)

                # Piece sprite
                piece = board.piece_at(sq)
                if piece is not None:
                    surf = self.pieces.get_surface(piece.piece_type, piece.color)
                    screen.blit(surf, rect.topleft)

    def _draw_legal_indicator(
        self, screen: pygame.Surface, rect: pygame.Rect, is_capture: bool
    ) -> None:
        overlay = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        center = (SQUARE_SIZE // 2, SQUARE_SIZE // 2)
        if is_capture:
            pygame.draw.circle(overlay, THEME.legal_dot, center, SQUARE_SIZE // 2 - 4, width=6)
        else:
            pygame.draw.circle(overlay, THEME.legal_dot, center, SQUARE_SIZE // 6)
        screen.blit(overlay, rect.topleft)

    def _draw_sidebar(
        self,
        screen: pygame.Surface,
        controller: GameController,
        mouse_pos: tuple[int, int],
        hits: HitBoxes,
    ) -> None:
        panel = pygame.Rect(SIDEBAR_X, BOARD_OFFSET_Y, SIDEBAR_WIDTH, BOARD_SIZE)
        pygame.draw.rect(screen, THEME.panel_bg, panel, border_radius=10)
        pygame.draw.rect(screen, THEME.panel_border, panel, width=1, border_radius=10)

        pad = 16
        x = panel.left + pad
        w = panel.width - 2 * pad

        # Timers
        timer_h = 54
        half_w = (w - 10) // 2
        self._draw_timer_box(
            screen,
            pygame.Rect(x, panel.top + pad, half_w, timer_h),
            "White",
            controller.white_time,
            active=(controller.board.turn == chess.WHITE and not controller.is_game_over),
        )
        self._draw_timer_box(
            screen,
            pygame.Rect(x + half_w + 10, panel.top + pad, half_w, timer_h),
            "Black",
            controller.black_time,
            active=(controller.board.turn == chess.BLACK and not controller.is_game_over),
        )

        # Status & AI Thinking indicator
        status_rect = pygame.Rect(x, panel.top + pad + 66, w, 46)
        pygame.draw.rect(screen, THEME.bg, status_rect, border_radius=8)
        status_text, status_color = self._format_status(controller)
        lbl = self.fonts.body.render(status_text, True, status_color)
        screen.blit(lbl, lbl.get_rect(center=status_rect.center))

        # Difficulty selector (5 levels)
        diff_title = self.fonts.small.render("AI Difficulty", True, THEME.text_muted)
        screen.blit(diff_title, (x, panel.top + 140))
        diffs = list(Difficulty)
        btn_w = (w - (len(diffs) - 1) * 4) // len(diffs)
        for idx, diff in enumerate(diffs):
            btn = pygame.Rect(x + idx * (btn_w + 4), panel.top + 160, btn_w, 30)
            self._draw_button(
                screen,
                btn,
                diff.value[:4] if len(diff.value) > 6 else diff.value,
                mouse_pos,
                active=(controller.difficulty == diff),
                small=True,
            )
            hits.sidebar_diff_btns[diff] = btn

        # Move History Panel
        hist_title = self.fonts.small.render("Move History", True, THEME.text_muted)
        screen.blit(hist_title, (x, panel.top + 202))

        hist_rect = pygame.Rect(x, panel.top + 222, w, 290)
        pygame.draw.rect(screen, THEME.bg, hist_rect, border_radius=8)
        self._draw_move_history(screen, controller, hist_rect)

        # Action Buttons
        btn_y = panel.bottom - 110
        undo_rect = pygame.Rect(x, btn_y, half_w, 42)
        restart_rect = pygame.Rect(x + half_w + 10, btn_y, half_w, 42)
        new_game_rect = pygame.Rect(x, btn_y + 52, w, 42)

        self._draw_button(screen, undo_rect, "Undo Move", mouse_pos)
        self._draw_button(screen, restart_rect, "Restart", mouse_pos)
        self._draw_button(screen, new_game_rect, "New Game (Menu)", mouse_pos, primary=True)

        hits.undo_btn = undo_rect
        hits.restart_btn = restart_rect
        hits.new_game_btn = new_game_rect

    def _draw_timer_box(
        self,
        screen: pygame.Surface,
        rect: pygame.Rect,
        label: str,
        seconds: float,
        active: bool,
    ) -> None:
        pygame.draw.rect(screen, THEME.bg, rect, border_radius=8)
        if active:
            pygame.draw.rect(screen, THEME.accent, rect, width=2, border_radius=8)

        mins, secs = divmod(int(seconds), 60)
        lbl = self.fonts.small.render(label, True, THEME.text_muted)
        tm = self.fonts.heading.render(f"{mins:02d}:{secs:02d}", True, THEME.text_primary)
        screen.blit(lbl, (rect.left + 10, rect.top + 6))
        screen.blit(tm, (rect.left + 10, rect.top + 24))

    def _draw_move_history(
        self, screen: pygame.Surface, controller: GameController, rect: pygame.Rect
    ) -> None:
        sans = controller.board.get_san_history()
        if not sans:
            empty = self.fonts.small.render("No moves yet", True, THEME.text_muted)
            screen.blit(empty, empty.get_rect(center=rect.center))
            return

        pairs: list[str] = []
        for i in range(0, len(sans), 2):
            move_num = i // 2 + 1
            w_move = sans[i]
            b_move = sans[i + 1] if i + 1 < len(sans) else ""
            pairs.append(f"{move_num:>2}. {w_move:<8} {b_move}")

        max_lines = (rect.height - 16) // 22
        visible = pairs[-max_lines:]
        for row_idx, line in enumerate(visible):
            surf = self.fonts.mono.render(line, True, THEME.text_primary)
            screen.blit(surf, (rect.left + 12, rect.top + 8 + row_idx * 22))

    def _draw_promotion_modal(
        self,
        screen: pygame.Surface,
        controller: GameController,
        mouse_pos: tuple[int, int],
        hits: HitBoxes,
    ) -> None:
        self._draw_dim_overlay(screen)
        modal = pygame.Rect((WINDOW_WIDTH - 360) // 2, (WINDOW_HEIGHT - 170) // 2, 360, 170)
        pygame.draw.rect(screen, THEME.panel_bg, modal, border_radius=12)
        pygame.draw.rect(screen, THEME.panel_border, modal, width=2, border_radius=12)

        title = self.fonts.heading.render("Choose Promotion Piece", True, THEME.text_primary)
        screen.blit(title, title.get_rect(centerx=modal.centerx, top=modal.top + 16))

        promo_types = (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)
        for idx, pt in enumerate(promo_types):
            btn = pygame.Rect(modal.left + 20 + idx * 82, modal.top + 64, 72, 72)
            hovered = btn.collidepoint(mouse_pos)
            pygame.draw.rect(
                screen,
                THEME.button_hover if hovered else THEME.button_bg,
                btn,
                border_radius=8,
            )
            surf = self.promo_pieces.get_surface(pt, controller.human_color)
            screen.blit(surf, btn.topleft)
            hits.promo_btns[pt] = btn

    def _draw_restart_modal(
        self, screen: pygame.Surface, mouse_pos: tuple[int, int], hits: HitBoxes
    ) -> None:
        self._draw_dim_overlay(screen)
        modal = pygame.Rect((WINDOW_WIDTH - 360) // 2, (WINDOW_HEIGHT - 160) // 2, 360, 160)
        pygame.draw.rect(screen, THEME.panel_bg, modal, border_radius=12)
        pygame.draw.rect(screen, THEME.panel_border, modal, width=2, border_radius=12)

        title = self.fonts.heading.render("Restart Current Game?", True, THEME.text_primary)
        screen.blit(title, title.get_rect(centerx=modal.centerx, top=modal.top + 28))

        confirm_btn = pygame.Rect(modal.left + 32, modal.bottom - 64, 140, 42)
        cancel_btn = pygame.Rect(modal.right - 172, modal.bottom - 64, 140, 42)
        self._draw_button(screen, confirm_btn, "Restart", mouse_pos, danger=True)
        self._draw_button(screen, cancel_btn, "Cancel", mouse_pos)
        hits.confirm_restart_btn = confirm_btn
        hits.cancel_restart_btn = cancel_btn

    def _draw_gameover_modal(
        self,
        screen: pygame.Surface,
        controller: GameController,
        mouse_pos: tuple[int, int],
        hits: HitBoxes,
    ) -> None:
        self._draw_dim_overlay(screen)
        modal = pygame.Rect((WINDOW_WIDTH - 400) // 2, (WINDOW_HEIGHT - 190) // 2, 400, 190)
        pygame.draw.rect(screen, THEME.panel_bg, modal, border_radius=12)
        pygame.draw.rect(screen, THEME.panel_border, modal, width=2, border_radius=12)

        status = controller.game_status
        if status == GameStatus.CHECKMATE:
            winner = "White" if ChessRules.get_winner(controller.board) == chess.WHITE else "Black"
            headline = "Checkmate!"
            sub = f"{winner} wins the game."
        else:
            headline = "Game Drawn"
            sub = status.value.replace("_", " ").title()

        t1 = self.fonts.title.render(headline, True, THEME.text_primary)
        t2 = self.fonts.body.render(sub, True, THEME.text_muted)
        screen.blit(t1, t1.get_rect(centerx=modal.centerx, top=modal.top + 24))
        screen.blit(t2, t2.get_rect(centerx=modal.centerx, top=modal.top + 72))

        again_btn = pygame.Rect(modal.left + 30, modal.bottom - 64, 160, 42)
        menu_btn = pygame.Rect(modal.right - 190, modal.bottom - 64, 160, 42)
        self._draw_button(screen, again_btn, "Play Again", mouse_pos, primary=True)
        self._draw_button(screen, menu_btn, "Main Menu", mouse_pos)
        hits.gameover_play_again_btn = again_btn
        hits.gameover_menu_btn = menu_btn

    def _draw_dim_overlay(self, screen: pygame.Surface) -> None:
        overlay = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
        overlay.fill(THEME.overlay)
        screen.blit(overlay, (0, 0))

    def _draw_button(
        self,
        screen: pygame.Surface,
        rect: pygame.Rect,
        text: str,
        mouse_pos: tuple[int, int],
        active: bool = False,
        primary: bool = False,
        danger: bool = False,
        small: bool = False,
    ) -> None:
        hovered = rect.collidepoint(mouse_pos)
        if danger:
            bg = THEME.danger
        elif primary or active:
            bg = THEME.accent_hover if hovered else THEME.accent
        else:
            bg = THEME.button_hover if hovered else THEME.button_bg

        pygame.draw.rect(screen, bg, rect, border_radius=8)
        font = self.fonts.small if small else self.fonts.body
        lbl = font.render(text, True, THEME.text_primary)
        screen.blit(lbl, lbl.get_rect(center=rect.center))

    @staticmethod
    def _format_status(controller: GameController) -> tuple[str, tuple[int, int, int]]:
        if controller.is_game_over:
            if controller.game_status == GameStatus.CHECKMATE:
                winner = (
                    "White"
                    if ChessRules.get_winner(controller.board) == chess.WHITE
                    else "Black"
                )
                return f"Checkmate — {winner} wins!", THEME.warning
            return f"Draw ({controller.game_status.value.replace('_', ' ').title()})", THEME.warning
        if controller.is_ai_thinking:
            return "AI is thinking...", THEME.accent_hover
        turn_name = "White" if controller.board.turn == chess.WHITE else "Black"
        if ChessRules.is_check(controller.board):
            return f"{turn_name} to move (Check!)", THEME.check_highlight
        return f"{turn_name} to move", THEME.text_primary

    @staticmethod
    def square_to_rect(square: chess.Square) -> pygame.Rect:
        """Convert a ``chess.Square`` to screen coordinates (White at bottom)."""
        file = chess.square_file(square)
        rank = chess.square_rank(square)
        x = BOARD_OFFSET_X + file * SQUARE_SIZE
        y = BOARD_OFFSET_Y + (7 - rank) * SQUARE_SIZE
        return pygame.Rect(x, y, SQUARE_SIZE, SQUARE_SIZE)

    @staticmethod
    def pos_to_square(pos: tuple[int, int]) -> chess.Square | None:
        """Convert screen ``(x, y)`` coordinates to a ``chess.Square``, or ``None``."""
        x, y = pos
        if not (
            BOARD_OFFSET_X <= x < BOARD_OFFSET_X + BOARD_SIZE
            and BOARD_OFFSET_Y <= y < BOARD_OFFSET_Y + BOARD_SIZE
        ):
            return None
        file = (x - BOARD_OFFSET_X) // SQUARE_SIZE
        rank = 7 - (y - BOARD_OFFSET_Y) // SQUARE_SIZE
        return chess.square(file, rank)
