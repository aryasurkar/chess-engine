"""Unit and tactical tests for pure Minimax search."""

import chess
import pytest

from chess_engine.core import ChessBoard
from chess_engine.search import MATE_SCORE, SearchConfig, SearchManager, find_best_move


class TestMinimaxSearch:
    def test_captures_undefended_queen(self) -> None:
        # White Rook on e1 can capture undefended Black Queen on e5
        fen = "4k3/8/8/4q3/8/8/8/4R1K1 w - - 0 1"
        board = ChessBoard(fen)
        result = find_best_move(board, depth=2)

        assert result.best_move == chess.Move.from_uci("e1e5")
        assert result.score == 500  # Rook (500) vs 0 after capturing Queen
        assert result.nodes_searched > 0
        assert result.depth == 2
        assert result.duration_seconds >= 0.0
        assert result.nodes_per_second > 0.0

    def test_avoids_poisoned_capture_trap(self) -> None:
        # White Queen (900) vs Black Rook (500) + Pawn (100) = +300 balance.
        # Capturing d5 loses Queen for Rook -> -100 after Black plays cxd5.
        # At depth 2, Minimax must avoid d1d5 and preserve >= +300.
        fen = "4k3/8/2p5/3r4/8/8/8/3Q2K1 w - - 0 1"
        board = ChessBoard(fen)
        result = find_best_move(board, depth=2)

        assert result.best_move is not None
        assert result.best_move != chess.Move.from_uci("d1d5")
        assert result.score >= 300

    def test_forced_mate_in_one_white_and_black(self) -> None:
        # White to move: Back-rank mate with Re8#
        white_mate_fen = "6k1/5ppp/8/8/8/8/8/4R1K1 w - - 0 1"
        result_w = find_best_move(ChessBoard(white_mate_fen), depth=2)
        assert result_w.best_move == chess.Move.from_uci("e1e8")
        assert result_w.score == MATE_SCORE - 1

        # Black to move: Back-rank mate with Re1#
        black_mate_fen = "4r1k1/8/8/8/8/8/5PPP/6K1 b - - 0 1"
        result_b = find_best_move(ChessBoard(black_mate_fen), depth=2)
        assert result_b.best_move == chess.Move.from_uci("e8e1")
        assert result_b.score == -(MATE_SCORE - 1)

    def test_prefers_faster_checkmate(self) -> None:
        # White has Qa8# (mate in 1) and also moves leading to mate in 2.
        # At depth 3, distance-sensitive mate scoring must choose mate in 1 (MATE_SCORE - 1)
        # over mate in 2 (MATE_SCORE - 3).
        fen = "7k/8/6K1/8/8/8/Q7/8 w - - 0 1"
        board = ChessBoard(fen)
        result = find_best_move(board, depth=3)

        assert result.score == MATE_SCORE - 1
        assert result.best_move == chess.Move.from_uci("a2a8")

    def test_forced_mate_in_two(self) -> None:
        # Morphy's mate-in-2: 1. Ra6! (threatening 2. Rxa7#; if 1...bxa6 2. b7#)
        fen = "kbK5/pp6/1P6/8/8/8/8/R7 w - - 0 1"
        board = ChessBoard(fen)
        result = find_best_move(board, depth=3)
        assert result.best_move == chess.Move.from_uci("a1a6")
        assert result.score == MATE_SCORE - 3

    def test_terminal_stalemate_returns_none_and_zero(self) -> None:
        fen = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
        board = ChessBoard(fen)
        result = find_best_move(board, depth=2)
        assert result.best_move is None
        assert result.score == 0

    def test_determinism_and_board_immutability(self) -> None:
        board = ChessBoard()
        fen_before = board.to_fen()
        r1 = find_best_move(board, depth=2)
        r2 = find_best_move(board, depth=2)

        assert board.to_fen() == fen_before
        assert r1.best_move == r2.best_move
        assert r1.score == r2.score
        assert r1.nodes_searched == r2.nodes_searched

    def test_invalid_depth_raises(self) -> None:
        with pytest.raises(ValueError):
            SearchConfig(depth=0)
        with pytest.raises(ValueError):
            SearchManager().find_best_move(ChessBoard(), depth=0)
