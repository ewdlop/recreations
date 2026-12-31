import time

from ..util import in_bounds, pick_best, time_budget

DIRS = [(0, 1), (1, 0), (1, 1), (1, -1)]
FILES = "ABCDEFGHJKLMNOPQRST"


def empty_board(size):
    return [[None] * size for _ in range(size)]


def count_dir(board, r, c, dr, dc, color):
    n = 0
    nr, nc = r + dr, c + dc
    size = len(board)
    while in_bounds(nr, nc, size, size) and board[nr][nc] == color:
        n += 1
        nr += dr
        nc += dc
    return n


def winner_at(board, r, c, color, need=5):
    for dr, dc in DIRS:
        total = 1 + count_dir(board, r, c, dr, dc, color) + count_dir(board, r, c, -dr, -dc, color)
        if total >= need:
            return True
    return False


def line_score(board, r, c, dr, dc, color, need=5):
    count = 1
    open_ends = 0
    size = len(board)
    nr, nc = r + dr, c + dc
    while in_bounds(nr, nc, size, size) and board[nr][nc] == color:
        count += 1
        nr += dr
        nc += dc
    if in_bounds(nr, nc, size, size) and not board[nr][nc]:
        open_ends += 1
    nr, nc = r - dr, c - dc
    while in_bounds(nr, nc, size, size) and board[nr][nc] == color:
        count += 1
        nr -= dr
        nc -= dc
    if in_bounds(nr, nc, size, size) and not board[nr][nc]:
        open_ends += 1
    if count >= need:
        return 100000
    table = {
        5: {(4, 2): 12000, (4, 1): 2500, (3, 2): 1200, (3, 1): 180, (2, 2): 80, (2, 1): 12},
        6: {(5, 2): 18000, (5, 1): 6000, (4, 2): 2200, (4, 1): 500, (3, 2): 220, (3, 1): 40, (2, 2): 18},
    }
    return table[need].get((count, open_ends), 2 if open_ends else 0)


def evaluate_point(board, r, c, color, need=5):
    foe = "w" if color == "b" else "b"
    board[r][c] = color
    attack = sum(line_score(board, r, c, dr, dc, color, need) for dr, dc in DIRS)
    board[r][c] = foe
    defend = sum(line_score(board, r, c, dr, dc, foe, need) for dr, dc in DIRS)
    board[r][c] = None
    center = (len(board) - 1) / 2
    dist = abs(r - center) + abs(c - center)
    return attack * 1.12 + defend + max(0, 8 - dist)


def candidates(board, radius=2):
    size = len(board)
    seen = set()
    found = []
    any_stone = False
    for r in range(size):
        for c in range(size):
            if not board[r][c]:
                continue
            any_stone = True
            for dr in range(-radius, radius + 1):
                for dc in range(-radius, radius + 1):
                    nr, nc = r + dr, c + dc
                    key = (nr, nc)
                    if not in_bounds(nr, nc, size, size) or board[nr][nc] or key in seen:
                        continue
                    seen.add(key)
                    found.append((nr, nc))
    if not any_stone:
        mid = size // 2
        return [(mid, mid)]
    return found


def winning_moves(board, color, need=5):
    wins = []
    for r, c in candidates(board):
        board[r][c] = color
        if winner_at(board, r, c, color, need):
            wins.append((r, c))
        board[r][c] = None
    return wins


def expert_move(board, color, need=5, seconds=1.6):
    foe = "w" if color == "b" else "b"
    wins = winning_moves(board, color, need)
    if wins:
        return wins[0]
    blocks = winning_moves(board, foe, need)
    if blocks:
        return blocks[0]
    deadline = time.perf_counter() + seconds
    pool = candidates(board)
    scored = []
    for r, c in pool:
        board[r][c] = color
        score = evaluate_point(board, r, c, color, need)
        replies = winning_moves(board, foe, need)
        if replies:
            score -= 40000
        else:
            my_next = winning_moves(board, color, need)
            if len(my_next) >= 2:
                score += 18000
            elif my_next:
                score += 3500
        board[r][c] = None
        scored.append(((r, c), score))
        if time.perf_counter() > deadline:
            break
    scored.sort(key=lambda item: item[1], reverse=True)
    best = scored[0][0]
    # shallow reply check on top moves
    best_score = float("-inf")
    for (r, c), base in scored[:10]:
        if time.perf_counter() > deadline:
            break
        board[r][c] = color
        worst = 0
        foe_pool = candidates(board)
        foe_scores = []
        for fr, fc in foe_pool:
            board[fr][fc] = foe
            foe_scores.append(evaluate_point(board, fr, fc, foe, need))
            board[fr][fc] = None
        if foe_scores:
            worst = max(foe_scores)
        board[r][c] = None
        total = base - worst * 0.85
        if total > best_score:
            best_score = total
            best = (r, c)
    return best


class GomokuGame:
    id = "gomoku"
    name = "五子棋"
    tag = "GOMOKU"
    blurb = "黑先白後，先連成五子者勝。專家級會先找殺棋與雙活威脅。"
    sides = [("b", "黑棋"), ("w", "白棋")]
    sizes = [(15, "15 × 15"), (19, "19 × 19")]

    def __init__(self, size=15):
        self.reset(size or 15)

    def reset(self, size=None):
        self.size = int(size or self.size or 15)
        self.state = {"board": empty_board(self.size), "turn": "b"}
        self.history = []
        self.snapshots = []
        self.last_move = None
        self.winner = None

    def snapshot(self):
        self.snapshots.append({
            "board": [row[:] for row in self.state["board"]],
            "turn": self.state["turn"],
            "history": self.history[:],
            "last_move": self.last_move[:] if self.last_move else None,
            "winner": self.winner,
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = {"board": prev["board"], "turn": prev["turn"]}
        self.history = prev["history"]
        self.last_move = prev["last_move"]
        self.winner = prev["winner"]
        return True

    def place(self, r, c):
        self.snapshot()
        color = self.state["turn"]
        self.state["board"][r][c] = color
        self.last_move = [r, c]
        self.history.append(f"{'黑' if color == 'b' else '白'} {FILES[c]}{self.size - r}")
        if winner_at(self.state["board"], r, c, color, 5):
            self.winner = color
        elif all(all(cell for cell in row) for row in self.state["board"]):
            self.winner = "draw"
        else:
            self.state["turn"] = "w" if color == "b" else "b"

    def click(self, r, c):
        if self.winner or self.state["board"][r][c]:
            return {"ok": False}
        self.place(r, c)
        return {"ok": True}

    def ai_move(self, difficulty):
        if self.winner:
            return False
        color = self.state["turn"]
        board = self.state["board"]
        if difficulty == "expert":
            move = expert_move(board, color, 5, time_budget("expert"))
        else:
            scored = [{"move": [r, c], "score": evaluate_point(board, r, c, color, 5)} for r, c in candidates(board)]
            if difficulty in ("hard", "normal"):
                wins = winning_moves(board, color, 5)
                blocks = winning_moves(board, "w" if color == "b" else "b", 5)
                if wins:
                    move = wins[0]
                    self.place(*move)
                    return True
                if blocks and difficulty == "hard":
                    self.place(*blocks[0])
                    return True
            move = pick_best(scored, difficulty)
        if not move:
            return False
        self.place(move[0], move[1])
        return True

    def is_over(self):
        return bool(self.winner)

    def view(self):
        pieces = []
        for r in range(self.size):
            for c in range(self.size):
                color = self.state["board"][r][c]
                if color:
                    pieces.append({"r": r, "c": c, "kind": "stone", "color": color})
        highlights = []
        if self.last_move:
            highlights.append({"r": self.last_move[0], "c": self.last_move[1], "kind": "last"})
        status = "黑棋落子" if self.state["turn"] == "b" else "白棋落子"
        result = ""
        if self.winner == "draw":
            status = "和棋"
            result = "棋盤已滿，不分勝負"
        elif self.winner:
            status = "對局結束"
            result = "黑棋五子連線" if self.winner == "b" else "白棋五子連線"
        return {
            "board": {"type": "intersections", "rows": self.size, "cols": self.size, "theme": "wood"},
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "黑棋" if self.state["turn"] == "b" else "白棋",
            "status": status,
            "over": bool(self.winner),
            "result": result,
            "history": self.history,
            "extra": [],
        }
