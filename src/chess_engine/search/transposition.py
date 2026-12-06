"""Zobrist-keyed Transposition Table for caching searched positions."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import chess

from chess_engine.search.config import MATE_SCORE

_MATE_THRESHOLD = MATE_SCORE - 1_000


class BoundType(str, Enum):
    """Indicates whether a stored score is exact or a search bound."""

    EXACT = "exact"
    LOWERBOUND = "lowerbound"
    UPPERBOUND = "upperbound"


@dataclass(slots=True)
class TTEntry:
    """Single entry in the Transposition Table."""

    key: int
    depth: int
    score: int
    flag: BoundType
    best_move: chess.Move | None


class TranspositionTable:
    """Bounded hash table keyed by 64-bit Zobrist position hashes.

    Handles mate-score ply normalization so mate distances remain accurate
    regardless of the ply at which a position is probed.
    """

    def __init__(self, max_size: int = 100_000) -> None:
        if max_size < 1:
            raise ValueError(f"max_size must be >= 1, got {max_size}")
        self._max_size = max_size
        self._table: dict[int, TTEntry] = {}
        self.hits: int = 0

    def clear(self) -> None:
        """Clear all stored entries and reset hit counter."""
        self._table.clear()
        self.hits = 0

    def __len__(self) -> int:
        return len(self._table)

    def store(
        self,
        key: int,
        depth: int,
        score: int,
        flag: BoundType,
        best_move: chess.Move | None,
        ply: int = 0,
    ) -> None:
        """Store or replace a transposition entry using depth-preferred replacement."""
        existing = self._table.get(key)
        if existing is not None and existing.depth > depth and existing.flag == BoundType.EXACT:
            return

        if existing is None and len(self._table) >= self._max_size:
            # Evict the oldest inserted entry (Python 3.7+ dict preserves insertion order).
            oldest_key = next(iter(self._table))
            del self._table[oldest_key]

        normalized_score = self._to_tt_score(score, ply)
        self._table[key] = TTEntry(
            key=key,
            depth=depth,
            score=normalized_score,
            flag=flag,
            best_move=best_move,
        )

    def probe_move(self, key: int) -> chess.Move | None:
        """Return only the cached best move for move ordering, if present."""
        entry = self._table.get(key)
        return entry.best_move if entry is not None else None

    def probe(
        self,
        key: int,
        depth: int,
        alpha: int,
        beta: int,
        ply: int = 0,
    ) -> tuple[bool, int, chess.Move | None]:
        """Probe the table for a usable score or best-move hint.

        Returns:
            Tuple ``(cutoff_hit, score, best_move)``. When ``cutoff_hit`` is True,
            ``score`` can be returned immediately without searching the node.
        """
        entry = self._table.get(key)
        if entry is None:
            return False, 0, None

        if entry.depth >= depth:
            score = self._from_tt_score(entry.score, ply)
            if entry.flag == BoundType.EXACT:
                self.hits += 1
                return True, score, entry.best_move
            if entry.flag == BoundType.LOWERBOUND and score >= beta:
                self.hits += 1
                return True, score, entry.best_move
            if entry.flag == BoundType.UPPERBOUND and score <= alpha:
                self.hits += 1
                return True, score, entry.best_move

        return False, 0, entry.best_move

    @staticmethod
    def _to_tt_score(score: int, ply: int) -> int:
        if score > _MATE_THRESHOLD:
            return score + ply
        if score < -_MATE_THRESHOLD:
            return score - ply
        return score

    @staticmethod
    def _from_tt_score(score: int, ply: int) -> int:
        if score > _MATE_THRESHOLD:
            return score - ply
        if score < -_MATE_THRESHOLD:
            return score + ply
        return score
