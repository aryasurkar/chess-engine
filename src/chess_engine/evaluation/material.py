"""Material evaluation in centipawns."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard

# Standard centipawn piece values. King is 0 because king safety/mate is
# handled through terminal-position scoring.
PIECE_VALUES: dict[chess.PieceType, int] = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0,
}


def calculate_material(board: ChessBoard) -> tuple[int, int, int]:
    """Compute White material, Black material, and total balance.

    Args:
        board: The chessboard position to evaluate.

    Returns:
        A tuple ``(white_material, black_material, balance)`` in centipawns,
        where ``balance = white_material - black_material``.
    """
    white_material = 0
    black_material = 0

    for piece in board.piece_map().values():
        value = PIECE_VALUES[piece.piece_type]
        if piece.color == chess.WHITE:
            white_material += value
        else:
            black_material += value

    return white_material, black_material, white_material - black_material


class MaterialEvaluator:
    """Evaluates pure material balance in centipawns from White's perspective."""

    def evaluate(self, board: ChessBoard) -> int:
        """Return ``white_material - black_material``."""
        _, _, balance = calculate_material(board)
        return balance
