# Python Chess Engine

A modular, object-oriented Python chess engine featuring a custom Alpha-Beta AI search, tapered positional evaluation, Universal Chess Interface (UCI) support, and a Pygame desktop GUI.

---

## Project Overview & Problem Statement

Building a chess engine requires balancing two competing demands: **exact rule compliance** across edge cases (castling rights, *en passant*, promotions, repetition draws) and **efficient game-tree search** under an exponential branching factor ($b \approx 35$). While `python-chess` provides reliable FIDE rule enforcement, all decision-making intelligence—search, pruning, move ordering, caching, and heuristic evaluation—is implemented from scratch in Python.

## Objectives

- Encapsulate FIDE chess rules, FEN/PGN serialization, and undo/redo state management.
- Implement a custom game-tree search engine progressing from pure Minimax to Alpha-Beta Pruning, Move Ordering, Iterative Deepening, Transposition Tables, Principal Variation Search, and Quiescence Search.
- Design an explainable, symmetric, phase-tapered positional evaluation system.
- Deliver a responsive, non-blocking Pygame desktop application supporting Player vs. AI and Player vs. Player gameplay.
- Provide UCI protocol compatibility, automated `pytest` verification, and reproducible benchmarks.

---

## Features

- **Core Rules (`core/`):** Legal move generation, castling, *en passant*, promotion, checkmate/stalemate/draw detection, FEN & PGN import/export, Perft-verified move generation.
- **Custom AI Search (`search/`):**
  - Baseline recursive Minimax (`MinimaxSearch`)
  - Negamax Alpha-Beta Pruning + Principal Variation Search (PVS) + Quiescence Search (`AlphaBetaSearch`)
  - Move Ordering: TT hint, promotions, MVV-LVA captures, Killer Moves, History Heuristic (`MoveOrderer`)
  - Zobrist-keyed Transposition Table with `EXACT` / `LOWERBOUND` / `UPPERBOUND` bounds and mate-ply normalization (`TranspositionTable`)
  - Iterative Deepening with clock-based `TimeManager` and external `stop` interruption
  - Optional PGN-based `OpeningBook`
- **Advanced Evaluation (`evaluation/`):**
  - Material balance, middlegame/endgame Piece-Square Tables, Game Phase detection, Pawn Structure, King Safety, Bitboard Mobility, and Piece Activity with configurable weights and `explain(board)` breakdowns.
- **Desktop GUI (`gui/`):**
  - Main menu (PvAI / PvP, White / Black, 5 difficulty levels: Beginner to Expert)
  - 8×8 board with procedural vector pieces, legal move dots/rings, last-move & check highlights
  - Move history panel, dual timers, AI thinking indicator, promotion & restart confirmation modals
  - Background worker thread for AI search so the UI never freezes
- **UCI Protocol (`uci/`):** Supports `uci`, `isready`, `ucinewgame`, `setoption`, `position`, `go`, `stop`, and `quit`.

---

## Technology Stack

- **Language:** Python 3.12+
- **Board & Rules:** `python-chess`
- **GUI:** `pygame` (2.6.1)
- **Testing:** `pytest`
- **Version Control:** Git

---

## Architecture

```text
Pygame GUI (gui/) ──► GameController (controller/) ──► ChessEngine (engine.py)
                            │                                  │
                            ▼                                  ▼
                  Core Layer (core/)                 Search & Evaluation
              ChessBoard / Rules / MoveGen      (search/ + evaluation/)
```

See [docs/architecture.md](docs/architecture.md) and [docs/algorithms.md](docs/algorithms.md) for full technical details, and [docs/academic_report.md](docs/academic_report.md) for the formal CSE project report.

---

## Installation & Execution

```powershell
# 1. Clone and enter the project directory
git clone <your-repo-url>
cd "Chess engine"

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Launch the Pygame GUI
$env:PYTHONPATH="src;."
python -m chess_engine.main
```

### Running Tests & Benchmarks

```powershell
# Run all 76 automated tests (unit, Perft, symmetry, integration, headless GUI, UCI)
.\.venv\Scripts\python.exe -m pytest

# Run A–E search optimization benchmarks
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe benchmarks\benchmark_search.py

# Run in UCI mode
$env:PYTHONPATH="src;."
.\.venv\Scripts\python.exe -c "from chess_engine.uci import UCIEngine; UCIEngine().run()"
```

---

## Screenshots

| Main Menu | Chessboard & Legal Highlights | Human vs AI & Move History |
| :---: | :---: | :---: |
| ![Main Menu](docs/screenshots/main_menu.png) | ![Legal Highlights](docs/screenshots/legal_highlights.png) | ![Gameplay](docs/screenshots/gameplay_move_history.png) |

---

## Benchmark Results

Measured on **Tactical Middlegame (Depth 3)** (Python 3.12.3, Windows 11, AMD64):

| Configuration | Nodes | Un-traced NPS | Un-traced Time (s) | Peak Memory (KB) |
| :--- | ---: | ---: | ---: | ---: |
| A. Minimax | 62,795 | 8,350 | 7.5201 | 19.8 |
| B. Alpha-Beta | 10,194 | 7,595 | 1.3422 | 20.1 |
| C. Alpha-Beta + Move Ordering | 1,699 | 5,990 | 0.2837 | 24.6 |
| D. Iterative Deepening + TT | 1,858 | 4,418 | 0.4205 | 56.9 |
| E. Fully Optimized (ID+TT+Order+K/H+PVS+Q) | 9,593 | 5,995 | 1.6002 | 62.9 |

*(Config C achieves a **97.3% node reduction** and **26.5× speedup** over Minimax; Config E adds Quiescence Search to resolve tactical captures and eliminate the horizon effect.)*

---

## Future Improvements

- NNUE or tapered Texel-tuned evaluation weights.
- Null-Move Pruning and Late Move Reductions (LMR) for deeper search.
- Compiled Cython/Rust extension for hot bitboard evaluation loops.
- Syzygy endgame tablebase probing.

---

## License

This project is licensed under the [MIT License](LICENSE).
