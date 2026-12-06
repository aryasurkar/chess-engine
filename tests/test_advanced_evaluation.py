"""Unit, symmetry, and comparison tests for the advanced positional evaluation system."""

import pytest

from chess_engine.core import ChessBoard
from chess_engine.evaluation import (
    AdvancedEvaluator,
    EvaluationWeights,
    GamePhase,
    KingSafetyEvaluator,
    MobilityEvaluator,
    PawnStructureEvaluator,
    PieceActivityEvaluator,
    PieceSquareEvaluator,
    PositionEvaluator,
    detect_game_phase,
)


class TestGamePhaseAndPST:
    def test_game_phase_detection(self) -> None:
        assert detect_game_phase(ChessBoard()) == GamePhase.OPENING

        mg_fen = "r2q1rk1/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2Q1RK1 w - - 0 15"
        assert detect_game_phase(ChessBoard(mg_fen)) == GamePhase.MIDDLEGAME

        eg_fen = "4k3/8/8/4p3/4P3/8/8/4K3 w - - 0 40"
        assert detect_game_phase(ChessBoard(eg_fen)) == GamePhase.ENDGAME

    def test_pst_central_knight_and_king_phase_switch(self) -> None:
        pst = PieceSquareEvaluator()

        center_n = ChessBoard("4k3/8/8/8/3N4/8/8/4K3 w - - 0 1")
        rim_n = ChessBoard("4k3/8/8/8/8/8/8/N3K3 w - - 0 1")
        assert pst.evaluate(center_n) > pst.evaluate(rim_n)

        # Middlegame (full queens & rooks): castled king on g1 > central king on e4
        mg_castled = ChessBoard("r2qk2r/8/8/8/8/8/8/R2Q1RK1 w - - 0 1")
        mg_exposed = ChessBoard("r2qk2r/8/8/8/4K3/8/8/R2Q1R2 w - - 0 1")
        assert pst.evaluate(mg_castled) > pst.evaluate(mg_exposed)

        # Endgame (only kings and pawns): central king on e4 > corner king on a1
        eg_central = ChessBoard("7k/8/8/8/4K3/8/8/8 w - - 0 1")
        eg_corner = ChessBoard("7k/8/8/8/8/8/8/K7 w - - 0 1")
        assert pst.evaluate(eg_central) > pst.evaluate(eg_corner)


class TestPawnStructure:
    def test_doubled_and_isolated_pawns_penalized(self) -> None:
        ps = PawnStructureEvaluator()
        healthy = ChessBoard("4k3/8/8/8/8/8/2PP4/4K3 w - - 0 1")
        doubled_isolated = ChessBoard("4k3/8/8/8/8/3P4/3P4/4K3 w - - 0 1")
        assert ps.evaluate(healthy) > ps.evaluate(doubled_isolated)

    def test_passed_pawn_rewarded_and_scales_with_rank(self) -> None:
        ps = PawnStructureEvaluator()
        passed_3rd = ChessBoard("4k3/8/8/8/8/4P3/8/4K3 w - - 0 1")
        passed_6th = ChessBoard("4k3/8/4P3/8/8/8/8/4K3 w - - 0 1")
        blocked = ChessBoard("4k3/4p3/8/8/8/4P3/8/4K3 w - - 0 1")
        assert ps.evaluate(passed_6th) > ps.evaluate(passed_3rd) > ps.evaluate(blocked)

    def test_backward_pawn_penalized(self) -> None:
        ps = PawnStructureEvaluator()
        # White pawn on d3 is behind c4 pawn, stop square d4 attacked by Black e5 pawn
        backward = ChessBoard("4k3/8/8/4p3/2P5/3P4/8/4K3 w - - 0 1")
        connected = ChessBoard("4k3/8/8/4p3/2PP4/8/8/4K3 w - - 0 1")
        assert ps.evaluate(connected) > ps.evaluate(backward)


class TestKingSafetyMobilityAndActivity:
    def test_king_safety_pawn_shield_vs_open_king(self) -> None:
        ks = KingSafetyEvaluator()
        # Same material (queens + rooks so mg_factor is high)
        shielded = ChessBoard("r3k2r/8/8/8/8/8/5PPP/R2Q2K1 w - - 0 1")
        exposed = ChessBoard("r3k2r/8/8/8/8/8/8/R2QK3 w - - 0 1")
        assert ks.evaluate(shielded) > ks.evaluate(exposed)

    def test_mobility_rewards_active_pieces(self) -> None:
        mob = MobilityEvaluator()
        developed = ChessBoard("rnbqkbnr/pppppppp/8/8/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 2 3")
        undeveloped = ChessBoard("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
        assert mob.evaluate(developed) > mob.evaluate(undeveloped)

    def test_bishop_pair_open_rook_and_knight_outpost(self) -> None:
        act = PieceActivityEvaluator()

        # Bishop pair
        two_bishops = ChessBoard("4k3/8/8/8/8/8/8/2B1KB2 w - - 0 1")
        one_bishop = ChessBoard("4k3/8/8/8/8/8/8/2B1K3 w - - 0 1")
        assert act.evaluate(two_bishops) > act.evaluate(one_bishop)

        # Open file rook vs closed file rook
        open_rook = ChessBoard("2k5/8/8/8/8/8/3P4/3KR3 w - - 0 1")
        closed_rook = ChessBoard("2k5/4p3/8/8/8/8/4P3/3KR3 w - - 0 1")
        assert act.evaluate(open_rook) > act.evaluate(closed_rook)

        # Knight outpost on d5 supported by e4 pawn, no black pawns on c/e files
        outpost = ChessBoard("4k3/8/8/3N4/4P3/8/8/4K3 w - - 0 1")
        non_outpost = ChessBoard("4k3/8/2p5/3N4/4P3/8/8/4K3 w - - 0 1")
        assert act.evaluate(outpost) > act.evaluate(non_outpost)


class TestSymmetryAndComparison:
    @pytest.mark.parametrize(
        "fen",
        [
            "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
            "r2q1rk1/ppp2ppp/2np1n2/2b1p1B1/2B1P1b1/2NP1N2/PPP2PPP/R2Q1RK1 w - - 0 8",
            "4k3/2p2p2/8/3N4/4P3/8/5PPP/R3K2R w KQ - 0 20",
            "6k1/5p2/4p3/3P4/8/8/5PPP/6K1 b - - 0 35",
        ],
    )
    def test_vertical_mirror_and_color_swap_symmetry(self, fen: str) -> None:
        board = ChessBoard(fen)
        mirrored = ChessBoard()
        mirrored.load_fen(board.raw_board.mirror().fen())

        evaluator = AdvancedEvaluator()
        assert evaluator.evaluate(board) == -evaluator.evaluate(mirrored)

    def test_advanced_evaluator_differentiates_positional_advantage(self) -> None:
        # Equal material, but White has central pawns & developed pieces while Black is passive
        fen = "rnbqkbnr/pppppppp/8/8/3PP3/2N2N2/PPP2PPP/R1BQKB1R w KQkq - 0 1"
        board = ChessBoard(fen)

        baseline = PositionEvaluator()
        advanced = AdvancedEvaluator()

        assert baseline.evaluate(board) == 0
        assert advanced.evaluate(board) > 0

        breakdown = advanced.explain(board)
        assert breakdown["material"] == 0
        assert breakdown["total"] == advanced.evaluate(board)

        # Custom weights: zeroing positional weights matches baseline
        material_only = AdvancedEvaluator(
            EvaluationWeights(
                material=1.0,
                pst=0.0,
                pawn_structure=0.0,
                king_safety=0.0,
                mobility=0.0,
                piece_activity=0.0,
            )
        )
        assert material_only.evaluate(board) == baseline.evaluate(board)
