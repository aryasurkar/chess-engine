"""Game controller managing PvAI/PvP match state, timers, FEN/PGN, and AI thread."""

from __future__ import annotations

import queue
import threading
import time
from enum import Enum
from pathlib import Path

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.core.movegen import MoveGenerator
from chess_engine.core.rules import ChessRules, GameStatus
from chess_engine.engine import ChessEngine
from chess_engine.search.stats import SearchResult
from config.settings import DIFFICULTY_PRESETS, Difficulty


class GameMode(str, Enum):
    """Supported match modes."""

    PLAYER_VS_AI = "Player vs AI"
    PLAYER_VS_PLAYER = "Player vs Player"


class GameController:
    """Coordinates PvAI and PvP gameplay without coupling to any specific GUI."""

    def __init__(
        self,
        human_color: chess.Color = chess.WHITE,
        difficulty: Difficulty = Difficulty.MEDIUM,
        mode: GameMode = GameMode.PLAYER_VS_AI,
    ) -> None:
        self.board = ChessBoard()
        self.human_color: chess.Color = human_color
        self.difficulty: Difficulty = difficulty
        self.mode: GameMode = mode

        preset = DIFFICULTY_PRESETS[difficulty]
        self.engine = ChessEngine(
            config=preset.search_config,
            use_opening_book=preset.use_opening_book,
        )

        self.selected_square: chess.Square | None = None
        self.legal_destinations: set[chess.Square] = set()
        self.pending_promotion: tuple[chess.Square, chess.Square] | None = None
        self.last_move: chess.Move | None = None
        self.last_search_result: SearchResult | None = None

        self.is_ai_thinking: bool = False
        self._ai_queue: queue.Queue[tuple[int, SearchResult]] = queue.Queue()
        self._game_generation: int = 0

        self.white_time: float = 0.0
        self.black_time: float = 0.0
        self._turn_start_time: float = time.perf_counter()

    @property
    def ai_color(self) -> chess.Color:
        """Return the color controlled by the AI in PvAI mode."""
        return not self.human_color

    @property
    def is_human_turn(self) -> bool:
        """Return True if a human player is allowed to move now."""
        if self.is_game_over or self.is_ai_thinking:
            return False
        if self.mode == GameMode.PLAYER_VS_PLAYER:
            return True
        return self.board.turn == self.human_color

    @property
    def active_human_color(self) -> chess.Color:
        """Return the color of the human currently moving."""
        if self.mode == GameMode.PLAYER_VS_PLAYER:
            return self.board.turn
        return self.human_color

    @property
    def is_game_over(self) -> bool:
        """Return True if the game has ended."""
        return ChessRules.is_game_over(self.board)

    @property
    def game_status(self) -> GameStatus:
        """Return the current ``GameStatus``."""
        return ChessRules.get_status(self.board)

    def new_game(
        self,
        human_color: chess.Color | None = None,
        difficulty: Difficulty | None = None,
        mode: GameMode | None = None,
    ) -> None:
        """Start a fresh game with optional updated mode, side, and difficulty."""
        if human_color is not None:
            self.human_color = human_color
        if difficulty is not None:
            self.set_difficulty(difficulty)
        if mode is not None:
            self.mode = mode

        self._game_generation += 1
        self.board.reset()
        self.engine.clear_cache()
        self._reset_ui_state()

        self.white_time = 0.0
        self.black_time = 0.0
        self._turn_start_time = time.perf_counter()

        if self.mode == GameMode.PLAYER_VS_AI and self.board.turn == self.ai_color:
            self.request_ai_move()

    def set_difficulty(self, difficulty: Difficulty) -> None:
        """Change the AI difficulty level."""
        self.difficulty = difficulty
        preset = DIFFICULTY_PRESETS[difficulty]
        self.engine.set_config(
            preset.search_config, use_opening_book=preset.use_opening_book
        )

    def export_fen(self) -> str:
        """Export the current board position as a FEN string."""
        return self.board.to_fen()

    def import_fen(self, fen: str) -> None:
        """Load a board position from a FEN string and reset turn state."""
        self._game_generation += 1
        self.board.load_fen(fen)
        self.engine.clear_cache()
        self._reset_ui_state()
        self._turn_start_time = time.perf_counter()

        if (
            self.mode == GameMode.PLAYER_VS_AI
            and not self.is_game_over
            and self.board.turn == self.ai_color
        ):
            self.request_ai_move()

    def export_pgn(self) -> str:
        """Export the current game as a PGN string."""
        white_name = (
            "Human"
            if (self.mode == GameMode.PLAYER_VS_PLAYER or self.human_color == chess.WHITE)
            else f"AI ({self.difficulty.value})"
        )
        black_name = (
            "Human"
            if (self.mode == GameMode.PLAYER_VS_PLAYER or self.human_color == chess.BLACK)
            else f"AI ({self.difficulty.value})"
        )
        return self.board.to_pgn(white=white_name, black=black_name)

    def save_pgn(self, path: str | Path) -> None:
        """Save the current game PGN to ``path``."""
        Path(path).write_text(self.export_pgn(), encoding="utf-8")

    def load_pgn(self, pgn_text: str) -> None:
        """Load a game from a PGN string."""
        self._game_generation += 1
        self.board = ChessBoard.from_pgn(pgn_text)
        self.engine.clear_cache()
        self._reset_ui_state()
        history = self.board.move_history
        self.last_move = history[-1] if history else None
        self._turn_start_time = time.perf_counter()

    def load_pgn_file(self, path: str | Path) -> None:
        """Load a game from a PGN file."""
        self.load_pgn(Path(path).read_text(encoding="utf-8"))

    def update_timer(self) -> None:
        """Accumulate elapsed time for the active side."""
        if self.is_game_over:
            return
        now = time.perf_counter()
        delta = now - self._turn_start_time
        self._turn_start_time = now
        if self.board.turn == chess.WHITE:
            self.white_time += delta
        else:
            self.black_time += delta

    def select_square(self, square: chess.Square) -> bool:
        """Handle a human click on ``square``. Returns True if a move was played."""
        if not self.is_human_turn or self.pending_promotion is not None:
            return False

        if self.selected_square is not None and square in self.legal_destinations:
            return self._try_move(self.selected_square, square)

        piece = self.board.piece_at(square)
        if piece is not None and piece.color == self.active_human_color:
            self.selected_square = square
            moves = MoveGenerator.get_legal_moves_from(self.board, square)
            self.legal_destinations = {m.to_square for m in moves}
            return False

        self.selected_square = None
        self.legal_destinations.clear()
        return False

    def complete_promotion(self, piece_type: chess.PieceType) -> bool:
        """Complete a pending pawn promotion with the chosen ``piece_type``."""
        if self.pending_promotion is None:
            return False
        from_sq, to_sq = self.pending_promotion
        self.pending_promotion = None
        move = chess.Move(from_sq, to_sq, promotion=piece_type)
        return self._execute_human_move(move)

    def cancel_promotion(self) -> None:
        """Cancel a pending promotion modal and clear selection."""
        self.pending_promotion = None
        self.selected_square = None
        self.legal_destinations.clear()

    def undo_move(self) -> bool:
        """Undo last turn (2 plies in PvAI if AI already moved, 1 ply in PvP)."""
        if self.is_ai_thinking or not self.board.can_undo:
            return False

        self.pending_promotion = None
        self.selected_square = None
        self.legal_destinations.clear()

        self.board.undo_move()
        if (
            self.mode == GameMode.PLAYER_VS_AI
            and self.board.turn != self.human_color
            and self.board.can_undo
        ):
            self.board.undo_move()

        history = self.board.move_history
        self.last_move = history[-1] if history else None
        self._turn_start_time = time.perf_counter()
        return True

    def request_ai_move(self) -> None:
        """Launch the AI search in a background daemon thread."""
        if (
            self.mode != GameMode.PLAYER_VS_AI
            or self.is_ai_thinking
            or self.is_game_over
            or self.board.turn != self.ai_color
        ):
            return

        self.is_ai_thinking = True
        generation = self._game_generation
        board_snapshot = self.board.copy()

        def _worker() -> None:
            result = self.engine.select_move(board_snapshot)
            self._ai_queue.put((generation, result))

        threading.Thread(target=_worker, daemon=True).start()

    def poll_ai_result(self) -> bool:
        """Apply completed background AI move on the main thread."""
        try:
            generation, result = self._ai_queue.get_nowait()
        except queue.Empty:
            return False

        if generation != self._game_generation:
            return False

        self.update_timer()
        self.is_ai_thinking = False
        self.last_search_result = result

        if result.best_move is not None and not self.is_game_over:
            self.board.make_move(result.best_move)
            self.last_move = result.best_move
            self._turn_start_time = time.perf_counter()
            return True
        return False

    def _try_move(self, from_sq: chess.Square, to_sq: chess.Square) -> bool:
        matching = [
            m
            for m in MoveGenerator.get_legal_moves_from(self.board, from_sq)
            if m.to_square == to_sq
        ]
        if not matching:
            return False

        if any(m.promotion is not None for m in matching):
            self.pending_promotion = (from_sq, to_sq)
            self.selected_square = None
            self.legal_destinations.clear()
            return False

        return self._execute_human_move(matching[0])

    def _execute_human_move(self, move: chess.Move) -> bool:
        if not MoveGenerator.is_legal_move(self.board, move):
            return False

        self.update_timer()
        self.board.make_move(move)
        self.last_move = move
        self.selected_square = None
        self.legal_destinations.clear()
        self._turn_start_time = time.perf_counter()

        if (
            self.mode == GameMode.PLAYER_VS_AI
            and not self.is_game_over
            and self.board.turn == self.ai_color
        ):
            self.request_ai_move()
        return True

    def _reset_ui_state(self) -> None:
        self.selected_square = None
        self.legal_destinations.clear()
        self.pending_promotion = None
        self.last_move = None
        self.last_search_result = None
        self.is_ai_thinking = False
        self._drain_ai_queue()

    def _drain_ai_queue(self) -> None:
        while not self._ai_queue.empty():
            try:
                self._ai_queue.get_nowait()
            except queue.Empty:
                break
