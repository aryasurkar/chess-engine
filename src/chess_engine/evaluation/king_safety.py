"""King safety evaluation: pawn shield, open files near king, attacking pressure."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.evaluation.game_phase import compute_phase_factor

PAWN_SHIELD_BONUS = 12
OPEN_FILE_PENALTY = 20
SEMI_OPEN_FILE_PENALTY = 10
KING_ZONE_ATTACK_PENALTY = 8


class KingSafetyEvaluator:
    """Evaluates king safety scaled by middlegame phase factor."""

    def evaluate(self, board: ChessBoard, mg_factor: float | None = None) -> int:
        if mg_factor is None:
            mg_factor = compute_phase_factor(board)
        if mg_factor <= 0.15:
            return 0

        raw = board.raw_board
        white_safety = self._evaluate_king(raw, chess.WHITE)
        black_safety = self._evaluate_king(raw, chess.BLACK)
        return round((white_safety - black_safety) * mg_factor)

    def _evaluate_king(self, raw: chess.Board, color: chess.Color) -> int:
        king_sq = raw.king(color)
        if king_sq is None:
            return 0

        enemy = not color
        kf = chess.square_file(king_sq)
        kr = chess.square_rank(king_sq)
        friendly_pawns = raw.pieces(chess.PAWN, color)
        enemy_pawns = raw.pieces(chess.PAWN, enemy)
        score = 0

        # 1. Pawn shield (1 or 2 ranks in front of king on adjacent/same files)
        shield_ranks = (
            [r for r in (kr + 1, kr + 2) if 0 <= r <= 7]
            if color == chess.WHITE
            else [r for r in (kr - 1, kr - 2) if 0 <= r <= 7]
        )
        for df in (-1, 0, 1):
            f = kf + df
            if not (0 <= f <= 7):
                continue
            file_bb = chess.BB_FILES[f]
            has_friendly_pawn = bool(friendly_pawns & file_bb)
            has_enemy_pawn = bool(enemy_pawns & file_bb)

            # Open / semi-open file near king
            if not has_friendly_pawn and not has_enemy_pawn:
                score -= OPEN_FILE_PENALTY
            elif not has_friendly_pawn:
                score -= SEMI_OPEN_FILE_PENALTY

            for sr in shield_ranks:
                if chess.square(f, sr) in friendly_pawns:
                    score += PAWN_SHIELD_BONUS
                    break

        # 2. Attacking pressure on 3x3 king zone
        zone_mask = chess.BB_KING_ATTACKS[king_sq] | chess.BB_SQUARES[king_sq]
        for sq in chess.SquareSet(zone_mask):
            attackers = raw.attackers(enemy, sq)
            if attackers:
                score -= KING_ZONE_ATTACK_PENALTY * len(attackers)

        return score
