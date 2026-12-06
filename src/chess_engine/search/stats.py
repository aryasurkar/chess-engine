"""Search result and performance telemetry structures."""

from __future__ import annotations

from dataclasses import dataclass, field

import chess


@dataclass
class SearchResult:
    """Contains the outcome and telemetry of a completed search.

    Attributes:
        best_move: Selected optimal legal move, or ``None`` if no legal moves exist.
        score: Evaluation score in centipawns from White's perspective.
        nodes_searched: Total game-tree nodes visited during the search.
        depth: Completed search depth in plies.
        duration_seconds: Wall-clock duration of the search in seconds.
        pruned_branches: Number of branches pruned via Alpha-Beta cutoffs.
        tt_hits: Number of Transposition Table cutoffs/hits used.
    """

    best_move: chess.Move | None
    score: int
    nodes_searched: int
    depth: int
    duration_seconds: float
    pruned_branches: int = 0
    tt_hits: int = 0
    pv: list[chess.Move] = field(default_factory=list)
    from_book: bool = False

    @property
    def nodes_per_second(self) -> float:
        """Return search throughput in nodes per second."""
        if self.duration_seconds <= 0.0:
            return 0.0
        return self.nodes_searched / self.duration_seconds
