"""Universal Chess Interface (UCI) protocol implementation."""

from __future__ import annotations

import sys
import threading
from typing import TextIO

import chess

from chess_engine.core.board import ChessBoard
from chess_engine.engine import ChessEngine
from chess_engine.search.config import SearchConfig
from chess_engine.search.time_manager import TimeManager


class UCIEngine:
    """Handles UCI text commands over input/output streams."""

    def __init__(
        self,
        input_stream: TextIO | None = None,
        output_stream: TextIO | None = None,
    ) -> None:
        self._in = input_stream or sys.stdin
        self._out = output_stream or sys.stdout
        self._board = ChessBoard()
        self._engine = ChessEngine(
            config=SearchConfig(depth=6, time_limit_seconds=None),
            use_opening_book=True,
        )
        self._stop_event = threading.Event()
        self._search_thread: threading.Thread | None = None
        self._write_lock = threading.Lock()
        self._running = True

    def run(self) -> None:
        """Read and process UCI commands line-by-line until ``quit`` or EOF."""
        while self._running:
            line = self._in.readline()
            if not line:
                break
            self.process_command(line.strip())
        self._stop_search()

    def process_command(self, command: str) -> None:
        """Process a single UCI command string."""
        if not command:
            return
        tokens = command.split()
        cmd = tokens[0]

        if cmd == "uci":
            self._send("id name PythonChessEngine")
            self._send("id author CustomChessAI")
            self._send("option name OwnBook type check default true")
            self._send("uciok")
        elif cmd == "isready":
            self._send("readyok")
        elif cmd == "ucinewgame":
            self._stop_search()
            self._board.reset()
            self._engine.clear_cache()
        elif cmd == "position":
            self._handle_position(tokens[1:])
        elif cmd == "go":
            self._handle_go(tokens[1:])
        elif cmd == "stop":
            self._stop_search()
        elif cmd == "quit":
            self._stop_search()
            self._running = False
        elif cmd == "setoption":
            self._handle_setoption(tokens[1:])

    def _handle_setoption(self, args: list[str]) -> None:
        if "OwnBook" in args and "value" in args:
            idx = args.index("value")
            if idx + 1 < len(args):
                self._engine.use_opening_book = args[idx + 1].lower() == "true"

    def _handle_position(self, args: list[str]) -> None:
        if not args:
            return
        idx = 0
        if args[0] == "startpos":
            self._board.reset()
            idx = 1
        elif args[0] == "fen":
            moves_idx = args.index("moves") if "moves" in args else len(args)
            fen_str = " ".join(args[1:moves_idx])
            self._board.load_fen(fen_str)
            idx = moves_idx

        if idx < len(args) and args[idx] == "moves":
            for move_uci in args[idx + 1 :]:
                self._board.make_move(move_uci)

    def _handle_go(self, args: list[str]) -> None:
        self._stop_search()
        self._stop_event.clear()

        depth: int | None = None
        movetime: int | None = None
        wtime: int | None = None
        btime: int | None = None
        winc = 0
        binc = 0
        movestogo: int | None = None
        infinite = False

        i = 0
        while i < len(args):
            tok = args[i]
            if tok == "depth" and i + 1 < len(args):
                depth = int(args[i + 1])
                i += 2
            elif tok == "movetime" and i + 1 < len(args):
                movetime = int(args[i + 1])
                i += 2
            elif tok == "wtime" and i + 1 < len(args):
                wtime = int(args[i + 1])
                i += 2
            elif tok == "btime" and i + 1 < len(args):
                btime = int(args[i + 1])
                i += 2
            elif tok == "winc" and i + 1 < len(args):
                winc = int(args[i + 1])
                i += 2
            elif tok == "binc" and i + 1 < len(args):
                binc = int(args[i + 1])
                i += 2
            elif tok == "movestogo" and i + 1 < len(args):
                movestogo = int(args[i + 1])
                i += 2
            elif tok == "infinite":
                infinite = True
                i += 1
            else:
                i += 1

        time_limit = (
            None
            if infinite
            else TimeManager.allocate_time(
                self._board.turn,
                wtime_ms=wtime,
                btime_ms=btime,
                winc_ms=winc,
                binc_ms=binc,
                movestogo=movestogo,
                movetime_ms=movetime,
            )
        )
        max_depth = depth if depth is not None else (8 if infinite or time_limit else 4)
        snapshot = self._board.copy()

        def _worker() -> None:
            res = self._engine.select_move(
                snapshot,
                depth=max_depth,
                time_limit_seconds=time_limit,
                stop_event=self._stop_event,
            )
            # UCI score cp is from side-to-move's perspective
            cp = res.score if snapshot.turn == chess.WHITE else -res.score
            time_ms = int(res.duration_seconds * 1000)
            pv_str = " ".join(m.uci() for m in res.pv) if res.pv else ""
            info = (
                f"info depth {res.depth} score cp {cp} nodes {res.nodes_searched} "
                f"nps {int(res.nodes_per_second)} time {time_ms}"
            )
            if pv_str:
                info += f" pv {pv_str}"
            self._send(info)
            best = res.best_move.uci() if res.best_move else "0000"
            self._send(f"bestmove {best}")

        self._search_thread = threading.Thread(target=_worker, daemon=True)
        self._search_thread.start()

    def _stop_search(self) -> None:
        if self._search_thread is not None and self._search_thread.is_alive():
            self._stop_event.set()
            self._search_thread.join(timeout=2.0)

    def _send(self, message: str) -> None:
        with self._write_lock:
            self._out.write(message + "\n")
            self._out.flush()
