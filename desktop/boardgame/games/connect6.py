from ..util import pick_best, time_budget
from .gomoku import candidates, evaluate_point, winner_at, winning_moves

FILES = "ABCDEFGHJKLMNOPQRST"


def empty_board(size):
    return [[None] * size for _ in range(size)]


def expert_connect6(board, color, left, seconds):
    foe = "w" if color == "b" else "b"
    wins = winning_moves(board, color, 6)
    if wins:
        return wins[0]
    # If opponent can finish next turn with two stones, occupy one of those points.
    foe_wins = winning_moves(board, foe, 6)
    if foe_wins:
        return foe_wins[0]
    pool = candidates(board)
    scored = []
    for r, c in pool:
        score = evaluate_point(board, r, c, color, 6)
        board[r][c] = color
        if winning_moves(board, color, 6):
            score += 9000
        if winning_moves(board, foe, 6):
            score -= 2000
        board[r][c] = None
        scored.append({"move": (r, c), "score": score})
    chosen = pick_best(scored, "hard")
    return chosen


class Connect6Game:
    id = "connect6"
    name = "六子棋"
    tag = "CONNECT6"
    blurb = "黑先一子，其後每手兩子，先連六子者勝。專家級會優先完成或拆掉連線。"
    sides = [("b", "黑棋"), ("w", "白棋")]
    sizes = [(19, "19 × 19"), (15, "15 × 15")]

    def __init__(self, size=19):
        self.reset(size or 19)

    def reset(self, size=None):
        self.size = int(size or self.size or 19)
        self.state = {"board": empty_board(self.size), "turn": "b", "left": 1, "opening": True}
        self.history = []
        self.snapshots = []
        self.last_move = None
        self.winner = None

    def snapshot(self):
        self.snapshots.append({
            "board": [row[:] for row in self.state["board"]],
            "turn": self.state["turn"],
            "left": self.state["left"],
            "opening": self.state["opening"],
            "history": self.history[:],
            "last_move": self.last_move[:] if self.last_move else None,
            "winner": self.winner,
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = {"board": prev["board"], "turn": prev["turn"], "left": prev["left"], "opening": prev["opening"]}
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
        if winner_at(self.state["board"], r, c, color, 6):
            self.winner = color
            return
        if all(all(cell for cell in row) for row in self.state["board"]):
            self.winner = "draw"
            return
        self.state["left"] -= 1
        if self.state["left"] <= 0:
            self.state["opening"] = False
            self.state["turn"] = "w" if color == "b" else "b"
            self.state["left"] = 2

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
            move = expert_connect6(board, color, self.state["left"], time_budget("expert"))
        else:
            wins = winning_moves(board, color, 6)
            blocks = winning_moves(board, "w" if color == "b" else "b", 6)
            if difficulty == "hard" and wins:
                move = wins[0]
            elif difficulty == "hard" and blocks:
                move = blocks[0]
            else:
                scored = [{"move": (r, c), "score": evaluate_point(board, r, c, color, 6)} for r, c in candidates(board)]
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
        status = f"{'黑棋' if self.state['turn'] == 'b' else '白棋'}落子 · 本手還要下 {self.state['left']} 子"
        result = ""
        if self.winner == "draw":
            status = "和棋"
            result = "棋盤已滿，不分勝負"
        elif self.winner:
            status = "對局結束"
            result = "黑棋六子連線" if self.winner == "b" else "白棋六子連線"
        return {
            "board": {"type": "intersections", "rows": self.size, "cols": self.size, "theme": "kaya"},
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
