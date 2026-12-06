"""Iterative Deepening search with time-budget support."""

from __future__ import annotations

import threading
import time

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.search.alphabeta import AlphaBetaSearch, SearchTimeout


class IterativeDeepeningSearch:
    """Runs Alpha-Beta sequentially from depth 1 up to ``max_depth``.

    Preserves the best move and score from the last completed iteration if a
    time limit is reached mid-search.
    """

    def __init__(self, alpha_beta: AlphaBetaSearch) -> None:
        self._alpha_beta = alpha_beta
        self.nodes_searched: int = 0
        self.pruned_branches: int = 0
        self.completed_depth: int = 0

    def search(
        self,
        board: ChessBoard,
        max_depth: int,
        time_limit_seconds: float | None = None,
        stop_event: threading.Event | None = None,
    ) -> tuple[chess.Move | None, int]:
        """Search sequentially up to ``max_depth`` or ``time_limit_seconds``."""
        if max_depth < 1:
            raise ValueError(f"max_depth must be >= 1, got {max_depth}")

        self.nodes_searched = 0
        self.pruned_branches = 0
        self.completed_depth = 0
        self._alpha_beta.nodes_searched = 0
        self._alpha_beta.pruned_branches = 0

        start = time.perf_counter()
        deadline = (
            start + time_limit_seconds if time_limit_seconds is not None else None
        )

        best_move: chess.Move | None = None
        best_score: int = 0

        for depth in range(1, max_depth + 1):
            if depth > 1 and stop_event is not None and stop_event.is_set():
                break
            # Always let depth 1 finish so a legal move is guaranteed.
            iter_deadline = None if depth == 1 else deadline
            iter_stop = None if depth == 1 else stop_event
            try:
                move, score = self._alpha_beta.search(
                    board,
                    depth,
                    deadline=iter_deadline,
                    reset_stats=False,
                    stop_event=iter_stop,
                )
                best_move = move
                best_score = score
                self.completed_depth = depth
            except SearchTimeout:
                break

            if deadline is not None and time.perf_counter() >= deadline:
                break

        self.nodes_searched = self._alpha_beta.nodes_searched
        self.pruned_branches = self._alpha_beta.pruned_branches
        return best_move, best_score
