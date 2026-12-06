"""Negamax Alpha-Beta search with optional PVS, Quiescence, TT, and Move Ordering."""

from __future__ import annotations

import threading
import time

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.core.movegen import MoveGenerator
from chess_engine.core.rules import ChessRules
from chess_engine.evaluation.evaluator import PositionEvaluator
from chess_engine.search.config import MATE_SCORE
from chess_engine.search.move_ordering import MoveOrderer
from chess_engine.search.transposition import BoundType, TranspositionTable

_INF = MATE_SCORE + 10_000
_MAX_QUIESCENCE_DEPTH = 8


class SearchTimeout(Exception):
    """Raised internally when the search time budget is exceeded."""


class AlphaBetaSearch:
    """Alpha-Beta pruning search using the Negamax formulation.

    All internal scores are from the side-to-move's perspective (Negamax),
    and the final root score is converted to White's perspective so it matches
    ``MinimaxSearch`` and ``PositionEvaluator``.
    """

    def __init__(
        self,
        evaluator: PositionEvaluator,
        move_orderer: MoveOrderer | None = None,
        transposition_table: TranspositionTable | None = None,
        use_quiescence: bool = False,
        use_pvs: bool = False,
    ) -> None:
        self._evaluator = evaluator
        self._move_orderer = move_orderer
        self._tt = transposition_table
        self.use_quiescence = use_quiescence
        self.use_pvs = use_pvs

        self.nodes_searched: int = 0
        self.pruned_branches: int = 0
        self._deadline: float | None = None
        self._stop_event: threading.Event | None = None

    def search(
        self,
        board: ChessBoard,
        depth: int,
        deadline: float | None = None,
        reset_stats: bool = True,
        stop_event: threading.Event | None = None,
    ) -> tuple[chess.Move | None, int]:
        """Search ``board`` to ``depth`` plies and return ``(best_move, white_score)``."""
        if depth < 1:
            raise ValueError(f"Search depth must be >= 1, got {depth}")

        if reset_stats:
            self.nodes_searched = 0
            self.pruned_branches = 0
        self._deadline = deadline
        self._stop_event = stop_event

        work_board = board.copy()
        best_move, side_score = self._negamax_root(work_board, depth)
        white_score = side_score if work_board.turn == chess.WHITE else -side_score
        return best_move, white_score

    def _check_timeout(self) -> None:
        if (self.nodes_searched & 1023) != 0:
            return
        if self._stop_event is not None and self._stop_event.is_set():
            raise SearchTimeout()
        if self._deadline is not None and time.perf_counter() >= self._deadline:
            raise SearchTimeout()

    def _negamax_root(
        self, board: ChessBoard, depth: int
    ) -> tuple[chess.Move | None, int]:
        self.nodes_searched += 1
        self._check_timeout()

        if ChessRules.is_checkmate(board):
            return None, -(MATE_SCORE - 0)
        if ChessRules.is_draw(board):
            return None, 0

        legal_moves = MoveGenerator.get_legal_moves(board)
        if not legal_moves:
            return None, 0

        tt_move = self._tt.probe_move(board.zobrist_hash) if self._tt is not None else None
        if self._move_orderer is not None:
            legal_moves = self._move_orderer.order_moves(
                board, legal_moves, ply=0, tt_move=tt_move
            )

        alpha = -_INF
        beta = _INF
        best_move: chess.Move | None = None
        best_score = -_INF

        for idx, move in enumerate(legal_moves):
            board.make_move(move)
            if self.use_pvs and idx > 0:
                score = -self._negamax(board, depth - 1, -alpha - 1, -alpha, ply=1)
                if alpha < score < beta:
                    score = -self._negamax(board, depth - 1, -beta, -alpha, ply=1)
            else:
                score = -self._negamax(board, depth - 1, -beta, -alpha, ply=1)
            board.undo_move()

            if score > best_score:
                best_score = score
                best_move = move
            if score > alpha:
                alpha = score

        if self._tt is not None and best_move is not None:
            self._tt.store(
                board.zobrist_hash, depth, best_score, BoundType.EXACT, best_move, ply=0
            )

        return best_move, best_score

    def _negamax(
        self,
        board: ChessBoard,
        remaining_depth: int,
        alpha: int,
        beta: int,
        ply: int,
    ) -> int:
        self.nodes_searched += 1
        self._check_timeout()

        # Repetition and draw checks must run BEFORE transposition table lookup
        # so repetition-sensitive positions are never polluted by stale TT entries.
        if ChessRules.is_checkmate(board):
            return -(MATE_SCORE - ply)
        if board.raw_board.is_repetition(2) or ChessRules.is_draw(board):
            return 0

        alpha_orig = alpha
        zobrist_key = board.zobrist_hash if self._tt is not None else 0
        tt_move: chess.Move | None = None

        if self._tt is not None:
            hit, tt_score, tt_move = self._tt.probe(
                zobrist_key, remaining_depth, alpha, beta, ply=ply
            )
            if hit:
                return tt_score

        if remaining_depth <= 0:
            if self.use_quiescence:
                return self._quiescence(board, alpha, beta, ply, q_depth=0)
            return self._evaluator.evaluate_for_side(board)

        legal_moves = MoveGenerator.get_legal_moves(board)
        if not legal_moves:
            return 0

        if self._move_orderer is not None:
            legal_moves = self._move_orderer.order_moves(
                board, legal_moves, ply=ply, tt_move=tt_move
            )

        best_score = -_INF
        best_move: chess.Move | None = None
        total_moves = len(legal_moves)

        for idx, move in enumerate(legal_moves):
            is_capture = MoveGenerator.is_capture(board, move)
            board.make_move(move)

            if self.use_pvs and idx > 0:
                score = -self._negamax(board, remaining_depth - 1, -alpha - 1, -alpha, ply + 1)
                if alpha < score < beta:
                    score = -self._negamax(board, remaining_depth - 1, -beta, -alpha, ply + 1)
            else:
                score = -self._negamax(board, remaining_depth - 1, -beta, -alpha, ply + 1)

            board.undo_move()

            if score > best_score:
                best_score = score
                best_move = move
            if score > alpha:
                alpha = score

            if alpha >= beta:
                self.pruned_branches += total_moves - idx - 1
                if self._move_orderer is not None and not is_capture and move.promotion is None:
                    self._move_orderer.record_killer(ply, move)
                    self._move_orderer.record_history(board.turn, move, remaining_depth)
                break

        if self._tt is not None:
            if best_score <= alpha_orig:
                flag = BoundType.UPPERBOUND
            elif best_score >= beta:
                flag = BoundType.LOWERBOUND
            else:
                flag = BoundType.EXACT
            self._tt.store(
                zobrist_key, remaining_depth, best_score, flag, best_move, ply=ply
            )

        return best_score

    def _quiescence(
        self,
        board: ChessBoard,
        alpha: int,
        beta: int,
        ply: int,
        q_depth: int,
    ) -> int:
        """Extend search over captures to avoid horizon-effect blunders."""
        self.nodes_searched += 1
        self._check_timeout()

        if ChessRules.is_checkmate(board):
            return -(MATE_SCORE - ply)
        if ChessRules.is_draw(board):
            return 0

        stand_pat = self._evaluator.evaluate_for_side(board)
        if q_depth >= _MAX_QUIESCENCE_DEPTH:
            return stand_pat

        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat

        captures = MoveGenerator.get_captures(board)
        if self._move_orderer is not None and captures:
            captures = self._move_orderer.order_moves(board, captures, ply=ply)

        total_captures = len(captures)
        for idx, move in enumerate(captures):
            board.make_move(move)
            score = -self._quiescence(board, -beta, -alpha, ply + 1, q_depth + 1)
            board.undo_move()

            if score >= beta:
                self.pruned_branches += total_captures - idx - 1
                return beta
            if score > alpha:
                alpha = score

        return alpha
