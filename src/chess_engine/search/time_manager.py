"""Time allocation and search-budget management."""

from __future__ import annotations

import chess


class TimeManager:
    """Computes safe per-move search time budgets from clock parameters."""

    @staticmethod
    def allocate_time(
        turn: chess.Color,
        wtime_ms: int | None = None,
        btime_ms: int | None = None,
        winc_ms: int = 0,
        binc_ms: int = 0,
        movestogo: int | None = None,
        movetime_ms: int | None = None,
    ) -> float | None:
        """Return allocated search time in seconds, or ``None`` if unconstrained."""
        if movetime_ms is not None:
            return max(0.05, movetime_ms / 1000.0)

        remaining_ms = wtime_ms if turn == chess.WHITE else btime_ms
        if remaining_ms is None:
            return None

        inc_ms = winc_ms if turn == chess.WHITE else binc_ms
        moves = movestogo if (movestogo is not None and movestogo > 0) else 25

        # Allocate a fraction of remaining time plus half increment, with a safety reserve
        budget_ms = (remaining_ms / moves) + 0.5 * inc_ms
        max_safe_ms = max(50.0, remaining_ms * 0.4)
        allocated_ms = min(budget_ms, max_safe_ms)
        return max(0.05, allocated_ms / 1000.0)
