"""Automated tests for Phase 7 advanced chess engine features."""

from __future__ import annotations

import io
import time
from pathlib import Path

import chess

from chess_engine.controller import GameController, GameMode
from chess_engine.core import ChessBoard
from chess_engine.engine import ChessEngine
from chess_engine.search import OpeningBook, TimeManager
from chess_engine.uci import UCIEngine
from config.settings import DIFFICULTY_PRESETS, Difficulty


class TestDifficultyAndAnalysis:
    def test_all_five_difficulties_return_legal_moves(self) -> None:
        board = ChessBoard("r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3")
        for diff in Difficulty:
            preset = DIFFICULTY_PRESETS[diff]
            engine = ChessEngine(
                config=preset.search_config,
                use_opening_book=preset.use_opening_book,
            )
            res = engine.select_move(board, time_limit_seconds=0.15)
            assert res.best_move is not None
            assert res.best_move in board.raw_board.legal_moves

    def test_engine_analysis_returns_pv_and_metrics(self) -> None:
        board = ChessBoard("r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3")
        engine = ChessEngine()
        analysis = engine.analyze(board, depth=2)

        assert analysis.best_move is not None
        assert analysis.depth == 2
        assert analysis.nodes_searched > 0
        assert analysis.duration_seconds >= 0.0
        assert len(analysis.pv) >= 1
        assert analysis.pv[0] == analysis.best_move

        breakdown = engine.evaluate_position(board)
        assert "total" in breakdown and "material" in breakdown


class TestTimeManagerAndOpeningBook:
    def test_time_allocation(self) -> None:
        assert TimeManager.allocate_time(chess.WHITE, movetime_ms=500) == 0.5
        t = TimeManager.allocate_time(
            chess.WHITE, wtime_ms=60_000, btime_ms=60_000, winc_ms=1_000, movestogo=20
        )
        assert t is not None and 1.0 <= t <= 24.0
        assert TimeManager.allocate_time(chess.BLACK) is None

    def test_opening_book_hit_and_fallback(self) -> None:
        book = OpeningBook(seed=42)
        assert book.position_count > 0

        start_board = ChessBoard()
        move = book.select_move(start_board)
        assert move in {chess.Move.from_uci("e2e4"), chess.Move.from_uci("d2d4")}

        # Non-book endgame position falls back to AI search
        endgame = ChessBoard("4k3/8/8/8/4P3/8/8/4K3 w - - 0 40")
        assert book.select_move(endgame) is None

        engine = ChessEngine(opening_book=book, use_opening_book=True)
        res_book = engine.select_move(start_board)
        assert res_book.from_book

        res_search = engine.select_move(endgame, depth=2)
        assert not res_search.from_book
        assert res_search.best_move is not None


class TestPvPAndFenPgnGameFeatures:
    def test_pvp_mode_and_fen_pgn_io(self, tmp_path: Path) -> None:
        ctrl = GameController(mode=GameMode.PLAYER_VS_PLAYER)

        # White moves e2e4, then Black moves e7e5 without AI triggering
        ctrl.select_square(chess.E2)
        assert ctrl.select_square(chess.E4)
        assert not ctrl.is_ai_thinking

        ctrl.select_square(chess.E7)
        assert ctrl.select_square(chess.E5)
        assert len(ctrl.board.move_history) == 2

        # Undo in PvP undoes 1 ply
        assert ctrl.undo_move()
        assert len(ctrl.board.move_history) == 1
        assert ctrl.board.turn == chess.BLACK

        # Save and reload PGN
        pgn_file = tmp_path / "match.pgn"
        ctrl.save_pgn(pgn_file)
        saved_fen = ctrl.export_fen()

        ctrl.new_game()
        assert len(ctrl.board.move_history) == 0

        ctrl.load_pgn_file(pgn_file)
        assert ctrl.export_fen() == saved_fen

        # Import FEN
        custom_fen = "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"
        ctrl.import_fen(custom_fen)
        assert ctrl.export_fen() == custom_fen


class TestUCIProtocol:
    def test_uci_commands_and_stop(self) -> None:
        out = io.StringIO()
        uci = UCIEngine(input_stream=io.StringIO(""), output_stream=out)

        uci.process_command("uci")
        uci.process_command("isready")
        uci.process_command("ucinewgame")
        uci.process_command("position startpos moves e2e4 e7e5")
        uci.process_command("setoption name OwnBook value false")
        uci.process_command("go depth 2")
        assert uci._search_thread is not None
        uci._search_thread.join(timeout=5.0)  # Wait for depth-2 search to finish cleanly

        output = out.getvalue()
        assert "id name PythonChessEngine" in output
        assert "uciok" in output
        assert "readyok" in output
        assert "info depth 2" in output
        assert "bestmove " in output

        # Test go infinite + stop + quit
        out2 = io.StringIO()
        uci2 = UCIEngine(input_stream=io.StringIO(""), output_stream=out2)
        uci2.process_command("setoption name OwnBook value false")
        uci2.process_command("position fen 4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")
        uci2.process_command("go infinite")
        time.sleep(0.05)
        uci2.process_command("stop")
        uci2.process_command("quit")

        assert "bestmove " in out2.getvalue()
        assert not uci2._running
