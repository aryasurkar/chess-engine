"""Piece mobility and central control evaluation using fast bitboard attacks."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard

_CENTER_SQUARES: int = (
    chess.BB_D4 | chess.BB_D5 | chess.BB_E4 | chess.BB_E5
)
_MOBILITY_WEIGHTS: dict[chess.PieceType, int] = {
    chess.KNIGHT: 4,
    chess.BISHOP: 4,
    chess.ROOK: 2,
    chess.QUEEN: 1,
}
CENTER_CONTROL_BONUS = 4


class MobilityEvaluator:
    """Evaluates piece mobility and central square control from White's perspective."""

    def evaluate(self, board: ChessBoard) -> int:
        raw = board.raw_board
        white_score = self._evaluate_color(raw, chess.WHITE)
        black_score = self._evaluate_color(raw, chess.BLACK)
        return white_score - black_score

    def _evaluate_color(self, raw: chess.Board, color: chess.Color) -> int:
        friendly_occ = raw.occupied_co[color]
        score = 0

        for piece_type, weight in _MOBILITY_WEIGHTS.items():
            for sq in raw.pieces(piece_type, color):
                attacks = int(raw.attacks(sq)) & ~friendly_occ
                mobility = attacks.bit_count()
                center_hits = (attacks & _CENTER_SQUARES).bit_count()
                score += mobility * weight + center_hits * CENTER_CONTROL_BONUS

        return score
