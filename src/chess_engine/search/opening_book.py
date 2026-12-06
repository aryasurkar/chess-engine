"""PGN-based opening book with Zobrist position lookup."""

from __future__ import annotations

import io
import random
from collections import defaultdict
from pathlib import Path

import chess
import chess.pgn
import chess.polyglot

from chess_engine.core.board import ChessBoard

DEFAULT_OPENING_PGN = """
[Event "Italian Game"]
1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 *

[Event "Ruy Lopez"]
1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 *

[Event "Sicilian Defense"]
1. e4 c5 2. Nf3 d6 3. d4 cxd4 4. Nxd4 Nf6 *

[Event "French Defense"]
1. e4 e6 2. d4 d5 3. Nc3 Nf6 *

[Event "Caro-Kann Defense"]
1. e4 c6 2. d4 d5 3. Nc3 dxe4 *

[Event "Queen's Gambit"]
1. d4 d5 2. c4 e6 3. Nc3 Nf6 *

[Event "King's Indian"]
1. d4 Nf6 2. c4 g6 3. Nc3 Bg7 *
"""


class OpeningBook:
    """Optional PGN-backed opening book indexed by Zobrist position hash."""

    def __init__(self, load_default: bool = True, seed: int | None = None) -> None:
        self._entries: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._rng = random.Random(seed)
        if load_default:
            self.load_pgn_text(DEFAULT_OPENING_PGN)

    @property
    def position_count(self) -> int:
        """Return number of unique positions stored in the book."""
        return len(self._entries)

    def load_pgn_file(self, path: str | Path) -> int:
        """Load opening lines from a PGN file. Returns number of games loaded."""
        text = Path(path).read_text(encoding="utf-8")
        return self.load_pgn_text(text)

    def load_pgn_text(self, pgn_text: str) -> int:
        """Parse one or more PGN games and index all mainline positions."""
        stream = io.StringIO(pgn_text)
        games_loaded = 0
        while True:
            game = chess.pgn.read_game(stream)
            if game is None:
                break
            games_loaded += 1
            board = game.board()
            for move in game.mainline_moves():
                key = chess.polyglot.zobrist_hash(board)
                self._entries[key][move.uci()] += 1
                board.push(move)
        return games_loaded

    def get_book_moves(self, board: ChessBoard) -> dict[chess.Move, int]:
        """Return legal book moves and their frequencies for ``board``."""
        raw = board.raw_board
        candidates = self._entries.get(board.zobrist_hash)
        if not candidates:
            return {}

        legal_moves: dict[chess.Move, int] = {}
        for uci, weight in candidates.items():
            try:
                move = chess.Move.from_uci(uci)
            except ValueError:
                continue
            if move in raw.legal_moves:
                legal_moves[move] = weight
        return legal_moves

    def select_move(self, board: ChessBoard) -> chess.Move | None:
        """Select a weighted-random legal book move, or ``None`` if out of book."""
        legal = self.get_book_moves(board)
        if not legal:
            return None
        moves = list(legal.keys())
        weights = list(legal.values())
        return self._rng.choices(moves, weights=weights, k=1)[0]
