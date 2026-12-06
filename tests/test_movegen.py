"""Unit tests for MoveGenerator legal move generation and classification."""

import chess
import pytest

from chess_engine.core import ChessBoard, MoveGenerator


class TestMoveGenerator:
    def test_starting_position_legal_move_count(self) -> None:
        board = ChessBoard()
        moves = MoveGenerator.get_legal_moves(board)
        assert len(moves) == 20  # 16 pawn moves + 4 knight moves

        e2_moves = MoveGenerator.get_legal_moves_from(board, chess.E2)
        assert {m.uci() for m in e2_moves} == {"e2e3", "e2e4"}

    def test_reject_illegal_moves(self) -> None:
        board = ChessBoard()
        assert MoveGenerator.is_legal_move(board, "e2e4")
        assert MoveGenerator.is_legal_move(board, "Nf3")
        assert not MoveGenerator.is_legal_move(board, "e2e5")
        assert not MoveGenerator.is_legal_move(board, "invalid")

        with pytest.raises(ValueError):
            MoveGenerator.parse_move(board, "e1e2")

    def test_captures_and_en_passant_classification(self) -> None:
        board = ChessBoard()
        for move in ("e2e4", "a7a6", "e4e5", "d7d5"):
            board.make_move(move)

        captures = MoveGenerator.get_captures(board)
        ep_move = chess.Move.from_uci("e5d6")
        assert ep_move in captures
        assert MoveGenerator.is_capture(board, ep_move)
        assert MoveGenerator.is_en_passant(board, ep_move)

    def test_castling_promotion_and_check_classification(self) -> None:
        fen = "r3kb1r/4P3/8/8/8/8/8/R3K2R w KQkq - 0 1"
        board = ChessBoard(fen)

        castle_k = chess.Move.from_uci("e1g1")
        assert MoveGenerator.is_castling(board, castle_k)

        promo_q = chess.Move.from_uci("e7e8q")
        assert MoveGenerator.is_promotion(promo_q)
        assert not MoveGenerator.is_promotion(castle_k)

        # Move e7f8q captures the bishop on f8 and gives check to the black king on e8.
        promo_check = chess.Move.from_uci("e7f8q")
        assert MoveGenerator.is_capture(board, promo_check)
        assert MoveGenerator.is_promotion(promo_check)
        assert MoveGenerator.gives_check(board, promo_check)
        assert promo_check in MoveGenerator.get_checking_moves(board)
