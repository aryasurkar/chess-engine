"""Unit tests for ChessBoard state management and ChessRules."""

import chess
import pytest

from chess_engine.core import ChessBoard, ChessRules, GameStatus
from chess_engine.core.board import STARTING_FEN


class TestBoardStateManagement:
    def test_initial_position_and_reset(self) -> None:
        board = ChessBoard()
        assert board.to_fen() == STARTING_FEN
        assert board.turn == chess.WHITE
        assert board.fullmove_number == 1
        assert board.halfmove_clock == 0
        assert not board.can_undo
        assert not board.can_redo

        board.make_move("e2e4")
        assert board.to_fen() != STARTING_FEN
        assert board.can_undo

        board.reset()
        assert board.to_fen() == STARTING_FEN
        assert not board.can_undo
        assert not board.can_redo

    def test_load_fen_valid_and_invalid(self) -> None:
        custom_fen = "rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 2"
        board = ChessBoard(custom_fen)
        assert board.to_fen() == custom_fen
        assert board.turn == chess.WHITE

        with pytest.raises(ValueError):
            ChessBoard("not-a-valid-fen")

        # Illegal position: no kings
        with pytest.raises(ValueError):
            board.load_fen("8/8/8/8/8/8/8/8 w - - 0 1")

    def test_make_undo_redo_consistency(self) -> None:
        board = ChessBoard()
        initial_fen = board.to_fen()
        initial_hash = board.zobrist_hash

        m1 = board.make_move("e2e4")
        fen_after_e4 = board.to_fen()
        m2 = board.make_move("c5")  # SAN input
        fen_after_c5 = board.to_fen()

        assert board.move_history == [m1, m2]
        assert board.get_san_history() == ["e4", "c5"]

        undone2 = board.undo_move()
        assert undone2 == m2
        assert board.to_fen() == fen_after_e4
        assert board.can_redo

        undone1 = board.undo_move()
        assert undone1 == m1
        assert board.to_fen() == initial_fen
        assert board.zobrist_hash == initial_hash
        assert not board.can_undo

        assert board.redo_move() == m1
        assert board.to_fen() == fen_after_e4
        assert board.redo_move() == m2
        assert board.to_fen() == fen_after_c5
        assert not board.can_redo

        # New move clears redo stack
        board.undo_move()
        assert board.can_redo
        board.make_move("e7e5")
        assert not board.can_redo

    def test_undo_redo_empty_raises(self) -> None:
        board = ChessBoard()
        with pytest.raises(ValueError):
            board.undo_move()
        with pytest.raises(ValueError):
            board.redo_move()

    def test_pgn_export_and_import_roundtrip(self) -> None:
        board = ChessBoard()
        for move in ("e4", "e5", "Nf3", "Nc6", "Bb5"):
            board.make_move(move)

        pgn = board.to_pgn(white="Alice", black="Bob", event="Test Match")
        assert '[White "Alice"]' in pgn
        assert '[Black "Bob"]' in pgn
        assert "1. e4 e5 2. Nf3 Nc6 3. Bb5" in pgn

        restored = ChessBoard.from_pgn(pgn)
        assert restored.to_fen() == board.to_fen()
        assert restored.get_san_history() == board.get_san_history()

    def test_copy_isolation(self) -> None:
        board = ChessBoard()
        board.make_move("d2d4")
        clone = board.copy()
        clone.make_move("d7d5")
        assert len(board.move_history) == 1
        assert len(clone.move_history) == 2


class TestChessRules:
    def test_castling_both_sides_and_rights_loss(self) -> None:
        # Position where both kingside and queenside castling are legal for White
        fen = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
        board = ChessBoard(fen)

        # Kingside castling
        kingside = board.copy()
        kingside.make_move("e1g1")
        assert kingside.piece_at(chess.G1) == chess.Piece(chess.KING, chess.WHITE)
        assert kingside.piece_at(chess.F1) == chess.Piece(chess.ROOK, chess.WHITE)

        # Queenside castling
        queenside = board.copy()
        queenside.make_move("e1c1")
        assert queenside.piece_at(chess.C1) == chess.Piece(chess.KING, chess.WHITE)
        assert queenside.piece_at(chess.D1) == chess.Piece(chess.ROOK, chess.WHITE)

        # Moving king loses all castling rights for White
        board.make_move("e1e2")
        board.make_move("e8e7")
        with pytest.raises(ValueError):
            board.make_move("e2g1")

    def test_castling_through_check_is_illegal(self) -> None:
        # Black rook on f8 attacks f1, blocking White kingside castling
        fen = "4kr2/8/8/8/8/8/8/R3K2R w KQ - 0 1"
        board = ChessBoard(fen)
        with pytest.raises(ValueError):
            board.make_move("e1g1")
        # Queenside castling remains legal
        board.make_move("e1c1")

    def test_en_passant(self) -> None:
        board = ChessBoard()
        for move in ("e2e4", "a7a6", "e4e5", "d7d5"):
            board.make_move(move)

        board.make_move("e5d6")  # En passant capture
        assert board.piece_at(chess.D6) == chess.Piece(chess.PAWN, chess.WHITE)
        assert board.piece_at(chess.D5) is None

        # Undo restores the captured black pawn on d5
        board.undo_move()
        assert board.piece_at(chess.D5) == chess.Piece(chess.PAWN, chess.BLACK)
        assert board.piece_at(chess.E5) == chess.Piece(chess.PAWN, chess.WHITE)

    def test_pawn_promotion_all_pieces(self) -> None:
        fen = "8/4P3/8/8/8/8/k7/4K3 w - - 0 1"
        for promo_char, piece_type in (
            ("q", chess.QUEEN),
            ("r", chess.ROOK),
            ("b", chess.BISHOP),
            ("n", chess.KNIGHT),
        ):
            board = ChessBoard(fen)
            board.make_move(f"e7e8{promo_char}")
            assert board.piece_at(chess.E8) == chess.Piece(piece_type, chess.WHITE)

    def test_check_and_fools_mate(self) -> None:
        board = ChessBoard()
        board.make_move("f2f3")
        board.make_move("e7e5")
        board.make_move("g2g4")
        assert not ChessRules.is_check(board)
        board.make_move("d8h4")

        assert ChessRules.is_check(board)
        assert ChessRules.is_checkmate(board)
        assert ChessRules.is_game_over(board)
        assert ChessRules.get_status(board) == GameStatus.CHECKMATE
        assert ChessRules.get_winner(board) == chess.BLACK
        assert ChessRules.get_result_string(board) == "0-1"

    def test_stalemate(self) -> None:
        # Black king on h8, White queen on f7, White king on g6 -> Black to move is stalemated
        fen = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
        board = ChessBoard(fen)
        assert not ChessRules.is_check(board)
        assert ChessRules.is_stalemate(board)
        assert ChessRules.is_draw(board)
        assert ChessRules.is_game_over(board)
        assert ChessRules.get_status(board) == GameStatus.STALEMATE
        assert ChessRules.get_winner(board) is None
        assert ChessRules.get_result_string(board) == "1/2-1/2"

    def test_insufficient_material(self) -> None:
        for fen in (
            "4k3/8/8/8/8/8/8/4K3 w - - 0 1",        # K vs K
            "4k3/8/8/8/8/8/8/4KB2 w - - 0 1",       # K+B vs K
            "4k3/8/8/8/8/8/8/4KN2 w - - 0 1",       # K+N vs K
            "4k1b1/8/8/8/8/8/8/4KB2 w - - 0 1",     # K+B vs K+B same color
        ):
            board = ChessBoard(fen)
            assert ChessRules.is_insufficient_material(board)
            assert ChessRules.get_status(board) == GameStatus.INSUFFICIENT_MATERIAL
            assert ChessRules.is_game_over(board)

    def test_threefold_repetition(self) -> None:
        board = ChessBoard()
        sequence = ("Ng1f3", "Ng8f6", "Nf3g1", "Nf6g8")
        for _ in range(2):
            for move in sequence:
                board.make_move(move)

        assert ChessRules.is_threefold_repetition(board)
        assert ChessRules.get_status(board) == GameStatus.THREEFOLD_REPETITION
        assert ChessRules.is_draw(board)
        assert ChessRules.get_result_string(board) == "1/2-1/2"

    def test_fifty_move_rule(self) -> None:
        # Halfmove clock = 100
        fen = "4k3/8/8/8/8/8/8/4K2R w - - 100 60"
        board = ChessBoard(fen)
        assert ChessRules.is_fifty_move_rule(board)
        assert ChessRules.get_status(board) == GameStatus.FIFTY_MOVE_RULE
        assert ChessRules.is_draw(board)
