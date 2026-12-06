# Design and Implementation of a Modular Python Chess Engine with Alpha-Beta Search and Positional Evaluation

## 1. Abstract
This project presents the design, implementation, and empirical evaluation of a modular chess engine written in Python 3.12+. While FIDE rule enforcement and bitboard state representation are encapsulated using `python-chess`, all game-tree search, pruning, caching, move ordering, and heuristic evaluation algorithms are custom-built. The engine progresses from a deterministic Minimax baseline to Negamax Alpha-Beta Pruning, Principal Variation Search (PVS), Quiescence Search, MVV-LVA/Killer/History Move Ordering, Zobrist-keyed Transposition Tables, Iterative Deepening, and an explainable phase-tapered positional evaluator. A decoupled Pygame desktop application and Universal Chess Interface (UCI) adapter support Human vs. AI, Human vs. Human, opening book play, and FEN/PGN workflows. Automated verification via `pytest` achieves 76/76 passing tests, including Perft move-generation checks and vertical-mirror evaluation symmetry. Benchmarks demonstrate up to a 97.3% node reduction and 26.5× speedup over unpruned Minimax at depth 3.

---

## 2. Introduction
Chess is a deterministic, two-player, zero-sum game of perfect information with an average branching factor of $b \approx 35$ and an estimated game-tree complexity of $10^{120}$ (Shannon's number). Exhaustive search is computationally infeasible, making heuristic evaluation and selective game-tree pruning central problems in classical Artificial Intelligence.

---

## 3. Problem Statement
Develop a maintainable, testable, and playable Python chess engine from scratch in terms of AI decision-making, without delegating move selection to external engines such as Stockfish, while maintaining responsive desktop GUI performance and verifiable rule correctness.

---

## 4. Objectives
1. Encapsulate FIDE rules, move validation, FEN/PGN serialization, and undo/redo state management.
2. Implement pure Minimax as a correctness baseline and optimize it using Alpha-Beta Pruning, Move Ordering, Iterative Deepening, Transposition Tables, PVS, and Quiescence Search.
3. Build a symmetric, phase-tapered positional evaluation system combining Material, Piece-Square Tables, Pawn Structure, King Safety, Mobility, and Piece Activity.
4. Deliver a non-blocking Pygame GUI (PvAI and PvP) and a UCI-compatible protocol interface.
5. Validate correctness and performance through Perft, tactical, symmetry, and benchmark suites.

---

## 5. Literature Review
Classical computer chess builds on foundational game-tree search and evaluation principles:
- **Claude Shannon (1950)** introduced Type-A (fixed-depth brute force) and Type-B (selective/quiescent) search strategies along with static evaluation functions.
- **John McCarthy / Arthur Samuel / Allen Newell, J.C. Shaw, and Herbert Simon (1958)** formalized Minimax and early Alpha-Beta pruning concepts.
- **Donald Knuth and Ronald Moore (1975)** proved Alpha-Beta's optimal $O(b^{d/2})$ complexity under ideal move ordering.
- **Albert Zobrist (1970)** introduced incremental XOR-based hashing (Zobrist hashing) for O(1) Transposition Table indexing.
- **Alexander Reinefeld (1983)** formalized Principal Variation Search (NegaScout) to tighten search windows around the expected best move.

---

## 6. System Requirements
- **Software:** Python 3.12+, `python-chess`, `pygame` 2.6+, `pytest`, Git.
- **Hardware:** Standard multi-core x86_64/ARM64 CPU, $\ge 2$ GB RAM, 1280×720+ display for GUI.

---

## 7. Proposed Methodology
An iterative, phase-by-phase software engineering methodology was followed:
1. Architecture & SRS specification.
2. Core board/rules wrapper + unit tests.
3. Material evaluation + pure Minimax baseline.
4. Incremental search optimizations verified against Minimax equivalence.
5. Tapered positional evaluation verified for vertical-mirror symmetry.
6. Non-blocking Pygame GUI + background worker thread.
7. Advanced features (5 difficulty levels, TimeManager, PGN Opening Book, Engine Analysis, PvP, UCI).
8. Perft, QA, and `tracemalloc` benchmarking.

---

## 8. System Architecture
The system uses a strict layered architecture separating `core/` (rules), `evaluation/` (heuristics), `search/` (tree search & caching), `controller/` (match orchestration & threading), `gui/` (Pygame rendering), and `uci/` (text protocol). Full module diagrams are documented in [architecture.md](architecture.md).

---

## 9. Implementation
- **Core:** `ChessBoard`, `ChessRules`, `MoveGenerator`.
- **Evaluation:** `MaterialEvaluator`, `PieceSquareEvaluator`, `PawnStructureEvaluator`, `KingSafetyEvaluator`, `MobilityEvaluator`, `PieceActivityEvaluator`, `AdvancedEvaluator`.
- **Search:** `MinimaxSearch`, `AlphaBetaSearch`, `MoveOrderer`, `TranspositionTable`, `IterativeDeepeningSearch`, `TimeManager`, `OpeningBook`, `SearchManager`.
- **UI & Protocol:** `GameController`, `ChessApp`, `ChessRenderer`, `PieceRenderer`, `UCIEngine`.

---

## 10. Testing
All 76 automated tests in `tests/` pass (`6.36s`), covering:
- Perft node counts (Starting position depths 1–3: `20`, `400`, `8,902`; Kiwipete depths 1–2: `48`, `2,039`; Position 3 depths 1–3: `14`, `191`, `2,812`).
- Special FIDE rules, mate-in-1/2 puzzles, knight fork tactics, Alpha-Beta vs. Minimax equivalence, TT bound & capacity checks, vertical-mirror evaluation symmetry, headless Pygame GUI interactions, and UCI `go`/`stop` execution.

---

## 11. Results
On the Tactical Middlegame position at Depth 3 (un-traced):
- **Minimax:** `62,795` nodes in `7.5201s` (`8,350` NPS).
- **Alpha-Beta:** `10,194` nodes in `1.3422s` (83.8% node reduction).
- **Alpha-Beta + Move Ordering:** `1,699` nodes in `0.2837s` (97.3% node reduction, 26.5× speedup).
- **Fully Optimized (with Quiescence Search):** `9,593` nodes in `1.6002s`, resolving horizon exchanges from `+90` to `0`.
- **Peak Memory (`tracemalloc`):** `18.2 KB – 76.6 KB` across all configurations.

---

## 12. Limitations
1. Pure-Python execution (~4.5k–8.7k NPS) limits practical real-time search to 3–4 plies in complex middlegames.
2. Time/stop checks occur every 1,024 nodes, introducing minor millisecond overshoot.
3. Static MVV-LVA is used rather than Static Exchange Evaluation (SEE).

---

## 13. Future Scope
- Null-Move Pruning and Late Move Reductions (LMR).
- Automated Texel tuning or NNUE evaluation.
- Cython/C++ extension module for hot evaluation/search loops.
- Syzygy endgame tablebase support.

---

## 14. Conclusion
The project successfully demonstrates a complete, cleanly architected Python chess engine whose custom AI, evaluation heuristics, GUI, and UCI interface are rigorously verified by automated tests and reproducible benchmarks.

---

## 15. References
1. Shannon, C. E. (1950). *Programming a Computer for Playing Chess*. Philosophical Magazine, 41(314).
2. Knuth, D. E., & Moore, R. W. (1975). *An Analysis of Alpha-Beta Pruning*. Artificial Intelligence, 6(4), 293–326.
3. Zobrist, A. L. (1970). *A New Hashing Method with Application for Game Playing*. Technical Report #88, University of Wisconsin.
4. Reinefeld, A. (1983). *An Improvement to the Scout Tree Search Algorithm*. ICCA Journal, 6(4), 4–14.
5. `python-chess` Documentation — https://python-chess.readthedocs.io/
6. `pygame` Documentation — https://www.pygame.org/docs/
