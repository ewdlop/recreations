from ..search import iterative_search
from ..util import in_bounds, pick_best, search_depth, time_budget

DIRS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
WEIGHTS = [
    [120, -20, 20, 5, 5, 20, -20, 120],
    [-20, -40, -5, -5, -5, -5, -40, -20],
    [20, -5, 15, 3, 3, 15, -5, 20],
    [5, -5, 3, 3, 3, 3, -5, 5],
    [5, -5, 3, 3, 3, 3, -5, 5],
    [20, -5, 15, 3, 3, 15, -5, 20],
    [-20, -40, -5, -5, -5, -5, -40, -20],
    [120, -20, 20, 5, 5, 20, -20, 120],
]


def start_board():
    board = [[None] * 8 for _ in range(8)]
    board[3][3] = "w"
    board[3][4] = "b"
    board[4][3] = "b"
    board[4][4] = "w"
    return board


def flips_for(board, r, c, color):
    if board[r][c]:
        return []
    foe = "w" if color == "b" else "b"
    flips = []
    for dr, dc in DIRS:
        line = []
        nr, nc = r + dr, c + dc
        while in_bounds(nr, nc, 8, 8) and board[nr][nc] == foe:
            line.append((nr, nc))
            nr += dr
            nc += dc
        if line and in_bounds(nr, nc, 8, 8) and board[nr][nc] == color:
            flips.extend(line)
    return flips


def legal_moves(board, color):
    moves = []
    for r in range(8):
        for c in range(8):
            flips = flips_for(board, r, c, color)
            if flips:
                moves.append({"r": r, "c": c, "flips": flips})
    return moves


def apply(board, move, color):
    nxt = [row[:] for row in board]
    nxt[move["r"]][move["c"]] = color
    for r, c in move["flips"]:
        nxt[r][c] = color
    return nxt


def count(board):
    b = w = 0
    for row in board:
        for cell in row:
            if cell == "b":
                b += 1
            elif cell == "w":
                w += 1
    return {"b": b, "w": w}


def evaluate_state(state):
    board = state["board"]
    score = 0
    empty = 0
    for r in range(8):
        for c in range(8):
            cell = board[r][c]
            if not cell:
                empty += 1
                continue
            value = WEIGHTS[r][c]
            score += value if cell == "b" else -value
    black_mob = len(legal_moves(board, "b"))
    white_mob = len(legal_moves(board, "w"))
    score += (black_mob - white_mob) * 8
    if empty <= 12:
        tally = count(board)
        score += (tally["b"] - tally["w"]) * 12
    return score


def moves_fn(state):
    mine = legal_moves(state["board"], state["turn"])
    if mine:
        return mine
    foe = "w" if state["turn"] == "b" else "b"
    if legal_moves(state["board"], foe):
        return [{"pass": True}]
    return []


def apply_fn(state, move):
    if move.get("pass"):
        return {"board": [row[:] for row in state["board"]], "turn": "w" if state["turn"] == "b" else "b"}
    color = state["turn"]
    return {"board": apply(state["board"], move, color), "turn": "w" if color == "b" else "b"}


def terminal_fn(state):
    if legal_moves(state["board"], "b") or legal_moves(state["board"], "w"):
        return None
    tally = count(state["board"])
    if tally["b"] == tally["w"]:
        return 0
    return 10000 + tally["b"] - tally["w"] if tally["b"] > tally["w"] else -10000 + tally["b"] - tally["w"]


def order_fn(state, moves):
    return sorted(moves, key=lambda move: 0 if move.get("pass") else WEIGHTS[move["r"]][move["c"]], reverse=True)


class ReversiGame:
    id = "reversi"
    name = "黑白棋"
    tag = "REVERSI"
    blurb = "夾吃翻子。專家級重視角落、行動力與終盤算子。"
    sides = [("b", "黑棋"), ("w", "白棋")]
    sizes = None

    def __init__(self, size=None):
        self.size = 8
        self.reset()

    def reset(self, size=None):
        self.state = {"board": start_board(), "turn": "b", "passes": 0}
        self.history = []
        self.snapshots = []
        self.last_move = None
        self.result = None

    def snapshot(self):
        self.snapshots.append({
            "state": {"board": [row[:] for row in self.state["board"]], "turn": self.state["turn"], "passes": self.state["passes"]},
            "history": self.history[:],
            "last_move": dict(self.last_move) if self.last_move else None,
            "result": self.result,
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = prev["state"]
        self.history = prev["history"]
        self.last_move = prev["last_move"]
        self.result = prev["result"]
        return True

    def settle(self):
        mine = legal_moves(self.state["board"], self.state["turn"])
        if mine:
            self.state["passes"] = 0
            return
        self.state["passes"] += 1
        self.history.append(f"{'黑' if self.state['turn'] == 'b' else '白'} 停一手")
        self.state["turn"] = "w" if self.state["turn"] == "b" else "b"
        other = legal_moves(self.state["board"], self.state["turn"])
        if not other:
            tally = count(self.state["board"])
            if tally["b"] == tally["w"]:
                self.result = "和棋"
            elif tally["b"] > tally["w"]:
                self.result = f"黑勝 {tally['b']}：{tally['w']}"
            else:
                self.result = f"白勝 {tally['w']}：{tally['b']}"

    def click(self, r, c):
        if self.result:
            return {"ok": False}
        move = next((item for item in legal_moves(self.state["board"], self.state["turn"]) if item["r"] == r and item["c"] == c), None)
        if not move:
            return {"ok": False}
        self.snapshot()
        color = self.state["turn"]
        self.state["board"] = apply(self.state["board"], move, color)
        self.last_move = {"r": r, "c": c}
        self.history.append(f"{'黑' if color == 'b' else '白'} {'abcdefgh'[c]}{8 - r} 翻{len(move['flips'])}")
        self.state["turn"] = "w" if color == "b" else "b"
        self.settle()
        return {"ok": True}

    def ai_move(self, difficulty):
        if self.result:
            return False
        color = self.state["turn"]
        moves = legal_moves(self.state["board"], color)
        if not moves:
            self.snapshot()
            self.settle()
            return True
        if difficulty in ("hard", "expert"):
            state = {"board": [row[:] for row in self.state["board"]], "turn": color}
            empty = sum(cell is None for row in self.state["board"] for cell in row)
            depth = search_depth(difficulty, 8 if empty > 12 else 12)
            chosen = iterative_search(
                evaluate_state, moves_fn, apply_fn, terminal_fn, state, color == "b",
                depth, time_budget(difficulty), order_fn,
            )
            if chosen and not chosen.get("pass"):
                return self.click(chosen["r"], chosen["c"]).get("ok")
        scored = []
        for move in moves:
            nxt = apply(self.state["board"], move, color)
            tally = count(nxt)
            mobility = len(legal_moves(nxt, "w" if color == "b" else "b"))
            score = WEIGHTS[move["r"]][move["c"]] + len(move["flips"]) * 2 - mobility * 3
            if difficulty == "easy":
                score = len(move["flips"])
            elif difficulty == "hard":
                score += ((tally["b"] - tally["w"]) if color == "b" else (tally["w"] - tally["b"])) * 0.4
            scored.append({"move": move, "score": score})
        chosen = pick_best(scored, difficulty)
        return self.click(chosen["r"], chosen["c"]).get("ok")

    def is_over(self):
        return bool(self.result)

    def view(self):
        pieces = []
        for r in range(8):
            for c in range(8):
                color = self.state["board"][r][c]
                if color:
                    pieces.append({"r": r, "c": c, "kind": "disc", "color": color})
        highlights = [] if self.result else [{"r": move["r"], "c": move["c"], "kind": "move"} for move in legal_moves(self.state["board"], self.state["turn"])]
        if self.last_move:
            highlights.append({"r": self.last_move["r"], "c": self.last_move["c"], "kind": "last"})
        tally = count(self.state["board"])
        status = "對局結束" if self.result else f"{'黑棋' if self.state['turn'] == 'b' else '白棋'}行棋 · 黑 {tally['b']} · 白 {tally['w']}"
        return {
            "board": {"type": "squares", "rows": 8, "cols": 8, "theme": "reversi"},
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "黑棋" if self.state["turn"] == "b" else "白棋",
            "status": status,
            "over": bool(self.result),
            "result": self.result or "",
            "history": self.history,
            "extra": [],
        }
