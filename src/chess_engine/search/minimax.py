"""Recursive Minimax search algorithm (without pruning)."""

from __future__ import annotations

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.core.movegen import MoveGenerator
from chess_engine.core.rules import ChessRules
from chess_engine.evaluation.evaluator import PositionEvaluator
from chess_engine.search.config import MATE_SCORE


class MinimaxSearch:
    """Pure recursive Minimax search over legal chess moves.

    White acts as the maximizing player and Black acts as the minimizing player.
    All scores are computed from White's perspective.
    """

    def __init__(self, evaluator: PositionEvaluator) -> None:
        self._evaluator = evaluator
        self.nodes_searched: int = 0

    def search(self, board: ChessBoard, depth: int) -> tuple[chess.Move | None, int]:
        """Find the best move and its Minimax score at ``depth`` plies.

        Args:
            board: Board position to search (not mutated).
            depth: Search depth in plies (>= 1).

        Returns:
            Tuple ``(best_move, best_score)`` where ``best_score`` is from
            White's perspective.
        """
        if depth < 1:
            raise ValueError(f"Search depth must be >= 1, got {depth}")

        self.nodes_searched = 0
        work_board = board.copy()
        return self._minimax_root(work_board, depth)

    def _minimax_root(self, board: ChessBoard, depth: int) -> tuple[chess.Move | None, int]:
        self.nodes_searched += 1

        if ChessRules.is_checkmate(board):
            return None, self._checkmate_score(board.turn, ply=0)
        if ChessRules.is_draw(board):
            return None, 0

        legal_moves = MoveGenerator.get_legal_moves(board)
        if not legal_moves:
            return None, 0

        maximizing = board.turn == chess.WHITE
        best_move: chess.Move | None = None
        best_score = -MATE_SCORE - 1 if maximizing else MATE_SCORE + 1

        for move in legal_moves:
            board.make_move(move)
            score = self._minimax(board, depth - 1, ply=1)
            board.undo_move()

            if maximizing:
                if score > best_score:
                    best_score = score
                    best_move = move
            else:
                if score < best_score:
                    best_score = score
                    best_move = move

        return best_move, best_score

    def _minimax(self, board: ChessBoard, remaining_depth: int, ply: int) -> int:
        self.nodes_searched += 1

        # Check terminal conditions before evaluating leaf nodes so immediate
        # checkmates and draws are never misclassified as static positions.
        if ChessRules.is_checkmate(board):
            return self._checkmate_score(board.turn, ply)
        if ChessRules.is_draw(board):
            return 0
        if remaining_depth == 0:
            return self._evaluator.evaluate(board)

        legal_moves = MoveGenerator.get_legal_moves(board)
        if not legal_moves:
            return 0

        if board.turn == chess.WHITE:
            best_score = -MATE_SCORE - 1
            for move in legal_moves:
                board.make_move(move)
                score = self._minimax(board, remaining_depth - 1, ply + 1)
                board.undo_move()
                if score > best_score:
                    best_score = score
            return best_score

        best_score = MATE_SCORE + 1
        for move in legal_moves:
            board.make_move(move)
            score = self._minimax(board, remaining_depth - 1, ply + 1)
            board.undo_move()
            if score < best_score:
                best_score = score
        return best_score

    @staticmethod
    def _checkmate_score(side_to_move: chess.Color, ply: int) -> int:
        """Return a distance-sensitive checkmate score from White's perspective.

        Subtracting ``ply`` ensures the winning side prefers shorter mates
        and the losing side prefers delaying forced mates as long as possible.
        """
        if side_to_move == chess.WHITE:
            return -(MATE_SCORE - ply)
        return MATE_SCORE - ply
