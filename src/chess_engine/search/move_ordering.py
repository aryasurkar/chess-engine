"""Move ordering heuristics: TT move, promotions, MVV-LVA, killers, history."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.evaluation.material import PIECE_VALUES

_TT_MOVE_SCORE = 1_000_000
_PROMOTION_BASE_SCORE = 900_000
_CAPTURE_BASE_SCORE = 100_000
_KILLER_PRIMARY_SCORE = 50_000
_KILLER_SECONDARY_SCORE = 40_000
_CHECK_BONUS = 5_000
_MAX_HISTORY_SCORE = 30_000


class MoveOrderer:
    """Orders legal moves to maximize Alpha-Beta pruning efficiency.

    Priority order:
        1. Transposition table best move (if available).
        2. Pawn promotions.
        3. Captures ordered by MVV-LVA (Most Valuable Victim - Least Valuable Attacker).
        4. Killer moves (quiet moves that caused beta-cutoffs at the same ply).
        5. Quiet moves ordered by History Heuristic (plus optional check bonus).
    """

    def __init__(
        self,
        max_plies: int = 64,
        use_killers: bool = True,
        use_history: bool = True,
        use_checks: bool = True,
    ) -> None:
        self._max_plies = max_plies
        self.use_killers = use_killers
        self.use_history = use_history
        self.use_checks = use_checks
        self._killers: list[list[chess.Move | None]] = [
            [None, None] for _ in range(max_plies)
        ]
        self._history: dict[tuple[chess.Color, int, int], int] = {}

    def clear(self) -> None:
        """Reset killer and history tables for a fresh search."""
        self._killers = [[None, None] for _ in range(self._max_plies)]
        self._history.clear()

    def record_killer(self, ply: int, move: chess.Move) -> None:
        """Record a quiet move that caused a beta-cutoff at ``ply``."""
        if not self.use_killers or ply >= self._max_plies:
            return
        if self._killers[ply][0] != move:
            self._killers[ply][1] = self._killers[ply][0]
            self._killers[ply][0] = move

    def record_history(self, color: chess.Color, move: chess.Move, depth: int) -> None:
        """Increment history score for a quiet move that caused a beta-cutoff."""
        if not self.use_history:
            return
        key = (color, move.from_square, move.to_square)
        updated = self._history.get(key, 0) + depth * depth
        if updated > _MAX_HISTORY_SCORE:
            updated = _MAX_HISTORY_SCORE
        self._history[key] = updated

    def order_moves(
        self,
        board: ChessBoard,
        moves: list[chess.Move],
        ply: int = 0,
        tt_move: chess.Move | None = None,
    ) -> list[chess.Move]:
        """Return ``moves`` sorted from highest to lowest estimated quality."""
        return sorted(
            moves,
            key=lambda m: self.score_move(board, m, ply=ply, tt_move=tt_move),
            reverse=True,
        )

    def score_move(
        self,
        board: ChessBoard,
        move: chess.Move,
        ply: int = 0,
        tt_move: chess.Move | None = None,
    ) -> int:
        """Assign an ordering priority score to a single legal move."""
        if tt_move is not None and move == tt_move:
            return _TT_MOVE_SCORE

        raw = board.raw_board
        score = 0

        if move.promotion is not None:
            score += _PROMOTION_BASE_SCORE + PIECE_VALUES[move.promotion]

        if raw.is_capture(move):
            score += _CAPTURE_BASE_SCORE + self._mvv_lva_score(raw, move)
            return score

        if self.use_killers and ply < self._max_plies:
            if move == self._killers[ply][0]:
                score += _KILLER_PRIMARY_SCORE
            elif move == self._killers[ply][1]:
                score += _KILLER_SECONDARY_SCORE

        if self.use_history:
            key = (board.turn, move.from_square, move.to_square)
            score += self._history.get(key, 0)

        if self.use_checks and raw.gives_check(move):
            score += _CHECK_BONUS

        return score

    @staticmethod
    def _mvv_lva_score(raw: chess.Board, move: chess.Move) -> int:
        """Compute Most Valuable Victim - Least Valuable Attacker score."""
        attacker_piece = raw.piece_at(move.from_square)
        attacker_value = (
            PIECE_VALUES[attacker_piece.piece_type] if attacker_piece else 0
        )

        if raw.is_en_passant(move):
            victim_value = PIECE_VALUES[chess.PAWN]
        else:
            victim_piece = raw.piece_at(move.to_square)
            victim_value = (
                PIECE_VALUES[victim_piece.piece_type] if victim_piece else 0
            )

        return 10 * victim_value - attacker_value
