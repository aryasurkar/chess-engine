"""Search configuration and scoring constants."""

from __future__ import annotations

from dataclasses import dataclass

# Base score assigned to checkmate; ply distance is subtracted so faster
# checkmates always score higher than slower ones.
MATE_SCORE: int = 100_000


@dataclass(frozen=True)
class SearchConfig:
    """Configuration parameters for game-tree search."""

    depth: int = 3
    use_alpha_beta: bool = True
    use_iterative_deepening: bool = True
    use_move_ordering: bool = True
    use_transposition_table: bool = True
    use_quiescence: bool = True
    use_pvs: bool = True
    use_killers: bool = True
    use_history: bool = True
    use_checks: bool = True
    time_limit_seconds: float | None = None
    tt_size: int = 100_000

    def __post_init__(self) -> None:
        if self.depth < 1:
            raise ValueError(f"Search depth must be >= 1, got {self.depth}")
        if self.time_limit_seconds is not None and self.time_limit_seconds <= 0:
            raise ValueError(
                f"time_limit_seconds must be > 0, got {self.time_limit_seconds}"
            )
