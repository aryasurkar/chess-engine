"""Pawn structure evaluation: doubled, isolated, passed, connected, backward pawns."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.evaluation.game_phase import compute_phase_factor

DOUBLED_PENALTY = 15
ISOLATED_PENALTY = 15
BACKWARD_PENALTY = 10
CONNECTED_BONUS = 10
PASSED_BONUS_BY_RANK: tuple[int, ...] = (0, 10, 15, 25, 40, 60, 85, 0)


class PawnStructureEvaluator:
    """Evaluates pawn structure features from White's perspective."""

    def evaluate(self, board: ChessBoard, mg_factor: float | None = None) -> int:
        raw = board.raw_board
        if mg_factor is None:
            mg_factor = compute_phase_factor(board)
        eg_scale = 1.0 + 0.5 * (1.0 - mg_factor)

        white_score = self._evaluate_color(raw, chess.WHITE, eg_scale)
        black_score = self._evaluate_color(raw, chess.BLACK, eg_scale)
        return white_score - black_score

    def _evaluate_color(
        self, raw: chess.Board, color: chess.Color, eg_scale: float
    ) -> int:
        pawns = raw.pieces(chess.PAWN, color)
        if not pawns:
            return 0

        enemy = not color
        enemy_pawns = raw.pieces(chess.PAWN, enemy)
        score = 0

        # File counts for doubled-pawn detection
        file_counts = [0] * 8
        pawn_squares = list(pawns)
        for sq in pawn_squares:
            file_counts[chess.square_file(sq)] += 1

        for count in file_counts:
            if count > 1:
                score -= DOUBLED_PENALTY * (count - 1)

        for sq in pawn_squares:
            f = chess.square_file(sq)
            r = chess.square_rank(sq)
            rel_rank = r if color == chess.WHITE else 7 - r

            # Adjacent friendly pawns
            adj_mask = 0
            if f > 0:
                adj_mask |= chess.BB_FILES[f - 1]
            if f < 7:
                adj_mask |= chess.BB_FILES[f + 1]

            has_adjacent_friendly = bool(pawns & adj_mask)
            if not has_adjacent_friendly:
                score -= ISOLATED_PENALTY

            # Connected (defended by or phalanx with friendly pawn)
            support_ranks = (
                chess.BB_RANKS[r] | (chess.BB_RANKS[r - 1] if r > 0 else 0)
                if color == chess.WHITE
                else chess.BB_RANKS[r] | (chess.BB_RANKS[r + 1] if r < 7 else 0)
            )
            if pawns & adj_mask & support_ranks:
                score += CONNECTED_BONUS

            # Passed pawn check: no enemy pawns ahead on same or adjacent files
            front_mask = chess.BB_FILES[f] | adj_mask
            ahead_ranks = 0
            if color == chess.WHITE:
                for rk in range(r + 1, 8):
                    ahead_ranks |= chess.BB_RANKS[rk]
            else:
                for rk in range(0, r):
                    ahead_ranks |= chess.BB_RANKS[rk]

            if not (enemy_pawns & front_mask & ahead_ranks):
                score += round(PASSED_BONUS_BY_RANK[rel_rank] * eg_scale)

            # Backward pawn: has adjacent friendly pawns, none behind/level, and stop square attacked by enemy pawn
            if has_adjacent_friendly:
                behind_or_level = 0
                if color == chess.WHITE:
                    for rk in range(0, r + 1):
                        behind_or_level |= chess.BB_RANKS[rk]
                else:
                    for rk in range(r, 8):
                        behind_or_level |= chess.BB_RANKS[rk]

                if not (pawns & adj_mask & behind_or_level):
                    stop_rank = r + 1 if color == chess.WHITE else r - 1
                    if 0 <= stop_rank <= 7:
                        stop_sq = chess.square(f, stop_rank)
                        if raw.attackers(enemy, stop_sq) & enemy_pawns:
                            score -= BACKWARD_PENALTY

        return score
