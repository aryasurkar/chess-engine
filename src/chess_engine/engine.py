"""High-level ChessEngine facade combining search, evaluation, and opening book."""

from __future__ import annotations

import threading

from chess_engine.core.board import ChessBoard
from chess_engine.evaluation.evaluator import AdvancedEvaluator, PositionEvaluator
from chess_engine.search.config import SearchConfig
from chess_engine.search.manager import SearchManager
from chess_engine.search.opening_book import OpeningBook
from chess_engine.search.stats import SearchResult


class ChessEngine:
    """Unified interface for AI move selection and position analysis."""

    def __init__(
        self,
        config: SearchConfig | None = None,
        evaluator: PositionEvaluator | None = None,
        opening_book: OpeningBook | None = None,
        use_opening_book: bool = True,
    ) -> None:
        self._config = config or SearchConfig(depth=3, time_limit_seconds=2.0)
        self._evaluator = evaluator or AdvancedEvaluator()
        self._manager = SearchManager(evaluator=self._evaluator, config=self._config)
        self.opening_book = opening_book if opening_book is not None else OpeningBook()
        self.use_opening_book = use_opening_book

    @property
    def config(self) -> SearchConfig:
        """Return the active search configuration."""
        return self._config

    def set_config(
        self, config: SearchConfig, use_opening_book: bool | None = None
    ) -> None:
        """Update search configuration and reset manager."""
        self._config = config
        self._manager = SearchManager(evaluator=self._evaluator, config=self._config)
        if use_opening_book is not None:
            self.use_opening_book = use_opening_book

    def clear_cache(self) -> None:
        """Clear the engine's transposition table."""
        self._manager.clear_cache()

    def evaluate_position(self, board: ChessBoard) -> dict[str, int]:
        """Return a component-by-component evaluation breakdown for ``board``."""
        if isinstance(self._evaluator, AdvancedEvaluator):
            return self._evaluator.explain(board)
        return {"total": self._evaluator.evaluate(board)}

    def select_move(
        self,
        board: ChessBoard,
        depth: int | None = None,
        time_limit_seconds: float | None = None,
        stop_event: threading.Event | None = None,
    ) -> SearchResult:
        """Select the best move, consulting the optional opening book first."""
        if self.use_opening_book and self.opening_book is not None:
            book_move = self.opening_book.select_move(board)
            if book_move is not None:
                score = self._evaluator.evaluate(board)
                return SearchResult(
                    best_move=book_move,
                    score=score,
                    nodes_searched=0,
                    depth=0,
                    duration_seconds=0.0,
                    pv=[book_move],
                    from_book=True,
                )

        return self._manager.find_best_move(
            board,
            depth=depth if depth is not None else self._config.depth,
            time_limit_seconds=(
                time_limit_seconds
                if time_limit_seconds is not None
                else self._config.time_limit_seconds
            ),
            stop_event=stop_event,
        )

    def analyze(
        self,
        board: ChessBoard,
        depth: int | None = None,
        time_limit_seconds: float | None = None,
        stop_event: threading.Event | None = None,
    ) -> SearchResult:
        """Run full AI search (bypassing opening book) to produce engine analysis."""
        return self._manager.find_best_move(
            board,
            depth=depth if depth is not None else self._config.depth,
            time_limit_seconds=(
                time_limit_seconds
                if time_limit_seconds is not None
                else self._config.time_limit_seconds
            ),
            stop_event=stop_event,
        )
