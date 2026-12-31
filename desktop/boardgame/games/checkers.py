from ..search import iterative_search
from ..util import clone, in_bounds, pick_best, search_depth, time_budget


def start_board():
    board = [[None] * 8 for _ in range(8)]
    for r in range(8):
        for c in range(8):
            if (r + c) % 2 == 0:
                continue
            if r < 3:
                board[r][c] = {"color": "b", "king": False}
            if r > 4:
                board[r][c] = {"color": "w", "king": False}
    return board


def dirs_for(piece):
    if piece["king"]:
        return [(-1, -1), (-1, 1), (1, -1), (1, 1)]
    return [(-1, -1), (-1, 1)] if piece["color"] == "w" else [(1, -1), (1, 1)]


def copy_board(board):
    return [[cell.copy() if cell else None for cell in row] for row in board]


def jumps_from(board, r, c, piece):
    found = []
    for dr, dc in dirs_for(piece):
        mr, mc = r + dr, c + dc
        tr, tc = r + dr * 2, c + dc * 2
        if not in_bounds(tr, tc, 8, 8) or board[tr][tc]:
            continue
        mid = board[mr][mc]
        if not mid or mid["color"] == piece["color"]:
            continue
        nxt = copy_board(board)
        nxt[r][c] = None
        nxt[mr][mc] = None
        crowned = (not piece["king"]) and ((piece["color"] == "w" and tr == 0) or (piece["color"] == "b" and tr == 7))
        next_piece = {"color": piece["color"], "king": piece["king"] or crowned}
        nxt[tr][tc] = next_piece
        step = {"fr": r, "fc": c, "tr": tr, "tc": tc, "mr": mr, "mc": mc, "crowned": crowned}
        further = [] if crowned else jumps_from(nxt, tr, tc, next_piece)
        if further:
            found.extend([[step, *seq] for seq in further])
        else:
            found.append([step])
    return found


def slides_from(board, r, c, piece):
    moves = []
    for dr, dc in dirs_for(piece):
        tr, tc = r + dr, c + dc
        if in_bounds(tr, tc, 8, 8) and not board[tr][tc]:
            moves.append([{"fr": r, "fc": c, "tr": tr, "tc": tc}])
    return moves


def all_moves(board, color):
    jumps, slides = [], []
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if not piece or piece["color"] != color:
                continue
            jumps.extend(jumps_from(board, r, c, piece))
            slides.extend(slides_from(board, r, c, piece))
    return jumps or slides


def apply_seq(board, seq):
    nxt = copy_board(board)
    for step in seq:
        piece = nxt[step["fr"]][step["fc"]]
        nxt[step["fr"]][step["fc"]] = None
        if step.get("mr") is not None:
            nxt[step["mr"]][step["mc"]] = None
        crowned = (not piece["king"]) and ((piece["color"] == "w" and step["tr"] == 0) or (piece["color"] == "b" and step["tr"] == 7))
        nxt[step["tr"]][step["tc"]] = {"color": piece["color"], "king": piece["king"] or crowned}
    return nxt


def evaluate_board(board):
    score = 0
    for r, row in enumerate(board):
        for cell in row:
            if not cell:
                continue
            value = 180 if cell["king"] else 100
            if not cell["king"]:
                value += (7 - r) * 3 if cell["color"] == "w" else r * 3
            score += value if cell["color"] == "w" else -value
    return score


def moves_fn(state):
    return all_moves(state["board"], state["turn"])


def apply_fn(state, seq):
    return {"board": apply_seq(state["board"], seq), "turn": "b" if state["turn"] == "w" else "w"}


def terminal_fn(state):
    if all_moves(state["board"], state["turn"]):
        return None
    return -8000 if state["turn"] == "w" else 8000


def evaluate(state):
    return evaluate_board(state["board"])


class CheckersGame:
    id = "checkers"
    name = "西洋跳棋"
    tag = "CHECKERS"
    blurb = "強制吃子與連跳，到底線升王。專家級會往下多算幾手交換。"
    sides = [("w", "白方"), ("b", "黑方")]
    sizes = None

    def __init__(self, size=None):
        self.size = 8
        self.reset()

    def reset(self, size=None):
        self.state = {"board": start_board(), "turn": "b"}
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

    def moves(self):
        return all_moves(self.state["board"], self.state["turn"])

    def click(self, r, c):
        if self.is_over():
            return {"ok": False}
        piece = self.state["board"][r][c]
        moves = self.moves()
        if self.selected:
            seq = next((item for item in moves if item[0]["fr"] == self.selected[0] and item[0]["fc"] == self.selected[1] and item[-1]["tr"] == r and item[-1]["tc"] == c), None)
            if seq:
                self.snapshot()
                self.state["board"] = apply_seq(self.state["board"], seq)
                jumped = any(step.get("mr") is not None for step in seq)
                self.history.append(f"{'白' if self.state['turn'] == 'w' else '黑'} {'跳吃' if jumped else '走子'}")
                self.last_move = seq[-1]
                self.state["turn"] = "b" if self.state["turn"] == "w" else "w"
                self.selected = None
                return {"ok": True}
        if piece and piece["color"] == self.state["turn"] and any(item[0]["fr"] == r and item[0]["fc"] == c for item in moves):
            self.selected = [r, c]
            return {"ok": True, "select": True}
        self.selected = None
        return {"ok": False}

    def ai_move(self, difficulty):
        moves = self.moves()
        if not moves:
            return False
        if difficulty in ("hard", "expert"):
            state = {"board": copy_board(self.state["board"]), "turn": self.state["turn"]}
            seq = iterative_search(
                evaluate, moves_fn, apply_fn, terminal_fn, state, self.state["turn"] == "w",
                search_depth(difficulty, 8), time_budget(difficulty),
            )
        else:
            scored = []
            for seq in moves:
                nxt = apply_seq(self.state["board"], seq)
                capture = sum(1 for step in seq if step.get("mr") is not None)
                score = (evaluate_board(nxt) if self.state["turn"] == "w" else -evaluate_board(nxt)) + capture * 25
                scored.append({"move": seq, "score": score})
            seq = pick_best(scored, difficulty)
        self.selected = [seq[0]["fr"], seq[0]["fc"]]
        end = seq[-1]
        return self.click(end["tr"], end["tc"]).get("ok")

    def is_over(self):
        return len(self.moves()) == 0

    def view(self):
        pieces = []
        for r in range(8):
            for c in range(8):
                cell = self.state["board"][r][c]
                if cell:
                    pieces.append({"r": r, "c": c, "kind": "checker", "color": cell["color"], "king": cell["king"]})
        highlights = []
        moves = self.moves()
        if self.selected:
            highlights.append({"r": self.selected[0], "c": self.selected[1], "kind": "select"})
            for seq in moves:
                if seq[0]["fr"] == self.selected[0] and seq[0]["fc"] == self.selected[1]:
                    end = seq[-1]
                    highlights.append({"r": end["tr"], "c": end["tc"], "kind": "capture" if any(step.get("mr") is not None for step in seq) else "move"})
        if self.last_move:
            highlights.append({"r": self.last_move["fr"], "c": self.last_move["fc"], "kind": "last"})
            highlights.append({"r": self.last_move["tr"], "c": self.last_move["tc"], "kind": "last"})
        over = self.is_over()
        return {
            "board": {"type": "squares", "rows": 8, "cols": 8, "theme": "checkers"},
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "白方" if self.state["turn"] == "w" else "黑方",
            "status": "對局結束" if over else ("白方行棋" if self.state["turn"] == "w" else "黑方行棋"),
            "over": over,
            "result": ("黑方勝" if self.state["turn"] == "w" else "白方勝") if over else "",
            "history": self.history,
            "extra": [],
        }
