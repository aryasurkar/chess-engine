"""Demonstration scenarios showcasing engine capabilities across 6 chess situations."""

from __future__ import annotations

from chess_engine.core import ChessBoard
from chess_engine.engine import ChessEngine
from config.settings import DIFFICULTY_PRESETS, Difficulty


def run_demos() -> None:
    scenarios: list[tuple[str, str, Difficulty]] = [
        (
            "1. Basic Material Advantage (Capture undefended Queen)",
            "4k3/8/8/4q3/8/8/8/4R1K1 w - - 0 1",
            Difficulty.MEDIUM,
        ),
        (
            "2. Tactical Capture (Knight Fork Nf6+ wins Queen)",
            "6k1/3q4/8/8/4N3/8/8/6K1 w - - 0 1",
            Difficulty.MEDIUM,
        ),
        (
            "3. Checkmate Detection (Morphy Mate-in-2: 1. Ra6!)",
            "kbK5/pp6/1P6/8/8/8/8/R7 w - - 0 1",
            Difficulty.MEDIUM,
        ),
        (
            "4. Defensive Move (Avoid poisoned Rook capture)",
            "4k3/8/2p5/3r4/8/8/8/3Q2K1 w - - 0 1",
            Difficulty.MEDIUM,
        ),
        (
            "5. Endgame Position (Advance passed pawn)",
            "8/8/8/4P3/8/4K3/8/6k1 w - - 0 40",
            Difficulty.MEDIUM,
        ),
    ]

    print("=== Chess Engine Demonstration Scenarios ===")
    for title, fen, diff in scenarios:
        preset = DIFFICULTY_PRESETS[diff]
        engine = ChessEngine(config=preset.search_config, use_opening_book=False)
        res = engine.select_move(ChessBoard(fen))
        pv = " ".join(m.uci() for m in res.pv)
        print(
            f"\n{title}\n"
            f"  Best Move: {res.best_move.uci() if res.best_move else 'None'} | "
            f"Score: {res.score} cp | Depth: {res.depth} | Nodes: {res.nodes_searched:,} | "
            f"Time: {res.duration_seconds:.3f}s | PV: {pv}"
        )

    # 6. Difficulty comparison on Knight Fork
    fork_fen = "6k1/3q4/8/8/4N3/8/8/6K1 w - - 0 1"
    print("\n6. Difficulty Comparison (Knight Fork Position)")
    for diff in (Difficulty.BEGINNER, Difficulty.EASY, Difficulty.HARD):
        preset = DIFFICULTY_PRESETS[diff]
        engine = ChessEngine(config=preset.search_config, use_opening_book=False)
        res = engine.select_move(ChessBoard(fork_fen))
        print(
            f"  {diff.value:<10} -> Move: {res.best_move.uci() if res.best_move else 'None'}, "
            f"Depth: {res.depth}, Score: {res.score} cp, Nodes: {res.nodes_searched:,}"
        )


if __name__ == "__main__":
    run_demos()
