"""Game phase detection and tapered evaluation phase interpolation."""

from __future__ import annotations

from enum import Enum

import chess

from chess_engine.core.board import ChessBoard

# Standard phase weights per non-pawn piece (total starting phase = 24).
_PHASE_WEIGHTS: dict[chess.PieceType, int] = {
    chess.KNIGHT: 1,
    chess.BISHOP: 1,
    chess.ROOK: 2,
    chess.QUEEN: 4,
}
MAX_PHASE: int = 24


class GamePhase(str, Enum):
    """Discrete game phase classification."""

    OPENING = "opening"
    MIDDLEGAME = "middlegame"
    ENDGAME = "endgame"


def compute_phase_factor(board: ChessBoard) -> float:
    """Return continuous middlegame factor in ``[0.0, 1.0]``.

    ``1.0`` represents full opening/middlegame material; ``0.0`` represents
    a pure pawn/king endgame.
    """
    phase = 0
    for piece in board.piece_map().values():
        phase += _PHASE_WEIGHTS.get(piece.piece_type, 0)
    clamped = min(phase, MAX_PHASE)
    return clamped / MAX_PHASE


def detect_game_phase(board: ChessBoard) -> GamePhase:
    """Classify ``board`` into OPENING, MIDDLEGAME, or ENDGAME."""
    factor = compute_phase_factor(board)
    if factor <= 0.30:
        return GamePhase.ENDGAME
    if board.fullmove_number <= 10 and factor >= 0.75:
        return GamePhase.OPENING
    return GamePhase.MIDDLEGAME
