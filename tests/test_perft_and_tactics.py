"""Perft validation, tactical puzzle tests, and cache/memory bound checks."""

from __future__ import annotations

import chess
import pytest

from chess_engine.core import ChessBoard, MoveGenerator
from chess_engine.engine import ChessEngine
from chess_engine.search import BoundType, SearchConfig, TranspositionTable


def _perft(board: ChessBoard, depth: int) -> int:
    if depth == 0:
        return 1
    moves = MoveGenerator.get_legal_moves(board)
    if depth == 1:
        return len(moves)
    total = 0
    for move in moves:
        board.make_move(move)
        total += _perft(board, depth - 1)
        board.undo_move()
    return total


class TestPerftValidation:
    @pytest.mark.parametrize(
        "depth,expected",
        [(1, 20), (2, 400), (3, 8902)],
    )
    def test_starting_position_perft(self, depth: int, expected: int) -> None:
        assert _perft(ChessBoard(), depth) == expected

    @pytest.mark.parametrize(
        "depth,expected",
        [(1, 48), (2, 2039)],
    )
    def test_kiwipete_perft(self, depth: int, expected: int) -> None:
        fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
        assert _perft(ChessBoard(fen), depth) == expected

    @pytest.mark.parametrize(
        "depth,expected",
        [(1, 14), (2, 191), (3, 2812)],
    )
    def test_position_3_perft(self, depth: int, expected: int) -> None:
        fen = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
        assert _perft(ChessBoard(fen), depth) == expected


class TestTacticalPositionsAndStability:
    def test_knight_fork_wins_queen(self) -> None:
        # White Knight on e4 can fork Black King on g8 and Black Queen on d7 via Nf6+
        fen = "6k1/3q4/8/8/4N3/8/8/6K1 w - - 0 1"
        board = ChessBoard(fen)
        engine = ChessEngine(
            config=SearchConfig(depth=3),
            use_opening_book=False,
        )
        res = engine.select_move(board)
        assert res.best_move == chess.Move.from_uci("e4f6")

    def test_transposition_table_respects_max_size(self) -> None:
        tt = TranspositionTable(max_size=50)
        for i in range(500):
            tt.store(
                key=i,
                depth=1,
                score=i,
                flag=BoundType.EXACT,
                best_move=None,
            )
        assert len(tt) <= 50
