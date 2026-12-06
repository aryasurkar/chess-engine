"""Automated tests for Alpha-Beta, Move Ordering, TT, ID, PVS, and Quiescence."""

import chess
import pytest

from chess_engine.core import ChessBoard, MoveGenerator
from chess_engine.evaluation import PositionEvaluator
from chess_engine.search import (
    MATE_SCORE,
    AlphaBetaSearch,
    BoundType,
    IterativeDeepeningSearch,
    MinimaxSearch,
    MoveOrderer,
    SearchConfig,
    SearchManager,
    TranspositionTable,
)


class TestAlphaBetaEquivalence:
    @pytest.mark.parametrize(
        "fen,depth",
        [
            (None, 2),
            ("4k3/8/8/4q3/8/8/8/4R1K1 w - - 0 1", 2),
            ("4k3/8/2p5/3r4/8/8/8/3Q2K1 w - - 0 1", 2),
            ("6k1/5ppp/8/8/8/8/8/4R1K1 w - - 0 1", 2),
            ("kbK5/pp6/1P6/8/8/8/8/R7 w - - 0 1", 3),
            ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", 2),
        ],
    )
    def test_alphabeta_matches_minimax_score(self, fen: str | None, depth: int) -> None:
        board = ChessBoard(fen)
        evaluator = PositionEvaluator()

        mm = MinimaxSearch(evaluator)
        _, mm_score = mm.search(board, depth)

        ab = AlphaBetaSearch(evaluator, use_quiescence=False, use_pvs=False)
        _, ab_score = ab.search(board, depth)

        assert ab_score == mm_score

    def test_alphabeta_prunes_nodes_compared_to_minimax(self) -> None:
        board = ChessBoard("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
        evaluator = PositionEvaluator()

        mm = MinimaxSearch(evaluator)
        mm.search(board, 3)

        ab = AlphaBetaSearch(
            evaluator,
            move_orderer=MoveOrderer(),
            use_quiescence=False,
        )
        ab.search(board, 3)

        assert ab.pruned_branches > 0
        assert ab.nodes_searched < mm.nodes_searched


class TestMoveOrdering:
    def test_mvv_lva_and_tt_move_priority(self) -> None:
        # White pawn on d4 can capture Black queen on e5 (PxQ);
        # White queen on d1 can capture Black pawn on d7 (QxP)? Put Black pawn on d5?
        # Simpler: White pawn e4 can capture Black queen d5; White queen h5 can capture Black pawn f7.
        fen = "4k3/5p2/8/3q3Q/4P3/8/8/4K3 w - - 0 1"
        board = ChessBoard(fen)
        moves = MoveGenerator.get_legal_moves(board)
        orderer = MoveOrderer()

        pxq = chess.Move.from_uci("e4d5")
        qxp = chess.Move.from_uci("h5f7")
        quiet = chess.Move.from_uci("e1e2")

        ordered = orderer.order_moves(board, moves)
        assert ordered.index(pxq) < ordered.index(qxp)
        assert ordered.index(qxp) < ordered.index(quiet)

        # TT move always comes first
        ordered_with_tt = orderer.order_moves(board, moves, tt_move=quiet)
        assert ordered_with_tt[0] == quiet


class TestTranspositionTable:
    def test_store_probe_and_bounds(self) -> None:
        tt = TranspositionTable(max_size=10)
        move = chess.Move.from_uci("e2e4")

        tt.store(key=123, depth=3, score=150, flag=BoundType.EXACT, best_move=move)
        hit, score, hint = tt.probe(key=123, depth=3, alpha=-1000, beta=1000)
        assert hit and score == 150 and hint == move

        # Shallow entry should not cause cutoff for deeper search, but returns hint
        hit_deep, _, hint_deep = tt.probe(key=123, depth=4, alpha=-1000, beta=1000)
        assert not hit_deep and hint_deep == move

        # Lowerbound cutoff
        tt.store(key=456, depth=2, score=200, flag=BoundType.LOWERBOUND, best_move=move)
        hit_lb, score_lb, _ = tt.probe(key=456, depth=2, alpha=50, beta=150)
        assert hit_lb and score_lb == 200

        # Upperbound cutoff
        tt.store(key=789, depth=2, score=-100, flag=BoundType.UPPERBOUND, best_move=move)
        hit_ub, score_ub, _ = tt.probe(key=789, depth=2, alpha=-50, beta=100)
        assert hit_ub and score_ub == -100

    def test_mate_score_ply_normalization(self) -> None:
        tt = TranspositionTable()
        mate_in_3_at_ply_2 = MATE_SCORE - 3
        tt.store(key=999, depth=2, score=mate_in_3_at_ply_2, flag=BoundType.EXACT, best_move=None, ply=2)

        hit, score_at_ply_1, _ = tt.probe(key=999, depth=2, alpha=-200_000, beta=200_000, ply=1)
        assert hit
        assert score_at_ply_1 == MATE_SCORE - 2

    def test_repetition_is_not_polluted_by_tt(self) -> None:
        board = ChessBoard()
        seq = ("Ng1f3", "Ng8f6", "Nf3g1", "Nf6g8")
        for m in seq:
            board.make_move(m)

        # Position has occurred twice; repetition should evaluate to 0 safely.
        cfg = SearchConfig(depth=2, use_quiescence=False)
        res = SearchManager(config=cfg).find_best_move(board, depth=2)
        assert res.best_move is not None


class TestIterativeDeepeningAndQuiescence:
    def test_iterative_deepening_preserves_completed_move_on_timeout(self) -> None:
        board = ChessBoard()
        ab = AlphaBetaSearch(
            PositionEvaluator(),
            move_orderer=MoveOrderer(),
            transposition_table=TranspositionTable(),
            use_quiescence=False,
        )
        id_search = IterativeDeepeningSearch(ab)
        move, _ = id_search.search(board, max_depth=8, time_limit_seconds=0.05)
        assert move is not None
        assert id_search.completed_depth >= 1

    def test_quiescence_avoids_horizon_blunder_at_depth_one(self) -> None:
        # White Queen on d1 can capture Black Pawn on d5 defended by Black Pawn on c6.
        # At depth 1 without QSearch, White thinks Qxd5 wins +100.
        # With QSearch, White sees cxd5 and avoids the blunder!
        fen = "4k3/8/2p5/3p4/8/8/8/3Q2K1 w - - 0 1"
        board = ChessBoard(fen)

        cfg_with_q = SearchConfig(
            depth=1,
            use_iterative_deepening=False,
            use_transposition_table=False,
            use_quiescence=True,
        )
        res = SearchManager(config=cfg_with_q).find_best_move(board, depth=1)
        assert res.best_move != chess.Move.from_uci("d1d5")
        assert res.score == 700  # White keeps Queen (900) vs 2 pawns (200) -> +700
