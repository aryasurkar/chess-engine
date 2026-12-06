"""Legal move generation, validation, and classification utilities."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard


class MoveGenerator:
    """Provides legal move generation, filtering, and move classification."""

    @staticmethod
    def get_legal_moves(board: ChessBoard) -> list[chess.Move]:
        """Return all legal moves in the current position."""
        return list(board.raw_board.legal_moves)

    @staticmethod
    def get_legal_moves_from(board: ChessBoard, square: chess.Square) -> list[chess.Move]:
        """Return all legal moves originating from ``square``."""
        return [m for m in board.raw_board.legal_moves if m.from_square == square]

    @staticmethod
    def get_captures(board: ChessBoard) -> list[chess.Move]:
        """Return all legal capture moves (including en passant)."""
        raw = board.raw_board
        return [m for m in raw.legal_moves if raw.is_capture(m)]

    @staticmethod
    def get_checking_moves(board: ChessBoard) -> list[chess.Move]:
        """Return all legal moves that give check to the opponent."""
        raw = board.raw_board
        return [m for m in raw.legal_moves if raw.gives_check(m)]

    @staticmethod
    def is_legal_move(board: ChessBoard, move: chess.Move | str) -> bool:
        """Return True if ``move`` is legal in the current position."""
        try:
            parsed = (
                move
                if isinstance(move, chess.Move)
                else MoveGenerator.parse_move(board, move)
            )
        except ValueError:
            return False
        return parsed in board.raw_board.legal_moves

    @staticmethod
    def parse_move(board: ChessBoard, move_str: str) -> chess.Move:
        """Parse a UCI or SAN move string and verify it is legal.

        Raises:
            ValueError: If the string cannot be parsed or the move is illegal.
        """
        text = move_str.strip()
        raw = board.raw_board
        for parser in (raw.parse_uci, raw.parse_san):
            try:
                move = parser(text)
                if move in raw.legal_moves:
                    return move
            except ValueError:
                continue
        raise ValueError(f"Illegal or invalid move {move_str!r} for position {board.to_fen()}")

    @staticmethod
    def is_capture(board: ChessBoard, move: chess.Move) -> bool:
        """Return True if ``move`` is a capture (including en passant)."""
        return board.raw_board.is_capture(move)

    @staticmethod
    def is_en_passant(board: ChessBoard, move: chess.Move) -> bool:
        """Return True if ``move`` is an en passant capture."""
        return board.raw_board.is_en_passant(move)

    @staticmethod
    def is_castling(board: ChessBoard, move: chess.Move) -> bool:
        """Return True if ``move`` is a kingside or queenside castling move."""
        return board.raw_board.is_castling(move)

    @staticmethod
    def is_promotion(move: chess.Move) -> bool:
        """Return True if ``move`` is a pawn promotion."""
        return move.promotion is not None

    @staticmethod
    def gives_check(board: ChessBoard, move: chess.Move) -> bool:
        """Return True if executing ``move`` puts the opponent in check."""
        return board.raw_board.gives_check(move)
