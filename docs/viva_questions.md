# Academic Viva Preparation — 32 Technical Questions & Answers

## Python Architecture & Object-Oriented Programming

**Q1. How is separation of concerns enforced in this project?**  
A: The codebase is partitioned into independent layers: `core/` (rules & board), `evaluation/` (heuristics), `search/` (tree search & caching), `controller/` (turn loop & threading), and `gui/` / `uci/` (presentation). Neither `core/` nor `search/` imports `pygame`.

**Q2. Why wrap `python-chess` inside `ChessBoard` instead of using `chess.Board` everywhere?**  
A: Encapsulating `python-chess` behind `ChessBoard` isolates external library details, adds redo stacks and validated FEN/PGN helpers, and allows replacing the board backend without modifying search or GUI code.

**Q3. How is polymorphism/inheritance used in the evaluation module?**  
A: `PositionEvaluator` defines the base `evaluate(board)` and `evaluate_for_side(board)` interface (material-only baseline), and `AdvancedEvaluator` extends it to combine six independent evaluator objects using configurable `EvaluationWeights`.

**Q4. Why are `SearchConfig` and `EvaluationWeights` implemented as frozen dataclasses?**  
A: `frozen=True` guarantees immutability during search, prevents accidental state mutation across threads, and provides clean `__post_init__` validation.

**Q5. How does the GUI avoid freezing during AI search?**  
A: `GameController.request_ai_move()` clones the board (`board.copy()`) and runs `engine.select_move()` in a daemon `threading.Thread`, pushing the `SearchResult` into a thread-safe `queue.Queue` polled by Pygame's main loop.

**Q6. What prevents stale AI moves if the user restarts mid-search?**  
A: `GameController` increments `_game_generation` on `new_game()` / `import_fen()` and discards any queued AI result whose generation tag does not match.

---

## Chess Rules & Board Representation

**Q7. How does `python-chess` represent the board internally?**  
A: Using 64-bit integer **bitboards** (one bitboard per piece type and color), enabling $O(1)$ bitwise attack, check, and occupancy queries.

**Q8. How are *en passant* and castling rights preserved during `make_move` and `undo_move`?**  
A: `chess.Board.push()` snapshots castling rights, *en passant* square, half-move clock, and captured piece onto an internal state stack; `pop()` restores them in $O(1)$ time.

**Q9. What is Perft, and why did you run it?**  
A: Perft (Performance Test) counts all leaf nodes at a fixed depth from a position and compares against known exact values (e.g., 20, 400, 8,902 from the starting position) to verify legal move generation, castling, *en passant*, and promotions.

**Q10. How are draw conditions detected?**  
A: `ChessRules` checks stalemate, insufficient material, threefold repetition (`is_repetition(3)`), fifty-move rule (`can_claim_fifty_moves()`), fivefold repetition, and seventyfive-move rule.

---

## Minimax, Recursion & Alpha-Beta Pruning

**Q11. What is the Minimax algorithm?**  
A: A recursive game-tree search for two-player zero-sum games where the maximizing player selects the highest-scoring child and the minimizing player selects the lowest-scoring child.

**Q12. How does Negamax simplify Minimax?**  
A: Using the zero-sum identity $\max(a, b) = -\min(-a, -b)$, Negamax evaluates every node from the current side-to-move's perspective and negates the child score, eliminating separate max/min branches.

**Q13. Why is checkmate scored as `-(MATE_SCORE - ply)` instead of a constant?**  
A: Subtracting `ply` makes mate scores distance-sensitive: the winning side prefers shorter checkmates (e.g., mate in 1 = `99,999` > mate in 2 = `99,997`), and the losing side prefers delaying forced mates.

**Q14. What is Alpha-Beta Pruning, and what do $\alpha$ and $\beta$ represent?**  
A: $\alpha$ is the best score the maximizing side is already guaranteed; $\beta$ is the best score the minimizing side is already guaranteed. When $\alpha \ge \beta$, the remaining siblings cannot affect the root decision and are pruned.

**Q15. Does Alpha-Beta Pruning change the final Minimax result?**  
A: No. At a fixed depth without Quiescence/TT approximations, Alpha-Beta returns the exact same minimax value—verified by our `TestAlphaBetaEquivalence` suite.

**Q16. What is Principal Variation Search (PVS)?**  
A: After searching the first (expected best) move with a full window $[-\beta, -\alpha]$, PVS searches remaining moves with a zero-width null window $[-\alpha - 1, -\alpha]$ to prove they are worse, only re-searching with the full window if a move fails high.

---

## Time & Space Complexity

**Q17. What are the time and space complexities of Minimax?**  
A: Time $O(b^d)$ where $b \approx 35$ is the branching factor and $d$ is depth; Space $O(d)$ for the recursion call stack.

**Q18. What is the best-case time complexity of Alpha-Beta Pruning?**  
A: $O(b^{d/2})$ under optimal move ordering, effectively doubling the reachable search depth for the same node budget.

**Q19. Why is the time complexity of Move Ordering $O(M \log M)$ per node?**  
A: Each node scores $M$ legal moves ($M \approx 35$) and sorts them using Python's Timsort in $O(M \log M)$ time.

**Q20. What is the space complexity of the Transposition Table?**  
A: $O(\min(N, \text{max\_size}))$, bounded by `max_size` (default `100,000` entries) with oldest-entry eviction to prevent unbounded memory growth.

---

## Evaluation Functions

**Q21. Why is the King's material value set to `0`?**  
A: Kings cannot be captured; king survival and checkmate are handled by terminal-node scoring (`MATE_SCORE`) and `KingSafetyEvaluator`.

**Q22. What is tapered evaluation, and why use two King Piece-Square Tables?**  
A: In the opening/middlegame, the king must stay sheltered behind pawns (`g1`/`c1`); in the endgame, the king becomes an active fighting piece and should centralize (`e4`/`d4`). Tapered evaluation smoothly interpolates between `KING_MIDDLEGAME_PST` and `KING_ENDGAME_PST` using non-pawn material phase.

**Q23. How does `MobilityEvaluator` avoid slowing down search?**  
A: Instead of calling full legal move generation at every leaf, it uses $O(1)$ bitboard attack masks (`raw.attacks(sq) & ~friendly_occ`) per piece.

**Q24. How do you verify that an evaluation function has no color bias?**  
A: By vertically mirroring the board and swapping colors (`board.raw_board.mirror()`) and asserting `evaluator.evaluate(board) == -evaluator.evaluate(mirrored_board)` to the exact centipawn.

---

## Transposition Tables & Search Optimizations

**Q25. What is Zobrist Hashing?**  
A: A 64-bit hash computed by XORing random keys for each `(piece, square)` pair, side-to-move, castling rights, and *en passant* file, enabling $O(1)$ Transposition Table lookups.

**Q26. Why does the Transposition Table store `EXACT`, `LOWERBOUND`, and `UPPERBOUND` flags?**  
A: Alpha-Beta cutoffs only establish bounds (a beta-cutoff means `score >= beta`, i.e. `LOWERBOUND`; failing low means `score <= alpha`, i.e. `UPPERBOUND`). Only scores strictly inside $(\alpha, \beta)$ are `EXACT`.

**Q27. Why must draw/repetition checks happen before Transposition Table lookup?**  
A: A position's score depends on move history if it is a repetition draw. Checking `is_repetition(2)` and `is_draw()` before TT lookup prevents stale non-zero scores from masking a repetition draw.

**Q28. What is the Horizon Effect, and how does Quiescence Search solve it?**  
A: Stopping search at a fixed depth right after an unresolved capture misjudges material (e.g., Queen takes defended pawn and stops). Quiescence Search extends capture chains at depth 0 until a quiet position is reached.

**Q29. Why does Iterative Deepening often run *faster* than searching directly to depth $D$?**  
A: Although shallow iterations repeat work (~15% overhead), each iteration populates the Transposition Table and Move Ordering for the next depth, drastically improving Alpha-Beta pruning at depth $D$.

---

## AI Limitations & Performance Optimization

**Q30. What is MVV-LVA move ordering?**  
A: *Most Valuable Victim – Least Valuable Attacker*: prioritizes captures where a low-value piece captures a high-value piece (e.g., Pawn takes Queen before Queen takes Pawn).

**Q31. What are the main limitations of a pure-Python chess engine?**  
A: Python's interpreter overhead limits raw throughput to ~4.5k–8.7k NPS (vs. millions in C/C++), capping real-time search at 3–4 plies in complex middlegames.

**Q32. Why should we not claim an Elo rating without formal testing?**  
A: Elo ratings are statistical measures derived from playing hundreds of timed games against calibrated opponents (e.g., via BayesElo/Ordo); search depth alone does not determine an Elo rating.
