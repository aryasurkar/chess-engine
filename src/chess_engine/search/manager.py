"""Search orchestration and public move-selection entry points."""

from __future__ import annotations

import threading
import time

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.evaluation.evaluator import PositionEvaluator
from chess_engine.search.alphabeta import AlphaBetaSearch
from chess_engine.search.config import SearchConfig
from chess_engine.search.iterative import IterativeDeepeningSearch
from chess_engine.search.minimax import MinimaxSearch
from chess_engine.search.move_ordering import MoveOrderer
from chess_engine.search.stats import SearchResult
from chess_engine.search.transposition import TranspositionTable


class SearchManager:
    """Coordinates position evaluation, search strategy, and timing telemetry."""

    def __init__(
        self,
        evaluator: PositionEvaluator | None = None,
        config: SearchConfig | None = None,
    ) -> None:
        self._evaluator = evaluator or PositionEvaluator()
        self._config = config or SearchConfig()
        self._tt = (
            TranspositionTable(max_size=self._config.tt_size)
            if self._config.use_transposition_table
            else None
        )

    def clear_cache(self) -> None:
        """Clear the transposition table if enabled."""
        if self._tt is not None:
            self._tt.clear()

    def find_best_move(
        self,
        board: ChessBoard,
        depth: int | None = None,
        time_limit_seconds: float | None = None,
        stop_event: threading.Event | None = None,
    ) -> SearchResult:
        """Search ``board`` and return the best move with search metrics."""
        target_depth = depth if depth is not None else self._config.depth
        if target_depth < 1:
            raise ValueError(f"Search depth must be >= 1, got {target_depth}")

        limit = (
            time_limit_seconds
            if time_limit_seconds is not None
            else self._config.time_limit_seconds
        )

        start = time.perf_counter()

        if not self._config.use_alpha_beta:
            minimax = MinimaxSearch(self._evaluator)
            best_move, score = minimax.search(board, target_depth)
            duration = time.perf_counter() - start
            return SearchResult(
                best_move=best_move,
                score=score,
                nodes_searched=minimax.nodes_searched,
                depth=target_depth,
                duration_seconds=duration,
            )

        orderer = (
            MoveOrderer(
                use_killers=self._config.use_killers,
                use_history=self._config.use_history,
                use_checks=self._config.use_checks,
            )
            if self._config.use_move_ordering
            else None
        )
        if self._tt is not None:
            self._tt.hits = 0

        ab = AlphaBetaSearch(
            evaluator=self._evaluator,
            move_orderer=orderer,
            transposition_table=self._tt,
            use_quiescence=self._config.use_quiescence,
            use_pvs=self._config.use_pvs,
        )

        if self._config.use_iterative_deepening:
            id_search = IterativeDeepeningSearch(ab)
            best_move, score = id_search.search(
                board,
                max_depth=target_depth,
                time_limit_seconds=limit,
                stop_event=stop_event,
            )
            nodes = id_search.nodes_searched
            pruned = id_search.pruned_branches
            completed_depth = id_search.completed_depth
        else:
            best_move, score = ab.search(
                board, depth=target_depth, stop_event=stop_event
            )
            nodes = ab.nodes_searched
            pruned = ab.pruned_branches
            completed_depth = target_depth

        duration = time.perf_counter() - start
        tt_hits = self._tt.hits if self._tt is not None else 0
        pv = self._extract_pv(board, best_move, max_len=max(1, completed_depth))

        return SearchResult(
            best_move=best_move,
            score=score,
            nodes_searched=nodes,
            depth=completed_depth,
            duration_seconds=duration,
            pruned_branches=pruned,
            tt_hits=tt_hits,
            pv=pv,
        )

    def _extract_pv(
        self,
        board: ChessBoard,
        first_move: chess.Move | None,
        max_len: int,
    ) -> list[chess.Move]:
        if first_move is None:
            return []
        if self._tt is None:
            return [first_move]

        pv: list[chess.Move] = []
        probe_board = board.copy()
        seen_hashes: set[int] = set()
        move: chess.Move | None = first_move

        while move is not None and len(pv) < max_len:
            if move not in probe_board.raw_board.legal_moves:
                break
            pv.append(move)
            probe_board.make_move(move)
            h = probe_board.zobrist_hash
            if h in seen_hashes:
                break
            seen_hashes.add(h)
            move = self._tt.probe_move(h)

        return pv


def find_best_move(
    board: ChessBoard,
    depth: int = 3,
    config: SearchConfig | None = None,
) -> SearchResult:
    """Convenience function to find the best move for ``board`` at ``depth`` plies."""
    cfg = config or SearchConfig(depth=depth)
    manager = SearchManager(config=cfg)
    return manager.find_best_move(board, depth=depth)
