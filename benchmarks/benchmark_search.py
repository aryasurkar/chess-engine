"""Comprehensive benchmark script for Phase 4 & Phase 8 performance evaluation."""

from __future__ import annotations

import platform
import sys
import tracemalloc
from dataclasses import dataclass

from chess_engine.core import ChessBoard
from chess_engine.search import SearchConfig, SearchManager


@dataclass(frozen=True)
class BenchmarkCase:
    name: str
    fen: str | None
    depth: int


TEST_POSITIONS: list[BenchmarkCase] = [
    BenchmarkCase(
        name="Opening (Italian setup)",
        fen="r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
        depth=3,
    ),
    BenchmarkCase(
        name="Tactical Middlegame",
        fen="r2q1rk1/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2Q1RK1 w - - 0 8",
        depth=3,
    ),
]

CONFIGURATIONS: list[tuple[str, SearchConfig]] = [
    (
        "A. Minimax",
        SearchConfig(
            use_alpha_beta=False,
            use_iterative_deepening=False,
            use_move_ordering=False,
            use_transposition_table=False,
            use_quiescence=False,
            use_pvs=False,
        ),
    ),
    (
        "B. Alpha-Beta",
        SearchConfig(
            use_alpha_beta=True,
            use_iterative_deepening=False,
            use_move_ordering=False,
            use_transposition_table=False,
            use_quiescence=False,
            use_pvs=False,
        ),
    ),
    (
        "C. Alpha-Beta + Move Ordering",
        SearchConfig(
            use_alpha_beta=True,
            use_iterative_deepening=False,
            use_move_ordering=True,
            use_transposition_table=False,
            use_quiescence=False,
            use_pvs=False,
            use_killers=False,
            use_history=False,
        ),
    ),
    (
        "D. Iterative Deepening + TT",
        SearchConfig(
            use_alpha_beta=True,
            use_iterative_deepening=True,
            use_move_ordering=True,
            use_transposition_table=True,
            use_quiescence=False,
            use_pvs=False,
            use_killers=False,
            use_history=False,
        ),
    ),
    (
        "E. Fully Optimized (ID+TT+Order+K/H+PVS+Q)",
        SearchConfig(
            use_alpha_beta=True,
            use_iterative_deepening=True,
            use_move_ordering=True,
            use_transposition_table=True,
            use_quiescence=True,
            use_pvs=True,
            use_killers=True,
            use_history=True,
        ),
    ),
]


def run_benchmarks() -> None:
    print(f"Environment: Python {sys.version.split()[0]} on {platform.platform()}")
    print(f"Processor:   {platform.processor()}")

    for case in TEST_POSITIONS:
        print(f"\n=== {case.name} (Depth {case.depth}) ===")
        print(
            f"{'Configuration':<44} {'Depth':>5} {'Nodes':>10} "
            f"{'NPS':>10} {'Time (s)':>10} {'Peak KB':>9} {'Move':>8} {'Score':>7}"
        )
        print("-" * 110)
        board = ChessBoard(case.fen)
        for label, cfg in CONFIGURATIONS:
            manager = SearchManager(config=cfg)
            tracemalloc.start()
            res = manager.find_best_move(board, depth=case.depth)
            _, peak_bytes = tracemalloc.get_traced_memory()
            tracemalloc.stop()

            move_str = res.best_move.uci() if res.best_move else "None"
            print(
                f"{label:<44} {res.depth:>5} {res.nodes_searched:>10,} "
                f"{res.nodes_per_second:>10,.0f} {res.duration_seconds:>10.4f} "
                f"{peak_bytes / 1024:>9.1f} {move_str:>8} {res.score:>7}"
            )

    # Max completed depth under 1.0s budget for Config E
    print("\n=== Max Completed Depth Under 1.0s Budget (Config E) ===")
    for case in TEST_POSITIONS:
        board = ChessBoard(case.fen)
        manager = SearchManager(config=CONFIGURATIONS[-1][1])
        res = manager.find_best_move(board, depth=10, time_limit_seconds=1.0)
        print(
            f"{case.name:<28} -> Completed Depth: {res.depth}, "
            f"Nodes: {res.nodes_searched:,}, Time: {res.duration_seconds:.3f}s, "
            f"Best: {res.best_move.uci() if res.best_move else 'None'}"
        )


if __name__ == "__main__":
    run_benchmarks()
