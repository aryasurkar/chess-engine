"""Unit tests for material and position evaluation."""

import chess

from chess_engine.core import ChessBoard
from chess_engine.evaluation import PIECE_VALUES, PositionEvaluator, calculate_material


class TestMaterialEvaluation:
    def test_starting_position_material_is_equal(self) -> None:
        board = ChessBoard()
        white, black, balance = calculate_material(board)
        assert white == 4000
        assert black == 4000
        assert balance == 0

    def test_piece_values_match_specification(self) -> None:
        assert PIECE_VALUES[chess.PAWN] == 100
        assert PIECE_VALUES[chess.KNIGHT] == 320
        assert PIECE_VALUES[chess.BISHOP] == 330
        assert PIECE_VALUES[chess.ROOK] == 500
        assert PIECE_VALUES[chess.QUEEN] == 900
        assert PIECE_VALUES[chess.KING] == 0

    def test_material_advantage_white_and_black(self) -> None:
        # White has an extra Queen (900)
        white_up_fen = "4k3/8/8/8/8/8/8/3QK3 w - - 0 1"
        board = ChessBoard(white_up_fen)
        white, black, balance = calculate_material(board)
        assert white == 900
        assert black == 0
        assert balance == 900

        # Black has an extra Knight (320) and Pawn (100) = 420
        black_up_fen = "4k3/p7/4n3/8/8/8/8/4K3 b - - 0 1"
        board_black = ChessBoard(black_up_fen)
        evaluator = PositionEvaluator()
        assert evaluator.evaluate(board_black) == -420
        assert evaluator.evaluate_for_side(board_black) == 420
