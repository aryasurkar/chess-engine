"""Chess rules and game-ending condition evaluation."""

from __future__ import annotations

from enum import Enum

import chess

from chess_engine.core.board import ChessBoard


class GameStatus(str, Enum):
    """Represents the current state of a chess game."""

    ONGOING = "ongoing"
    CHECKMATE = "checkmate"
    STALEMATE = "stalemate"
    INSUFFICIENT_MATERIAL = "insufficient_material"
    THREEFOLD_REPETITION = "threefold_repetition"
    FIFTY_MOVE_RULE = "fifty_move_rule"
    FIVEFOLD_REPETITION = "fivefold_repetition"
    SEVENTYFIVE_MOVE_RULE = "seventyfive_move_rule"


class ChessRules:
    """Stateless rule evaluator for check, checkmate, stalemate, and draw conditions."""

    @staticmethod
    def is_check(board: ChessBoard) -> bool:
        """Return True if the side to move is currently in check."""
        return board.raw_board.is_check()

    @staticmethod
    def is_checkmate(board: ChessBoard) -> bool:
        """Return True if the side to move is checkmated."""
        return board.raw_board.is_checkmate()

    @staticmethod
    def is_stalemate(board: ChessBoard) -> bool:
        """Return True if the side to move is stalemated."""
        return board.raw_board.is_stalemate()

    @staticmethod
    def is_insufficient_material(board: ChessBoard) -> bool:
        """Return True if neither side has sufficient material to force checkmate."""
        return board.raw_board.is_insufficient_material()

    @staticmethod
    def is_threefold_repetition(board: ChessBoard) -> bool:
        """Return True if the current position has occurred at least three times."""
        return board.raw_board.is_repetition(3)

    @staticmethod
    def is_fifty_move_rule(board: ChessBoard) -> bool:
        """Return True if 50 full moves (100 half-moves) passed without pawn move or capture."""
        return board.raw_board.can_claim_fifty_moves()

    @staticmethod
    def is_draw(board: ChessBoard, claim_draw: bool = True) -> bool:
        """Return True if the game is drawn (automatic or claimable).

        Args:
            board: Current board state.
            claim_draw: When True, includes threefold repetition and 50-move draws.
        """
        raw = board.raw_board
        if (
            raw.is_stalemate()
            or raw.is_insufficient_material()
            or raw.is_fivefold_repetition()
            or raw.is_seventyfive_moves()
        ):
            return True
        if claim_draw and (raw.is_repetition(3) or raw.can_claim_fifty_moves()):
            return True
        return False

    @staticmethod
    def get_status(board: ChessBoard, claim_draw: bool = True) -> GameStatus:
        """Determine the detailed ``GameStatus`` for the given board position."""
        raw = board.raw_board
        if raw.is_checkmate():
            return GameStatus.CHECKMATE
        if raw.is_stalemate():
            return GameStatus.STALEMATE
        if raw.is_insufficient_material():
            return GameStatus.INSUFFICIENT_MATERIAL
        if raw.is_fivefold_repetition():
            return GameStatus.FIVEFOLD_REPETITION
        if raw.is_seventyfive_moves():
            return GameStatus.SEVENTYFIVE_MOVE_RULE
        if claim_draw:
            if raw.is_repetition(3):
                return GameStatus.THREEFOLD_REPETITION
            if raw.can_claim_fifty_moves():
                return GameStatus.FIFTY_MOVE_RULE
        return GameStatus.ONGOING

    @staticmethod
    def is_game_over(board: ChessBoard, claim_draw: bool = True) -> bool:
        """Return True if the game has reached a terminal state."""
        return ChessRules.get_status(board, claim_draw=claim_draw) != GameStatus.ONGOING

    @staticmethod
    def get_winner(board: ChessBoard) -> chess.Color | None:
        """Return the winning color on checkmate, or ``None`` otherwise."""
        if board.raw_board.is_checkmate():
            return not board.turn
        return None

    @staticmethod
    def get_result_string(board: ChessBoard, claim_draw: bool = True) -> str:
        """Return standard PGN result string: ``'1-0'``, ``'0-1'``, ``'1/2-1/2'``, or ``'*'``."""
        status = ChessRules.get_status(board, claim_draw=claim_draw)
        if status == GameStatus.CHECKMATE:
            return "1-0" if board.turn == chess.BLACK else "0-1"
        if status != GameStatus.ONGOING:
            return "1/2-1/2"
        return "*"
