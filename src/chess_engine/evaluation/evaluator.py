"""Static position evaluators: baseline material and composite advanced evaluation."""

from __future__ import annotations

from dataclasses import dataclass

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.evaluation.game_phase import compute_phase_factor
from chess_engine.evaluation.king_safety import KingSafetyEvaluator
from chess_engine.evaluation.material import MaterialEvaluator
from chess_engine.evaluation.mobility import MobilityEvaluator
from chess_engine.evaluation.pawn_structure import PawnStructureEvaluator
from chess_engine.evaluation.piece_activity import PieceActivityEvaluator
from chess_engine.evaluation.pst import PieceSquareEvaluator


@dataclass(frozen=True)
class EvaluationWeights:
    """Configurable multipliers for each independent evaluation component."""

    material: float = 1.0
    pst: float = 1.0
    pawn_structure: float = 1.0
    king_safety: float = 1.0
    mobility: float = 1.0
    piece_activity: float = 1.0


class PositionEvaluator:
    """Baseline material-only evaluator (preserved for search & regression baselines).

    Convention:
        Positive scores favor White; negative scores favor Black.
    """

    def __init__(self) -> None:
        self._material = MaterialEvaluator()

    def evaluate(self, board: ChessBoard) -> int:
        """Evaluate ``board`` from White's perspective."""
        return self._material.evaluate(board)

    def evaluate_for_side(self, board: ChessBoard) -> int:
        """Convert the White-perspective score to the side-to-move's perspective."""
        score = self.evaluate(board)
        return score if board.turn == chess.WHITE else -score


class AdvancedEvaluator(PositionEvaluator):
    """Composite positional evaluator combining material, PSTs, pawn structure,
    king safety, mobility, and piece activity with configurable weights.
    """

    def __init__(self, weights: EvaluationWeights | None = None) -> None:
        super().__init__()
        self.weights = weights or EvaluationWeights()
        self.pst = PieceSquareEvaluator()
        self.pawn_structure = PawnStructureEvaluator()
        self.king_safety = KingSafetyEvaluator()
        self.mobility = MobilityEvaluator()
        self.piece_activity = PieceActivityEvaluator()

    def explain(self, board: ChessBoard) -> dict[str, int]:
        """Return a breakdown of weighted component scores from White's perspective."""
        w = self.weights
        mg_factor = compute_phase_factor(board)
        components = {
            "material": round(w.material * self._material.evaluate(board)),
            "pst": round(w.pst * self.pst.evaluate(board, mg_factor=mg_factor)),
            "pawn_structure": round(
                w.pawn_structure
                * self.pawn_structure.evaluate(board, mg_factor=mg_factor)
            ),
            "king_safety": round(
                w.king_safety * self.king_safety.evaluate(board, mg_factor=mg_factor)
            ),
            "mobility": round(w.mobility * self.mobility.evaluate(board)),
            "piece_activity": round(
                w.piece_activity * self.piece_activity.evaluate(board)
            ),
        }
        components["total"] = sum(components.values())
        return components

    def evaluate(self, board: ChessBoard) -> int:
        """Evaluate ``board`` from White's perspective using all weighted components."""
        w = self.weights
        mg_factor = compute_phase_factor(board)
        total = 0
        if w.material:
            total += round(w.material * self._material.evaluate(board))
        if w.pst:
            total += round(w.pst * self.pst.evaluate(board, mg_factor=mg_factor))
        if w.pawn_structure:
            total += round(
                w.pawn_structure
                * self.pawn_structure.evaluate(board, mg_factor=mg_factor)
            )
        if w.king_safety:
            total += round(
                w.king_safety * self.king_safety.evaluate(board, mg_factor=mg_factor)
            )
        if w.mobility:
            total += round(w.mobility * self.mobility.evaluate(board))
        if w.piece_activity:
            total += round(w.piece_activity * self.piece_activity.evaluate(board))
        return total
