# System Architecture

## 1. Architectural Overview

The Python Chess Engine follows a **layered, dependency-inverted architecture**. Chess rules are encapsulated inside `core/`, AI decision-making is isolated in `evaluation/` and `search/`, match orchestration lives in `controller/`, and presentation is handled by `gui/` or `uci/`.

```text
+-------------------------------------------------------------------+
|                   Presentation Layer (gui/ | uci/)                |
|        ChessApp (Pygame)        |         UCIEngine (stdio)       |
+----------------+----------------+----------------+----------------+
                 |                                 |
                 v                                 v
+---------------------------------+   +-----------------------------+
| GameController (controller/)    |   |   ChessEngine (engine.py)   |
| - PvAI / PvP Turn Loop          |-->| - OpeningBook (optional)    |
| - Async AI Thread + Queue       |   | - SearchManager             |
| - Timers, Undo, FEN/PGN I/O     |   | - AdvancedEvaluator         |
+----------------+----------------+   +--------------+--------------+
                 |                                   |
                 v                                   v
+---------------------------------+   +-----------------------------+
|      Core Layer (core/)         |   | Search & Eval (search/eval) |
| - ChessBoard (python-chess)     |   | - AlphaBeta / Minimax       |
| - ChessRules (check/mate/draws) |<--| - IterativeDeepening + TT   |
| - MoveGenerator (legal/captures)|   | - MoveOrderer + TimeManager |
+---------------------------------+   +-----------------------------+
```

---

## 2. Module Descriptions

### 2.1 Core Layer (`src/chess_engine/core/`)
- **`ChessBoard` (`board.py`):** Wraps `chess.Board` to provide FEN loading/export, PGN export/replay (`to_pgn`, `from_pgn`), `make_move`, `undo_move`, `redo_move`, 64-bit Polyglot Zobrist hashing (`zobrist_hash`), and deep cloning (`copy()`) for thread-safe search.
- **`ChessRules` (`rules.py`):** Stateless evaluator for `is_check`, `is_checkmate`, `is_stalemate`, `is_insufficient_material`, `is_threefold_repetition`, `is_fifty_move_rule`, `is_draw`, `get_status() -> GameStatus`, and `get_winner()`.
- **`MoveGenerator` (`movegen.py`):** Generates legal moves, capture-only moves (for Quiescence search), checking moves, and provides UCI/SAN parsing and move classification (`is_capture`, `is_en_passant`, `is_castling`, `is_promotion`, `gives_check`).

### 2.2 Evaluation Layer (`src/chess_engine/evaluation/`)
- **`MaterialEvaluator` (`material.py`) & `PositionEvaluator` (`evaluator.py`):** Baseline centipawn material evaluator (`P=100, N=320, B=330, R=500, Q=900, K=0`) with `evaluate_for_side()` for Negamax.
- **`game_phase.py`:** Computes continuous middlegame phase factor $\in [0.0, 1.0]$ from non-pawn material (`MAX_PHASE = 24`) and classifies `OPENING`, `MIDDLEGAME`, `ENDGAME`.
- **`PieceSquareEvaluator` (`pst.py`):** 8×8 Piece-Square Tables with smooth interpolation between `KING_MIDDLEGAME_PST` and `KING_ENDGAME_PST`.
- **`PawnStructureEvaluator` (`pawn_structure.py`):** Evaluates doubled, isolated, backward, connected, and rank-scaled passed pawns.
- **`KingSafetyEvaluator` (`king_safety.py`):** Evaluates pawn shield, open/semi-open files near the king, and 3×3 king-zone attacking pressure scaled by middlegame phase.
- **`MobilityEvaluator` (`mobility.py`):** Bitboard pseudo-mobility (`raw.attacks(sq)`) weighted by piece type plus central square control (`d4, d5, e4, e5`).
- **`PieceActivityEvaluator` (`piece_activity.py`):** Evaluates bishop pair, open/semi-open file rooks, connected rooks, and pawn-supported knight outposts.
- **`AdvancedEvaluator` (`evaluator.py`):** Combines all six evaluators with `EvaluationWeights` and provides `explain(board)` for component-level transparency.

### 2.3 Search Layer (`src/chess_engine/search/`)
- **`MinimaxSearch` (`minimax.py`):** Pure recursive Minimax baseline with distance-sensitive checkmate scoring (`MATE_SCORE - ply`).
- **`AlphaBetaSearch` (`alphabeta.py`):** Negamax Alpha-Beta pruning with Principal Variation Search (PVS), Quiescence Search (`_quiescence`), TT integration, repetition-safe draw checks, and timeout/`stop_event` polling.
- **`MoveOrderer` (`move_ordering.py`):** Orders moves by TT hint, promotions, MVV-LVA captures, Killer Moves, History Heuristic, and checks.
- **`TranspositionTable` (`transposition.py`):** Bounded Zobrist hash table storing `EXACT`, `LOWERBOUND`, and `UPPERBOUND` entries with mate-score ply normalization.
- **`IterativeDeepeningSearch` (`iterative.py`):** Sequential depth 1..N search preserving the last completed iteration on timeout or external stop.
- **`TimeManager` (`time_manager.py`):** Clock-based per-move time allocation (`wtime`/`btime`/`winc`/`binc`/`movestogo`/`movetime`).
- **`OpeningBook` (`opening_book.py`):** Optional PGN-backed Zobrist opening book with weighted-random legal move selection.
- **`SearchManager` (`manager.py`):** Orchestrates search configuration, telemetry (`SearchResult`), and Principal Variation extraction.

### 2.4 Application, GUI & UCI Layers
- **`ChessEngine` (`engine.py`):** High-level facade for `select_move`, `analyze`, and `evaluate_position`.
- **`GameController` (`controller/game_controller.py`):** Manages PvAI/PvP turn flow, dual timers, undo, FEN/PGN I/O, and background AI worker thread + `queue.Queue` synchronization.
- **`gui/` (`app.py`, `renderer.py`, `pieces.py`, `theme.py`):** Pygame desktop UI with procedural vector pieces, Main Menu, Game Screen, Move History, and modals.
- **`UCIEngine` (`uci/protocol.py`):** Standard UCI command loop over `stdin`/`stdout`.
