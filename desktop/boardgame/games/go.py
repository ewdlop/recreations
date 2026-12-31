import math
import random
import time

from ..util import clone, in_bounds, pick_best, time_budget

DIRS = [(0, 1), (0, -1), (1, 0), (-1, 0)]
FILES = "ABCDEFGHJKLMNOPQRST"


def empty_board(size):
    return [[None] * size for _ in range(size)]


def board_key(board):
    return "/".join("".join(cell or "." for cell in row) for row in board)


def neighbors(r, c, size):
    return [(r + dr, c + dc) for dr, dc in DIRS if in_bounds(r + dr, c + dc, size, size)]


def collect_group(board, r, c):
    color = board[r][c]
    size = len(board)
    stones = []
    liberties = set()
    seen = {(r, c)}
    stack = [(r, c)]
    while stack:
        cr, cc = stack.pop()
        stones.append((cr, cc))
        for nr, nc in neighbors(cr, cc, size):
            if not board[nr][nc]:
                liberties.add((nr, nc))
            elif board[nr][nc] == color and (nr, nc) not in seen:
                seen.add((nr, nc))
                stack.append((nr, nc))
    return {"stones": stones, "liberties": liberties}


def try_play(state, r, c, color):
    if state["board"][r][c]:
        return None
    board = [row[:] for row in state["board"]]
    board[r][c] = color
    foe = "w" if color == "b" else "b"
    captured = []
    seen = set()
    for nr, nc in neighbors(r, c, len(board)):
        if board[nr][nc] != foe or (nr, nc) in seen:
            continue
        group = collect_group(board, nr, nc)
        seen.update(group["stones"])
        if not group["liberties"]:
            for gr, gc in group["stones"]:
                board[gr][gc] = None
                captured.append((gr, gc))
    own = collect_group(board, r, c)
    if not own["liberties"]:
        return None
    key = board_key(board)
    if key == state["ko"]:
        return None
    return {"board": board, "captured": captured, "key": key}


def legal_moves(state):
    size = len(state["board"])
    return [(r, c) for r in range(size) for c in range(size) if try_play(state, r, c, state["turn"])]


def score_board(board):
    size = len(board)
    black = white = 0
    for row in board:
        for cell in row:
            if cell == "b":
                black += 1
            elif cell == "w":
                white += 1
    seen = set()
    for r in range(size):
        for c in range(size):
            if board[r][c] or (r, c) in seen:
                continue
            region = []
            colors = set()
            stack = [(r, c)]
            seen.add((r, c))
            while stack:
                cr, cc = stack.pop()
                region.append((cr, cc))
                for nr, nc in neighbors(cr, cc, size):
                    if not board[nr][nc]:
                        if (nr, nc) not in seen:
                            seen.add((nr, nc))
                            stack.append((nr, nc))
                    else:
                        colors.add(board[nr][nc])
            if len(colors) == 1:
                color = next(iter(colors))
                if color == "b":
                    black += len(region)
                else:
                    white += len(region)
    return {"black": black, "white": white}


def komi_for(size):
    if size <= 9:
        return 5.5
    if size <= 13:
        return 6.5
    return 7.5


def coord_label(size, r, c):
    return f"{FILES[c]}{size - r}"


def score_move(state, r, c, last_move):
    color = state["turn"]
    foe = "w" if color == "b" else "b"
    played = try_play(state, r, c, color)
    if not played:
        return None
    score = len(played["captured"]) * 48
    group = collect_group(played["board"], r, c)
    score += len(group["liberties"]) * 4
    if len(group["liberties"]) == 1 and not played["captured"]:
        score -= 22
    size = len(state["board"])
    center = (size - 1) / 2
    score += max(0, 7 - (abs(r - center) + abs(c - center)) * 0.35)
    if last_move:
        dist = abs(r - last_move[0]) + abs(c - last_move[1])
        if dist <= 2:
            score += 9
    seen = set()
    for nr, nc in neighbors(r, c, size):
        if played["board"][nr][nc] == foe and (nr, nc) not in seen:
            enemy = collect_group(played["board"], nr, nc)
            seen.update(enemy["stones"])
            if len(enemy["liberties"]) == 1:
                score += 16
        elif state["board"][nr][nc] == color:
            own = collect_group(state["board"], nr, nc)
            if len(own["liberties"]) == 1:
                score += 20
    around = neighbors(r, c, size)
    if around and all(state["board"][nr][nc] == color for nr, nc in around):
        score -= 30
    return {"r": r, "c": c, "score": score}


def rank_moves(state, last_move):
    ranked = []
    size = len(state["board"])
    for r in range(size):
        for c in range(size):
            item = score_move(state, r, c, last_move)
            if item:
                ranked.append(item)
    ranked.sort(key=lambda item: item["score"], reverse=True)
    return ranked


def apply_play(state, move):
    nxt = clone(state)
    if move is None:
        nxt["passes"] += 1
        nxt["ko"] = None
        nxt["turn"] = "w" if state["turn"] == "b" else "b"
        nxt["last"] = None
        return nxt
    played = try_play(state, move[0], move[1], state["turn"])
    prev = board_key(state["board"])
    nxt["board"] = played["board"]
    nxt["ko"] = prev if len(played["captured"]) == 1 else None
    nxt["passes"] = 0
    nxt["turn"] = "w" if state["turn"] == "b" else "b"
    nxt["last"] = move
    return nxt


def winner_of(state):
    scored = score_board(state["board"])
    white = scored["white"] + komi_for(len(state["board"]))
    return "b" if scored["black"] > white else "w"


class Node:
    def __init__(self, state, parent=None, move=None):
        self.state = state
        self.parent = parent
        self.move = move
        self.children = []
        self.visits = 0
        self.wins = 0.0
        self.untried = None

    def expandables(self):
        if self.untried is None:
            ranked = rank_moves(self.state, self.state.get("last"))
            self.untried = [(item["r"], item["c"]) for item in ranked[:18]]
            self.untried.append(None)
        return self.untried


def uct(child, parent_visits):
    if child.visits == 0:
        return float("inf")
    return child.wins / child.visits + 1.35 * math.sqrt(math.log(parent_visits) / child.visits)


def playout(state, root_color):
    current = clone(state)
    size = len(current["board"])
    for _ in range(size * size):
        if current["passes"] >= 2:
            break
        ranked = rank_moves(current, current.get("last"))
        if not ranked or (len([cell for row in current["board"] for cell in row if cell]) > size * size * 0.78 and ranked[0]["score"] < 10):
            current = apply_play(current, None)
            continue
        pick = ranked[0] if random.random() < 0.72 else random.choice(ranked[: min(5, len(ranked))])
        current = apply_play(current, (pick["r"], pick["c"]))
    return 1.0 if winner_of(current) == root_color else 0.0


def mcts_move(state, seconds):
    root_color = state["turn"]
    root = Node(clone(state))
    deadline = time.perf_counter() + seconds
    sims = 0
    while time.perf_counter() < deadline and sims < 900:
        node = root
        while not node.expandables() and node.children and node.state["passes"] < 2:
            node = max(node.children, key=lambda child: uct(child, node.visits))
        if node.state["passes"] < 2 and node.expandables():
            move = node.untried.pop(0)
            child = Node(apply_play(node.state, move), node, move)
            node.children.append(child)
            node = child
        result = playout(node.state, root_color)
        while node:
            node.visits += 1
            # wins stored from root player's perspective; child value is for the player who just moved? 
            # Simpler: store root win rate on every node.
            node.wins += result
            node = node.parent
        sims += 1
    if not root.children:
        ranked = rank_moves(state, state.get("last"))
        return (ranked[0]["r"], ranked[0]["c"]) if ranked else None
    best = max(root.children, key=lambda child: child.visits)
    return best.move


class GoGame:
    id = "go"
    name = "圍棋"
    tag = "GO"
    blurb = "提子、打劫、虛手與中國規則數子。可顯示下子建議；專家級使用蒙地卡羅搜尋。"
    sides = [("b", "黑棋"), ("w", "白棋")]
    sizes = [(9, "9 × 9"), (13, "13 × 13"), (19, "19 × 19")]

    def __init__(self, size=9):
        self.reset(size or 9)

    def reset(self, size=None):
        self.size = int(size or self.size or 9)
        self.state = {
            "board": empty_board(self.size),
            "turn": "b",
            "ko": None,
            "passes": 0,
            "captures": {"b": 0, "w": 0},
            "last": None,
        }
        self.history = []
        self.snapshots = []
        self.last_move = None
        self.result = None
        self.hints = []
        self.show_hints = False

    def snapshot(self):
        self.snapshots.append({
            "state": clone(self.state),
            "history": self.history[:],
            "last_move": clone(self.last_move),
            "result": clone(self.result),
            "hints": clone(self.hints),
            "show_hints": self.show_hints,
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = prev["state"]
        self.history = prev["history"]
        self.last_move = prev["last_move"]
        self.result = prev["result"]
        self.hints = prev["hints"]
        self.show_hints = prev["show_hints"]
        return True

    def suggest(self):
        if self.result:
            return False
        if self.show_hints:
            self.show_hints = False
            self.hints = []
            return True
        self.hints = rank_moves(self.state, self.last_move)[:5]
        self.show_hints = bool(self.hints)
        return self.show_hints

    def finish_if_needed(self):
        if self.state["passes"] < 2:
            return
        scored = score_board(self.state["board"])
        komi = komi_for(self.size)
        white = scored["white"] + komi
        self.result = {
            "black": scored["black"],
            "white": white,
            "komi": komi,
            "winner": "b" if scored["black"] > white else "w",
            "text": f"黑 {scored['black']} 子，白 {scored['white']} + 貼目 {komi} = {white}",
        }

    def play(self, r, c):
        color = self.state["turn"]
        played = try_play(self.state, r, c, color)
        if not played:
            return False
        self.snapshot()
        prev_key = board_key(self.snapshots[-1]["state"]["board"])
        self.state["board"] = played["board"]
        self.state["captures"][color] += len(played["captured"])
        self.state["ko"] = prev_key if len(played["captured"]) == 1 else None
        self.state["passes"] = 0
        self.state["turn"] = "w" if color == "b" else "b"
        self.state["last"] = [r, c]
        self.last_move = [r, c]
        self.hints = []
        self.show_hints = False
        extra = f" 提{len(played['captured'])}" if played["captured"] else ""
        self.history.append(f"{'黑' if color == 'b' else '白'} {coord_label(self.size, r, c)}{extra}")
        return True

    def pass_move(self):
        if self.result:
            return False
        self.snapshot()
        self.state["passes"] += 1
        self.state["ko"] = None
        self.history.append(f"{'黑' if self.state['turn'] == 'b' else '白'} 虛手")
        self.state["turn"] = "w" if self.state["turn"] == "b" else "b"
        self.state["last"] = None
        self.last_move = None
        self.hints = []
        self.show_hints = False
        self.finish_if_needed()
        return True

    def click(self, r, c):
        if self.result:
            return {"ok": False}
        return {"ok": self.play(r, c)}

    def extra(self, action):
        if action == "hint":
            return self.suggest()
        if action == "pass":
            return self.pass_move()
        return False

    def ai_move(self, difficulty):
        if self.result:
            return False
        ranked = rank_moves(self.state, self.last_move)
        filled = sum(1 for row in self.state["board"] for cell in row if cell)
        if not ranked or (filled > self.size * self.size * 0.72 and ranked[0]["score"] < 12):
            return self.pass_move()
        if difficulty == "expert":
            move = mcts_move(self.state, time_budget("expert"))
            if move is None:
                return self.pass_move()
            return self.play(move[0], move[1])
        scored = []
        for item in ranked:
            score = item["score"]
            if difficulty != "hard":
                score += random.random() * 16
            if difficulty == "easy":
                score += random.random() * 24
            scored.append({"move": [item["r"], item["c"]], "score": score})
        move = pick_best(scored, "hard" if difficulty == "hard" else difficulty)
        return self.play(move[0], move[1])

    def is_over(self):
        return bool(self.result)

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
        if self.show_hints:
            for index, hint in enumerate(self.hints):
                highlights.append({"r": hint["r"], "c": hint["c"], "kind": "hint", "rank": index + 1})
        status = f"{'黑棋' if self.state['turn'] == 'b' else '白棋'}行棋 · 黑提 {self.state['captures']['b']} · 白提 {self.state['captures']['w']}"
        if self.show_hints and self.hints:
            labels = " ".join(f"{i + 1}.{coord_label(self.size, hint['r'], hint['c'])}" for i, hint in enumerate(self.hints))
            status += f" · 建議 {labels}"
        result = ""
        if self.result:
            status = "對局結束"
            result = f"{'黑勝' if self.result['winner'] == 'b' else '白勝'}。{self.result['text']}"
        extra = [] if self.result else [
            {"id": "hint", "label": "隱藏建議" if self.show_hints else "下子建議"},
            {"id": "pass", "label": "虛手"},
        ]
        return {
            "board": {"type": "intersections", "rows": self.size, "cols": self.size, "theme": "kaya"},
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "黑棋" if self.state["turn"] == "b" else "白棋",
            "status": status,
            "over": bool(self.result),
            "result": result,
            "history": self.history,
            "extra": extra,
        }
