# Algorithm Documentation

## 1. Minimax (and Negamax Formulation)

### Working Principle
Minimax models chess as a two-player zero-sum game. The maximizing player (White) chooses the move leading to the highest backed-up value, while the minimizing player (Black) chooses the move leading to the lowest value. Negamax simplifies this by always evaluating from the side-to-move's perspective using $\max(a, b) = -\min(-a, -b)$.

### Pseudocode
```text
function Minimax(board, depth, ply):
    if is_checkmate(board): return -(MATE_SCORE - ply) if white_to_move else +(MATE_SCORE - ply)
    if is_draw(board):      return 0
    if depth == 0:          return evaluate(board)
    best = -INF if white_to_move else +INF
    for move in legal_moves(board):
        make_move(board, move)
        score = Minimax(board, depth - 1, ply + 1)
        undo_move(board)
        best = max(best, score) if white_to_move else min(best, score)
    return best
```

### Complexity, Advantages & Limitations
- **Time:** $O(b^d)$ where $b \approx 35$ and $d$ is depth. **Space:** $O(d)$.
- **Advantage:** Simple, exact, and serves as a deterministic correctness baseline.
- **Limitation:** Exponential blowup makes depths $\ge 4$ impractical without pruning.

---

## 2. Alpha-Beta Pruning & Principal Variation Search (PVS)

### Working Principle
Alpha-Beta maintains a window $[\alpha, \beta]$ representing the minimum score the maximizing side is guaranteed ($\alpha$) and the maximum score the minimizing side will allow ($\beta$). If a move produces `score >= beta`, the opponent already has a better alternative earlier in the tree, so remaining siblings are pruned. PVS assumes the first ordered move is the Principal Variation and tests subsequent moves with a zero-width window $(-\alpha - 1, -\alpha)$, only re-searching with $(-\beta, -\alpha)$ if a move fails high.

### Complexity, Advantages & Limitations
- **Time:** Best case $O(b^{d/2})$ (doubles reachable depth), worst case $O(b^d)$. **Space:** $O(d)$.
- **Advantage:** Mathematically preserves the exact Minimax value while pruning 83%–97% of nodes in practice.
- **Limitation:** Pruning efficiency depends heavily on move ordering.

---

## 3. Move Ordering

### Working Principle
Alpha-Beta achieves near-optimal pruning only when strong moves are examined first. `MoveOrderer` scores moves in priority tiers:
1. **Transposition Table Hint:** `1,000,000`
2. **Pawn Promotions:** `900,000 + PIECE_VALUES[promo]`
3. **Captures (MVV-LVA):** `100,000 + 10 * victim_value - attacker_value` (e.g., `PxQ` before `QxP`)
4. **Killer Moves:** `50,000` / `40,000` (quiet moves that caused beta-cutoffs at the same ply)
5. **History Heuristic & Checks:** Up to `30,000` for historically successful quiet moves + `5,000` for checks.

### Complexity
- **Time:** $O(M \log M)$ per node where $M$ is the number of legal moves ($\approx 35$).
- **Limitation:** Static MVV-LVA does not perform full Static Exchange Evaluation (SEE) on defended squares (handled instead by Quiescence Search).

---

## 4. Quiescence Search

### Working Principle
Stopping search at a fixed depth right after a capture creates the **horizon effect** (e.g., capturing a defended pawn and stopping before the recapture). Quiescence Search extends leaf nodes over capture moves (`MoveGenerator.get_captures`) using a stand-pat evaluation until a quiet position is reached (capped at depth 8).

### Advantages & Limitations
- **Advantage:** Eliminates tactical horizon blunders at shallow depths.
- **Limitation:** Increases leaf node count in sharp tactical positions.

---

## 5. Iterative Deepening & Time Management

### Working Principle
Instead of searching directly to depth $D$, `IterativeDeepeningSearch` searches $d = 1, 2, \dots, D$ sequentially. Each completed iteration populates the Transposition Table and Move Ordering for the next. `TimeManager` allocates per-move budgets from `movetime` or `wtime/btime/winc/binc/movestogo`, and `AlphaBetaSearch` polls the deadline and `stop_event` every 1,024 nodes.

### Advantages & Limitations
- **Advantage:** Guarantees a valid move from the last completed depth on timeout or UCI `stop`.
- **Limitation:** Polling every 1,024 nodes can cause a few milliseconds of budget overshoot.

---

## 6. Transposition Tables (Zobrist Hashing)

### Working Principle
Identical positions reached via different move orders (transpositions) share a 64-bit Polyglot Zobrist hash. `TranspositionTable` caches `(key, depth, score, flag, best_move)` with `EXACT`, `LOWERBOUND`, and `UPPERBOUND` flags, normalizing mate scores by `ply` on store/probe and checking draw/repetition rules *before* table lookup.

### Complexity & Limitations
- **Time:** $O(1)$ average lookup. **Space:** Bounded to `max_size` entries (`100,000` default) with oldest-entry eviction.
- **Limitation:** Theoretical 64-bit hash collision probability (negligible in practice).

---

## 7. Position Evaluation

### Working Principle
`AdvancedEvaluator` computes a symmetric, explainable centipawn score from White's perspective by combining:
1. **Material** (`P=100, N=320, B=330, R=500, Q=900`)
2. **Piece-Square Tables** (with phase-tapered `KING_MIDDLEGAME_PST` / `KING_ENDGAME_PST`)
3. **Pawn Structure** (doubled, isolated, backward, connected, passed)
4. **King Safety** (pawn shield, open/semi-open files, 3×3 king-zone attackers, scaled by middlegame phase)
5. **Mobility** (fast bitboard attack counts + center control)
6. **Piece Activity** (bishop pair, open-file rooks, connected rooks, knight outposts)

### Complexity
- **Time:** $O(P)$ where $P \le 32$ is the number of pieces on the board.
