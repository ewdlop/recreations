from ..search import iterative_search
from ..util import clone, in_bounds, pick_best, search_depth, time_budget

START = [
    ["r", "n", "b", "a", "k", "a", "b", "n", "r"],
    [None] * 9,
    [None, "c", None, None, None, None, None, "c", None],
    ["p", None, "p", None, "p", None, "p", None, "p"],
    [None] * 9,
    [None] * 9,
    ["P", None, "P", None, "P", None, "P", None, "P"],
    [None, "C", None, None, None, None, None, "C", None],
    [None] * 9,
    ["R", "N", "B", "A", "K", "A", "B", "N", "R"],
]
VALUE = {"k": 10000, "a": 120, "b": 120, "n": 270, "r": 600, "c": 300, "p": 70}
NAMES = {
    "K": "帥", "A": "仕", "B": "相", "N": "傌", "R": "俥", "C": "炮", "P": "兵",
    "k": "將", "a": "士", "b": "象", "n": "馬", "r": "車", "c": "砲", "p": "卒",
}
ORTHO = [(-1, 0), (1, 0), (0, -1), (0, 1)]
DIAG = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
HORSE = [(-2, -1, -1, 0), (-2, 1, -1, 0), (2, -1, 1, 0), (2, 1, 1, 0), (-1, -2, 0, -1), (1, -2, 0, -1), (-1, 2, 0, 1), (1, 2, 0, 1)]
ELEPHANT = [(-2, -2, -1, -1), (-2, 2, -1, 1), (2, -2, 1, -1), (2, 2, 1, 1)]


def color_of(piece):
    if not piece:
        return None
    return "red" if piece.isupper() else "black"


def type_of(piece):
    return piece.lower() if piece else None


def palace(r, c, color):
    if c < 3 or c > 5:
        return False
    return 7 <= r <= 9 if color == "red" else 0 <= r <= 2


def crossed_river(r, color):
    return r <= 4 if color == "red" else r >= 5


def find_king(board, color):
    king = "K" if color == "red" else "k"
    for r in range(10):
        for c in range(9):
            if board[r][c] == king:
                return r, c
    return None


def flying_general(board):
    red = find_king(board, "red")
    black = find_king(board, "black")
    if not red or not black or red[1] != black[1]:
        return False
    r1, r2 = (red[0], black[0]) if red[0] < black[0] else (black[0], red[0])
    return all(not board[r][red[1]] for r in range(r1 + 1, r2))


def raw_moves(board, color):
    moves = []

    def push(fr, fc, tr, tc):
        if not in_bounds(tr, tc, 10, 9):
            return
        target = board[tr][tc]
        if not target or color_of(target) != color:
            moves.append({"fr": fr, "fc": fc, "tr": tr, "tc": tc})

    for r in range(10):
        for c in range(9):
            piece = board[r][c]
            if not piece or color_of(piece) != color:
                continue
            kind = type_of(piece)
            if kind == "k":
                for dr, dc in ORTHO:
                    if palace(r + dr, c + dc, color):
                        push(r, c, r + dr, c + dc)
            elif kind == "a":
                for dr, dc in DIAG:
                    if palace(r + dr, c + dc, color):
                        push(r, c, r + dr, c + dc)
            elif kind == "b":
                for dr, dc, er, ec in ELEPHANT:
                    nr, nc = r + dr, c + dc
                    if not in_bounds(nr, nc, 10, 9) or board[r + er][c + ec]:
                        continue
                    if color == "red" and nr < 5:
                        continue
                    if color == "black" and nr > 4:
                        continue
                    push(r, c, nr, nc)
            elif kind == "n":
                for dr, dc, lr, lc in HORSE:
                    if in_bounds(r + lr, c + lc, 10, 9) and not board[r + lr][c + lc]:
                        push(r, c, r + dr, c + dc)
            elif kind == "r":
                for dr, dc in ORTHO:
                    nr, nc = r + dr, c + dc
                    while in_bounds(nr, nc, 10, 9):
                        if not board[nr][nc]:
                            moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                        else:
                            if color_of(board[nr][nc]) != color:
                                moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                            break
                        nr += dr
                        nc += dc
            elif kind == "c":
                for dr, dc in ORTHO:
                    nr, nc = r + dr, c + dc
                    jumped = False
                    while in_bounds(nr, nc, 10, 9):
                        if not jumped:
                            if not board[nr][nc]:
                                moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                            else:
                                jumped = True
                        elif board[nr][nc]:
                            if color_of(board[nr][nc]) != color:
                                moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                            break
                        nr += dr
                        nc += dc
            elif kind == "p":
                direction = -1 if color == "red" else 1
                push(r, c, r + direction, c)
                if crossed_river(r, color):
                    push(r, c, r, c - 1)
                    push(r, c, r, c + 1)
    return moves


def apply_move(board, move):
    nxt = [row[:] for row in board]
    nxt[move["tr"]][move["tc"]] = nxt[move["fr"]][move["fc"]]
    nxt[move["fr"]][move["fc"]] = None
    return nxt


def in_check(board, color):
    if flying_general(board):
        return True
    king = find_king(board, color)
    if not king:
        return True
    enemy = "black" if color == "red" else "red"
    return any(move["tr"] == king[0] and move["tc"] == king[1] for move in raw_moves(board, enemy))


def legal_moves_board(board, color):
    return [move for move in raw_moves(board, color) if not in_check(apply_move(board, move), color)]


def evaluate_board(board):
    score = 0
    for r in range(10):
        for c in range(9):
            piece = board[r][c]
            if not piece:
                continue
            kind = type_of(piece)
            value = VALUE[kind]
            if kind == "p" and crossed_river(r, color_of(piece)):
                value += 40
            if kind == "r":
                value += 8
            score += value if color_of(piece) == "red" else -value
    return score


def wrap_state(board, turn):
    return {"board": board, "turn": turn}


def legal_moves(state):
    return legal_moves_board(state["board"], state["turn"])


def apply_state(state, move):
    return {"board": apply_move(state["board"], move), "turn": "black" if state["turn"] == "red" else "red"}


def evaluate(state):
    return evaluate_board(state["board"])


def terminal(state):
    moves = legal_moves(state)
    if moves:
        return None
    if in_check(state["board"], state["turn"]):
        return -90000 if state["turn"] == "red" else 90000
    return -80000 if state["turn"] == "red" else 80000


def order_moves(state, moves):
    def key(move):
        target = state["board"][move["tr"]][move["tc"]]
        return VALUE[type_of(target)] if target else 0
    return sorted(moves, key=key, reverse=True)


def search_best(board, color, difficulty):
    moves = legal_moves_board(board, color)
    if not moves:
        return None
    if difficulty == "easy":
        scored = []
        for move in moves:
            nxt = apply_move(board, move)
            capture = 30 if board[move["tr"]][move["tc"]] else 0
            base = evaluate_board(nxt) if color == "red" else -evaluate_board(nxt)
            scored.append({"move": move, "score": base + capture})
        return pick_best(scored, "easy")
    state = wrap_state(board, color)
    chosen = iterative_search(
        evaluate, legal_moves, apply_state, terminal, state, color == "red",
        search_depth(difficulty, 5), time_budget(difficulty), order_moves,
    )
    return chosen


class XiangqiGame:
    id = "xiangqi"
    name = "中國象棋"
    tag = "XIANGQI"
    blurb = "九宮、河界、蹩馬腿、炮翻山與將帥照面。專家級會加深搜尋。"
    sides = [("red", "紅方"), ("black", "黑方")]
    sizes = None

    def __init__(self, size=None):
        self.size = None
        self.reset()

    def reset(self, size=None):
        self.state = {"board": [row[:] for row in START], "turn": "red"}
        self.selected = None
        self.history = []
        self.snapshots = []
        self.last_move = None

    def snapshot(self):
        self.snapshots.append({
            "state": clone(self.state),
            "selected": self.selected,
            "history": self.history[:],
            "last_move": clone(self.last_move),
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = prev["state"]
        self.selected = prev["selected"]
        self.history = prev["history"]
        self.last_move = prev["last_move"]
        return True

    def legal_from(self, r, c):
        return [move for move in legal_moves_board(self.state["board"], self.state["turn"]) if move["fr"] == r and move["fc"] == c]

    def click(self, r, c):
        if self.is_over():
            return {"ok": False}
        piece = self.state["board"][r][c]
        if self.selected:
            move = next((item for item in self.legal_from(*self.selected) if item["tr"] == r and item["tc"] == c), None)
            if move:
                self.snapshot()
                moving = self.state["board"][move["fr"]][move["fc"]]
                captured = self.state["board"][move["tr"]][move["tc"]]
                self.history.append(f"{NAMES[moving]}{'吃' if captured else '走'}{NAMES[captured] if captured else ''}")
                self.state["board"] = apply_move(self.state["board"], move)
                self.state["turn"] = "black" if self.state["turn"] == "red" else "red"
                self.last_move = move
                self.selected = None
                return {"ok": True}
        if piece and color_of(piece) == self.state["turn"]:
            self.selected = [r, c]
            return {"ok": True, "select": True}
        self.selected = None
        return {"ok": False}

    def ai_move(self, difficulty):
        move = search_best(self.state["board"], self.state["turn"], difficulty)
        if not move:
            return False
        self.selected = [move["fr"], move["fc"]]
        return self.click(move["tr"], move["tc"]).get("ok")

    def is_over(self):
        return len(legal_moves_board(self.state["board"], self.state["turn"])) == 0

    def view(self):
        pieces = []
        for r in range(10):
            for c in range(9):
                piece = self.state["board"][r][c]
                if piece:
                    pieces.append({"r": r, "c": c, "kind": "xiangqi", "color": color_of(piece), "label": NAMES[piece]})
        highlights = []
        if self.selected:
            highlights.append({"r": self.selected[0], "c": self.selected[1], "kind": "select"})
            for move in self.legal_from(*self.selected):
                highlights.append({"r": move["tr"], "c": move["tc"], "kind": "capture" if self.state["board"][move["tr"]][move["tc"]] else "move"})
        if self.last_move:
            highlights.append({"r": self.last_move["fr"], "c": self.last_move["fc"], "kind": "last"})
            highlights.append({"r": self.last_move["tr"], "c": self.last_move["tc"], "kind": "last"})
        over = self.is_over()
        check = in_check(self.state["board"], self.state["turn"])
        status = "紅方行棋" if self.state["turn"] == "red" else "黑方行棋"
        result = ""
        if over and check:
            result = "黑方將死紅方" if self.state["turn"] == "red" else "紅方將死黑方"
            status = "將死"
        elif over:
            result = "紅方困斃，黑勝" if self.state["turn"] == "red" else "黑方困斃，紅勝"
            status = "困斃"
        elif check:
            status += " · 將軍"
        return {
            "board": {"type": "xiangqi", "rows": 10, "cols": 9, "theme": "xiangqi"},
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "紅方" if self.state["turn"] == "red" else "黑方",
            "status": status,
            "over": over,
            "result": result,
            "history": self.history,
            "extra": [],
        }
