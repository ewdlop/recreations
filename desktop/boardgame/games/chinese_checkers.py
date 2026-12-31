import math

from ..util import clone, pick_best, time_budget

ROW_LEN = [1, 2, 3, 4, 13, 12, 11, 10, 9, 10, 11, 12, 13, 4, 3, 2, 1]


def hole_key(r, c):
    return f"{r},{c}"


def build_geometry():
    holes = []
    index = {}
    for r, length in enumerate(ROW_LEN):
        for c in range(length):
            hole = {
                "r": r,
                "c": c,
                "x": c - (length - 1) / 2,
                "z": (r - 8) * math.sqrt(3) / 2,
                "n": [],
            }
            holes.append(hole)
            index[hole_key(r, c)] = hole
    for a in holes:
        for b in holes:
            if a is b:
                continue
            dist = math.hypot(a["x"] - b["x"], a["z"] - b["z"])
            if 0.9 < dist < 1.1:
                a["n"].append(b)
    return holes, index


GEO, INDEX = build_geometry()


def beyond(a, b):
    x = b["x"] + (b["x"] - a["x"])
    z = b["z"] + (b["z"] - a["z"])
    for hole in GEO:
        if math.hypot(hole["x"] - x, hole["z"] - z) < 0.2:
            return hole
    return None


def start_board():
    board = {}
    for hole in GEO:
        if hole["r"] <= 3:
            board[hole_key(hole["r"], hole["c"])] = "blue"
        elif hole["r"] >= 13:
            board[hole_key(hole["r"], hole["c"])] = "red"
        else:
            board[hole_key(hole["r"], hole["c"])] = None
    return board


def in_goal(r, color):
    return r >= 13 if color == "blue" else r <= 3


def won(board, color):
    return all(board[hole_key(hole["r"], hole["c"])] == color for hole in GEO if in_goal(hole["r"], color))


def jump_landings(board, r, c):
    start = INDEX[hole_key(r, c)]
    found = {}
    stack = [start]
    seen = {hole_key(r, c)}
    while stack:
        cur = stack.pop()
        for mid in cur["n"]:
            if not board[hole_key(mid["r"], mid["c"])]:
                continue
            land = beyond(cur, mid)
            if not land:
                continue
            key = hole_key(land["r"], land["c"])
            if board[key] or key in seen:
                continue
            seen.add(key)
            found[key] = land
            stack.append(land)
    return list(found.values())


def destinations(board, r, c):
    start = INDEX[hole_key(r, c)]
    found = {}
    for hole in start["n"]:
        if not board[hole_key(hole["r"], hole["c"])]:
            found[hole_key(hole["r"], hole["c"])] = {"r": hole["r"], "c": hole["c"], "jump": False}
    for hole in jump_landings(board, r, c):
        found[hole_key(hole["r"], hole["c"])] = {"r": hole["r"], "c": hole["c"], "jump": True}
    return list(found.values())


def all_moves(board, color):
    moves = []
    for hole in GEO:
        if board[hole_key(hole["r"], hole["c"])] != color:
            continue
        for dest in destinations(board, hole["r"], hole["c"]):
            moves.append({"fr": hole["r"], "fc": hole["c"], "tr": dest["r"], "tc": dest["c"], "jump": dest["jump"]})
    return moves


def progress(color, r):
    return r if color == "blue" else 16 - r


def apply_move(board, move):
    nxt = dict(board)
    src = hole_key(move["fr"], move["fc"])
    dst = hole_key(move["tr"], move["tc"])
    nxt[dst] = nxt[src]
    nxt[src] = None
    return nxt


def evaluate(board, color):
    score = 0
    for hole in GEO:
        piece = board[hole_key(hole["r"], hole["c"])]
        if piece == color:
            score += progress(color, hole["r"]) * 6
            if in_goal(hole["r"], color):
                score += 20
        elif piece:
            foe = "blue" if color == "red" else "red"
            score -= progress(foe, hole["r"]) * 5
    return score


def expert_move(board, color):
    moves = all_moves(board, color)
    foe = "blue" if color == "red" else "red"
    best = None
    best_score = float("-inf")
    for move in moves:
        nxt = apply_move(board, move)
        score = evaluate(nxt, color)
        reply = all_moves(nxt, foe)
        if reply:
            worst = max(evaluate(apply_move(nxt, item), color) for item in reply[:24])
            score = score * 0.35 + worst * 0.65
        if score > best_score:
            best_score = score
            best = move
    return best


class ChineseCheckersGame:
    id = "chinese-checkers"
    name = "中華跳棋"
    tag = "STERNHALMA"
    blurb = "走子或連跳，先把十子移到對面三角者勝。專家級會同時考慮推進與對手回應。"
    sides = [("red", "紅方"), ("blue", "藍方")]
    sizes = None

    def __init__(self, size=None):
        self.size = None
        self.reset()

    def reset(self, size=None):
        self.state = {"board": start_board(), "turn": "red"}
        self.selected = None
        self.history = []
        self.snapshots = []
        self.last_move = None
        self.winner = None

    def snapshot(self):
        self.snapshots.append({
            "state": clone(self.state),
            "selected": self.selected,
            "history": self.history[:],
            "last_move": clone(self.last_move),
            "winner": self.winner,
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = prev["state"]
        self.selected = prev["selected"]
        self.history = prev["history"]
        self.last_move = prev["last_move"]
        self.winner = prev["winner"]
        return True

    def click(self, r, c):
        if self.winner:
            return {"ok": False}
        key = hole_key(r, c)
        if key not in self.state["board"]:
            return {"ok": False}
        piece = self.state["board"][key]
        if self.selected:
            dest = next((item for item in destinations(self.state["board"], self.selected[0], self.selected[1]) if item["r"] == r and item["c"] == c), None)
            if dest:
                self.snapshot()
                src = hole_key(self.selected[0], self.selected[1])
                self.state["board"][key] = self.state["board"][src]
                self.state["board"][src] = None
                self.history.append(f"{'紅' if self.state['turn'] == 'red' else '藍'} {'跳' if dest['jump'] else '走'}")
                self.last_move = {"fr": self.selected[0], "fc": self.selected[1], "tr": r, "tc": c}
                if won(self.state["board"], self.state["turn"]):
                    self.winner = self.state["turn"]
                else:
                    self.state["turn"] = "blue" if self.state["turn"] == "red" else "red"
                self.selected = None
                return {"ok": True}
        if piece == self.state["turn"]:
            self.selected = [r, c]
            return {"ok": True, "select": True}
        self.selected = None
        return {"ok": False}

    def ai_move(self, difficulty):
        if self.winner:
            return False
        color = self.state["turn"]
        moves = all_moves(self.state["board"], color)
        if not moves:
            return False
        if difficulty == "expert":
            chosen = expert_move(self.state["board"], color)
        else:
            scored = []
            for move in moves:
                gain = progress(color, move["tr"]) - progress(color, move["fr"])
                score = gain * 14 + (10 if move["jump"] else 0) + progress(color, move["tr"])
                if in_goal(move["tr"], color):
                    score += 18
                if in_goal(move["fr"], color) and not in_goal(move["tr"], color):
                    score -= 24
                scored.append({"move": move, "score": score})
            chosen = pick_best(scored, difficulty)
        self.selected = [chosen["fr"], chosen["fc"]]
        return self.click(chosen["tr"], chosen["tc"]).get("ok")

    def is_over(self):
        return bool(self.winner)

    def view(self):
        pieces = []
        for hole in GEO:
            color = self.state["board"][hole_key(hole["r"], hole["c"])]
            if color:
                pieces.append({"r": hole["r"], "c": hole["c"], "kind": "marble", "color": color})
        highlights = []
        if self.selected:
            highlights.append({"r": self.selected[0], "c": self.selected[1], "kind": "select"})
            for dest in destinations(self.state["board"], self.selected[0], self.selected[1]):
                highlights.append({"r": dest["r"], "c": dest["c"], "kind": "capture" if dest["jump"] else "move"})
        if self.last_move:
            highlights.append({"r": self.last_move["fr"], "c": self.last_move["fc"], "kind": "last"})
            highlights.append({"r": self.last_move["tr"], "c": self.last_move["tc"], "kind": "last"})
        status = "紅方行棋" if self.state["turn"] == "red" else "藍方行棋"
        result = ""
        if self.winner:
            status = "對局結束"
            result = "紅方先抵達對面營地" if self.winner == "red" else "藍方先抵達對面營地"
        return {
            "board": {
                "type": "star",
                "rows": 17,
                "cols": 13,
                "theme": "star",
                "holes": [{"r": hole["r"], "c": hole["c"], "x": hole["x"], "z": hole["z"]} for hole in GEO],
            },
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "紅方" if self.state["turn"] == "red" else "藍方",
            "status": status,
            "over": bool(self.winner),
            "result": result,
            "history": self.history,
            "extra": [],
        }
