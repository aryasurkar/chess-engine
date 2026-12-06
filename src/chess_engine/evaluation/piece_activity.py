"""Piece activity evaluation: bishop pair, open-file rooks, knight outposts, coordination."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard

BISHOP_PAIR_BONUS = 35
ROOK_OPEN_FILE_BONUS = 20
ROOK_SEMI_OPEN_FILE_BONUS = 10
KNIGHT_OUTPOST_BONUS = 25
CONNECTED_ROOKS_BONUS = 15


class PieceActivityEvaluator:
    """Evaluates piece activity and coordination from White's perspective."""

    def evaluate(self, board: ChessBoard) -> int:
        raw = board.raw_board
        return self._evaluate_color(raw, chess.WHITE) - self._evaluate_color(
            raw, chess.BLACK
        )

    def _evaluate_color(self, raw: chess.Board, color: chess.Color) -> int:
        enemy = not color
        friendly_pawns = raw.pieces(chess.PAWN, color)
        enemy_pawns = raw.pieces(chess.PAWN, enemy)
        score = 0

        # 1. Bishop pair
        if len(raw.pieces(chess.BISHOP, color)) >= 2:
            score += BISHOP_PAIR_BONUS

        # 2. Rook open / semi-open files & connected rooks
        rooks = list(raw.pieces(chess.ROOK, color))
        for sq in rooks:
            file_bb = chess.BB_FILES[chess.square_file(sq)]
            if not (friendly_pawns & file_bb):
                if not (enemy_pawns & file_bb):
                    score += ROOK_OPEN_FILE_BONUS
                else:
                    score += ROOK_SEMI_OPEN_FILE_BONUS

        if len(rooks) >= 2:
            r0, r1 = rooks[0], rooks[1]
            if r1 in raw.attacks(r0):
                score += CONNECTED_ROOKS_BONUS

        # 3. Knight outposts (ranks 4-6 for White, 3-5 for Black, pawn-supported, no enemy pawn attack)
        for sq in raw.pieces(chess.KNIGHT, color):
            f = chess.square_file(sq)
            r = chess.square_rank(sq)
            rel_rank = r if color == chess.WHITE else 7 - r
            if not (3 <= rel_rank <= 5):
                continue

            # Supported by friendly pawn
            if not (raw.attackers(color, sq) & friendly_pawns):
                continue

            # No enemy pawn ahead on adjacent files
            adj_mask = 0
            if f > 0:
                adj_mask |= chess.BB_FILES[f - 1]
            if f < 7:
                adj_mask |= chess.BB_FILES[f + 1]

            ahead_ranks = 0
            if color == chess.WHITE:
                for rk in range(r + 1, 8):
                    ahead_ranks |= chess.BB_RANKS[rk]
            else:
                for rk in range(0, r):
                    ahead_ranks |= chess.BB_RANKS[rk]

            if not (enemy_pawns & adj_mask & ahead_ranks):
                score += KNIGHT_OUTPOST_BONUS

        return score
