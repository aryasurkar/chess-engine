"""Chess board representation and state management wrapping python-chess."""

from __future__ import annotations

import io
from typing import Self

import chess
import chess.pgn
import chess.polyglot

STARTING_FEN: str = chess.STARTING_FEN


class ChessBoard:
    """Encapsulates the chessboard state, move history, and FEN/PGN serialization.

    Wraps ``chess.Board`` to provide a clean, type-safe interface for the rest
    of the engine while keeping ``python-chess`` isolated to the core layer.
    """

    def __init__(self, fen: str | None = None) -> None:
        """Initialize a chessboard, optionally from a FEN string.

        Args:
            fen: Optional Forsyth-Edwards Notation string. Defaults to the
                standard starting position.

        Raises:
            ValueError: If ``fen`` is not a valid FEN string.
        """
        self._board: chess.Board = chess.Board()
        self._initial_fen: str = STARTING_FEN
        self._redo_stack: list[chess.Move] = []
        if fen is not None:
            self.load_fen(fen)

    @property
    def raw_board(self) -> chess.Board:
        """Return the underlying ``chess.Board`` instance for core-layer modules."""
        return self._board

    @property
    def turn(self) -> chess.Color:
        """Return the side to move (``chess.WHITE`` or ``chess.BLACK``)."""
        return self._board.turn

    @property
    def fullmove_number(self) -> int:
        """Return the current full-move number (starts at 1)."""
        return self._board.fullmove_number

    @property
    def halfmove_clock(self) -> int:
        """Return the half-move clock since the last capture or pawn advance."""
        return self._board.halfmove_clock

    @property
    def move_history(self) -> list[chess.Move]:
        """Return a copy of the played move stack in chronological order."""
        return list(self._board.move_stack)

    @property
    def can_undo(self) -> bool:
        """Return True if there is at least one move to undo."""
        return len(self._board.move_stack) > 0

    @property
    def can_redo(self) -> bool:
        """Return True if there is at least one undone move to redo."""
        return len(self._redo_stack) > 0

    @property
    def zobrist_hash(self) -> int:
        """Return the 64-bit Polyglot Zobrist hash of the current position."""
        return chess.polyglot.zobrist_hash(self._board)

    def reset(self) -> None:
        """Reset the board to the standard starting position and clear history."""
        self._board.reset()
        self._initial_fen = STARTING_FEN
        self._redo_stack.clear()

    def load_fen(self, fen: str) -> None:
        """Load a board position from a FEN string.

        Args:
            fen: Valid FEN string.

        Raises:
            ValueError: If the FEN string is malformed or represents an illegal position.
        """
        try:
            new_board = chess.Board(fen)
        except ValueError as exc:
            raise ValueError(f"Invalid FEN string: {fen!r}") from exc

        if not new_board.is_valid():
            raise ValueError(f"Illegal chess position in FEN: {fen!r}")

        self._board = new_board
        self._initial_fen = new_board.fen()
        self._redo_stack.clear()

    def to_fen(self) -> str:
        """Return the FEN representation of the current board position."""
        return self._board.fen()

    def to_pgn(
        self,
        white: str = "White",
        black: str = "Black",
        event: str = "Casual Game",
        result: str | None = None,
    ) -> str:
        """Export the current game's move history as a PGN string.

        Args:
            white: Name of the White player.
            black: Name of the Black player.
            event: PGN Event header value.
            result: Optional PGN Result header (e.g., ``'1-0'``). If omitted,
                uses the board's current outcome or ``'*'``.

        Returns:
            Formatted PGN string.
        """
        game = chess.pgn.Game()
        game.headers["Event"] = event
        game.headers["White"] = white
        game.headers["Black"] = black

        if self._initial_fen != STARTING_FEN:
            game.setup(chess.Board(self._initial_fen))

        node: chess.pgn.GameNode = game
        for move in self._board.move_stack:
            node = node.add_variation(move)

        if result is not None:
            game.headers["Result"] = result
        else:
            outcome = self._board.outcome(claim_draw=True)
            game.headers["Result"] = outcome.result() if outcome else "*"

        exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
        return game.accept(exporter)

    @classmethod
    def from_pgn(cls, pgn_text: str) -> Self:
        """Create a ``ChessBoard`` by replaying the mainline of a PGN string.

        Args:
            pgn_text: PGN-formatted string.

        Returns:
            A ``ChessBoard`` positioned at the end of the PGN mainline.

        Raises:
            ValueError: If no valid game is found in ``pgn_text``.
        """
        game = chess.pgn.read_game(io.StringIO(pgn_text))
        if game is None:
            raise ValueError("Could not parse a valid PGN game.")

        initial_board = game.board()
        instance = cls(initial_board.fen())
        for move in game.mainline_moves():
            instance.make_move(move)
        return instance

    def make_move(self, move: chess.Move | str) -> chess.Move:
        """Validate and execute a move on the board.

        Args:
            move: A ``chess.Move`` object, a UCI string (e.g. ``'e2e4'``), or
                a SAN string (e.g. ``'Nf3'``).

        Returns:
            The executed ``chess.Move``.

        Raises:
            ValueError: If the move is syntactically invalid or illegal.
        """
        resolved = self._resolve_move(move)
        if resolved not in self._board.legal_moves:
            raise ValueError(f"Illegal move {resolved.uci()} in position {self.to_fen()}")

        self._board.push(resolved)
        self._redo_stack.clear()
        return resolved

    def undo_move(self) -> chess.Move:
        """Undo the most recent move and push it onto the redo stack.

        Returns:
            The undone ``chess.Move``.

        Raises:
            ValueError: If there are no moves to undo.
        """
        if not self._board.move_stack:
            raise ValueError("No moves to undo.")
        move = self._board.pop()
        self._redo_stack.append(move)
        return move

    def redo_move(self) -> chess.Move:
        """Re-apply the most recently undone move.

        Returns:
            The re-applied ``chess.Move``.

        Raises:
            ValueError: If there are no moves to redo.
        """
        if not self._redo_stack:
            raise ValueError("No moves to redo.")
        move = self._redo_stack.pop()
        self._board.push(move)
        return move

    def get_san_history(self) -> list[str]:
        """Return the move history formatted in Standard Algebraic Notation (SAN)."""
        replay = chess.Board(self._initial_fen)
        san_moves: list[str] = []
        for move in self._board.move_stack:
            san_moves.append(replay.san(move))
            replay.push(move)
        return san_moves

    def piece_at(self, square: chess.Square) -> chess.Piece | None:
        """Return the piece at ``square``, or ``None`` if empty."""
        return self._board.piece_at(square)

    def piece_map(self) -> dict[chess.Square, chess.Piece]:
        """Return a mapping of occupied squares to pieces."""
        return self._board.piece_map()

    def king_square(self, color: chess.Color) -> chess.Square | None:
        """Return the square of the king for ``color``, or ``None``."""
        return self._board.king(color)

    def copy(self) -> Self:
        """Return an independent deep copy of this ``ChessBoard``."""
        cloned = self.__class__.__new__(self.__class__)
        cloned._board = self._board.copy(stack=True)
        cloned._initial_fen = self._initial_fen
        cloned._redo_stack = list(self._redo_stack)
        return cloned

    def _resolve_move(self, move: chess.Move | str) -> chess.Move:
        if isinstance(move, chess.Move):
            return move
        if isinstance(move, str):
            text = move.strip()
            try:
                return self._board.parse_uci(text)
            except ValueError:
                pass
            try:
                return self._board.parse_san(text)
            except ValueError as exc:
                raise ValueError(f"Invalid move string: {move!r}") from exc
        raise TypeError(f"Expected chess.Move or str, got {type(move).__name__}")

    def __str__(self) -> str:
        return str(self._board)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ChessBoard):
            return NotImplemented
        return self._board == other._board
