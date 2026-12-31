from ..search import Timeout, alphabeta, iterative_search
from ..util import clone, in_bounds, pick_best, search_depth, time_budget

START = [
    ["r", "n", "b", "q", "k", "b", "n", "r"],
    ["p", "p", "p", "p", "p", "p", "p", "p"],
    [None, None, None, None, None, None, None, None],
    [None, None, None, None, None, None, None, None],
    [None, None, None, None, None, None, None, None],
    [None, None, None, None, None, None, None, None],
    ["P", "P", "P", "P", "P", "P", "P", "P"],
    ["R", "N", "B", "Q", "K", "B", "N", "R"],
]
VALUE = {"p": 100, "n": 320, "b": 330, "r": 500, "q": 900, "k": 20000}
KNIGHT = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]
KING = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
BISHOP = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
ROOK = [(-1, 0), (1, 0), (0, -1), (0, 1)]
PST = {
    "p": [
        [0, 0, 0, 0, 0, 0, 0, 0],
        [50, 50, 50, 50, 50, 50, 50, 50],
        [10, 10, 20, 30, 30, 20, 10, 10],
        [5, 5, 10, 25, 25, 10, 5, 5],
        [0, 0, 0, 20, 20, 0, 0, 0],
        [5, -5, -10, 0, 0, -10, -5, 5],
        [5, 10, 10, -20, -20, 10, 10, 5],
        [0, 0, 0, 0, 0, 0, 0, 0],
    ],
    "n": [
        [-50, -40, -30, -30, -30, -30, -40, -50],
        [-40, -20, 0, 0, 0, 0, -20, -40],
        [-30, 0, 10, 15, 15, 10, 0, -30],
        [-30, 5, 15, 20, 20, 15, 5, -30],
        [-30, 0, 15, 20, 20, 15, 0, -30],
        [-30, 5, 10, 15, 15, 10, 5, -30],
        [-40, -20, 0, 5, 5, 0, -20, -40],
        [-50, -40, -30, -30, -30, -30, -40, -50],
    ],
    "b": [
        [-20, -10, -10, -10, -10, -10, -10, -20],
        [-10, 0, 0, 0, 0, 0, 0, -10],
        [-10, 0, 5, 10, 10, 5, 0, -10],
        [-10, 5, 5, 10, 10, 5, 5, -10],
        [-10, 0, 10, 10, 10, 10, 0, -10],
        [-10, 10, 10, 10, 10, 10, 10, -10],
        [-10, 5, 0, 0, 0, 0, 5, -10],
        [-20, -10, -10, -10, -10, -10, -10, -20],
    ],
    "r": [
        [0, 0, 0, 0, 0, 0, 0, 0],
        [5, 10, 10, 10, 10, 10, 10, 5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [-5, 0, 0, 0, 0, 0, 0, -5],
        [0, 0, 0, 5, 5, 0, 0, 0],
    ],
    "q": [
        [-20, -10, -10, -5, -5, -10, -10, -20],
        [-10, 0, 0, 0, 0, 0, 0, -10],
        [-10, 0, 5, 5, 5, 5, 0, -10],
        [-5, 0, 5, 5, 5, 5, 0, -5],
        [0, 0, 5, 5, 5, 5, 0, -5],
        [-10, 5, 5, 5, 5, 5, 0, -10],
        [-10, 0, 5, 0, 0, 0, 0, -10],
        [-20, -10, -10, -5, -5, -10, -10, -20],
    ],
    "k": [
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-30, -40, -40, -50, -50, -40, -40, -30],
        [-20, -30, -30, -40, -40, -30, -30, -20],
        [-10, -20, -20, -20, -20, -20, -20, -10],
        [20, 20, 0, 0, 0, 0, 20, 20],
        [20, 30, 10, 0, 0, 10, 30, 20],
    ],
}


def color_of(piece):
    if not piece:
        return None
    return "w" if piece.isupper() else "b"


def type_of(piece):
    return piece.lower() if piece else None


def algebraic(r, c):
    return f"{'abcdefgh'[c]}{8 - r}"


def find_king(board, color):
    king = "K" if color == "w" else "k"
    for r in range(8):
        for c in range(8):
            if board[r][c] == king:
                return r, c
    return None


def attacked(board, r, c, by):
    pawn_dir = 1 if by == "w" else -1
    pawn = "P" if by == "w" else "p"
    for dc in (-1, 1):
        pr, pc = r + pawn_dir, c + dc
        if in_bounds(pr, pc, 8, 8) and board[pr][pc] == pawn:
            return True
    for dr, dc in KNIGHT:
        nr, nc = r + dr, c + dc
        if in_bounds(nr, nc, 8, 8) and board[nr][nc] and color_of(board[nr][nc]) == by and type_of(board[nr][nc]) == "n":
            return True
    for dr, dc in KING:
        nr, nc = r + dr, c + dc
        if in_bounds(nr, nc, 8, 8) and board[nr][nc] and color_of(board[nr][nc]) == by and type_of(board[nr][nc]) == "k":
            return True
    for dirs, kind in ((BISHOP, "b"), (ROOK, "r")):
        for dr, dc in dirs:
            nr, nc = r + dr, c + dc
            while in_bounds(nr, nc, 8, 8):
                piece = board[nr][nc]
                if piece:
                    if color_of(piece) == by and type_of(piece) in (kind, "q"):
                        return True
                    break
                nr += dr
                nc += dc
    return False


def in_check(board, color):
    king = find_king(board, color)
    if not king:
        return True
    return attacked(board, king[0], king[1], "b" if color == "w" else "w")


def add_slide(board, moves, r, c, dirs, color):
    for dr, dc in dirs:
        nr, nc = r + dr, c + dc
        while in_bounds(nr, nc, 8, 8):
            target = board[nr][nc]
            if not target:
                moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
            else:
                if color_of(target) != color:
                    moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                break
            nr += dr
            nc += dc


def pseudo_moves(state, color):
    board, castle, ep = state["board"], state["castle"], state["ep"]
    moves = []
    for r in range(8):
        for c in range(8):
            piece = board[r][c]
            if not piece or color_of(piece) != color:
                continue
            kind = type_of(piece)
            if kind == "p":
                direction = -1 if color == "w" else 1
                start = 6 if color == "w" else 1
                last = 0 if color == "w" else 7
                one = r + direction
                if in_bounds(one, c, 8, 8) and not board[one][c]:
                    if one == last:
                        for promo in "qrbn":
                            moves.append({"fr": r, "fc": c, "tr": one, "tc": c, "promo": promo})
                    else:
                        moves.append({"fr": r, "fc": c, "tr": one, "tc": c})
                        two = r + direction * 2
                        if r == start and not board[two][c]:
                            moves.append({"fr": r, "fc": c, "tr": two, "tc": c, "double": True})
                for dc in (-1, 1):
                    nr, nc = r + direction, c + dc
                    if not in_bounds(nr, nc, 8, 8):
                        continue
                    target = board[nr][nc]
                    if target and color_of(target) != color:
                        if nr == last:
                            for promo in "qrbn":
                                moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc, "promo": promo})
                        else:
                            moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                    elif ep and ep[0] == nr and ep[1] == nc:
                        moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc, "ep": True})
            elif kind == "n":
                for dr, dc in KNIGHT:
                    nr, nc = r + dr, c + dc
                    if in_bounds(nr, nc, 8, 8) and (not board[nr][nc] or color_of(board[nr][nc]) != color):
                        moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
            elif kind == "k":
                for dr, dc in KING:
                    nr, nc = r + dr, c + dc
                    if in_bounds(nr, nc, 8, 8) and (not board[nr][nc] or color_of(board[nr][nc]) != color):
                        moves.append({"fr": r, "fc": c, "tr": nr, "tc": nc})
                rights = castle[color]
                row = 7 if color == "w" else 0
                enemy = "b" if color == "w" else "w"
                if r == row and c == 4 and not attacked(board, row, 4, enemy):
                    if rights["k"] and not board[row][5] and not board[row][6] and not attacked(board, row, 5, enemy) and not attacked(board, row, 6, enemy):
                        moves.append({"fr": r, "fc": c, "tr": row, "tc": 6, "castle": "k"})
                    if rights["q"] and not board[row][1] and not board[row][2] and not board[row][3] and not attacked(board, row, 3, enemy) and not attacked(board, row, 2, enemy):
                        moves.append({"fr": r, "fc": c, "tr": row, "tc": 2, "castle": "q"})
            elif kind == "b":
                add_slide(board, moves, r, c, BISHOP, color)
            elif kind == "r":
                add_slide(board, moves, r, c, ROOK, color)
            elif kind == "q":
                add_slide(board, moves, r, c, BISHOP + ROOK, color)
    return moves


def apply_move(state, move):
    nxt = {
        "board": [row[:] for row in state["board"]],
        "turn": "b" if state["turn"] == "w" else "w",
        "castle": clone(state["castle"]),
        "ep": None,
        "half": state["half"] + 1,
    }
    piece = nxt["board"][move["fr"]][move["fc"]]
    captured = nxt["board"][move["tr"]][move["tc"]]
    nxt["board"][move["tr"]][move["tc"]] = (move["promo"].upper() if color_of(piece) == "w" else move["promo"]) if move.get("promo") else piece
    nxt["board"][move["fr"]][move["fc"]] = None
    if type_of(piece) == "p" or captured:
        nxt["half"] = 0
    if move.get("double"):
        nxt["ep"] = [(move["fr"] + move["tr"]) // 2, move["fc"]]
    if move.get("ep"):
        nxt["board"][move["fr"]][move["tc"]] = None
    if move.get("castle") == "k":
        nxt["board"][move["tr"]][5] = nxt["board"][move["tr"]][7]
        nxt["board"][move["tr"]][7] = None
    if move.get("castle") == "q":
        nxt["board"][move["tr"]][3] = nxt["board"][move["tr"]][0]
        nxt["board"][move["tr"]][0] = None
    if piece == "K":
        nxt["castle"]["w"] = {"k": False, "q": False}
    if piece == "k":
        nxt["castle"]["b"] = {"k": False, "q": False}
    if piece == "R" and move["fr"] == 7 and move["fc"] == 0:
        nxt["castle"]["w"]["q"] = False
    if piece == "R" and move["fr"] == 7 and move["fc"] == 7:
        nxt["castle"]["w"]["k"] = False
    if piece == "r" and move["fr"] == 0 and move["fc"] == 0:
        nxt["castle"]["b"]["q"] = False
    if piece == "r" and move["fr"] == 0 and move["fc"] == 7:
        nxt["castle"]["b"]["k"] = False
    if move["tr"] == 7 and move["tc"] == 0:
        nxt["castle"]["w"]["q"] = False
    if move["tr"] == 7 and move["tc"] == 7:
        nxt["castle"]["w"]["k"] = False
    if move["tr"] == 0 and move["tc"] == 0:
        nxt["castle"]["b"]["q"] = False
    if move["tr"] == 0 and move["tc"] == 7:
        nxt["castle"]["b"]["k"] = False
    return nxt


def legal_moves(state, color=None):
    color = color or state["turn"]
    probe = dict(state)
    probe["turn"] = color
    return [move for move in pseudo_moves(probe, color) if not in_check(apply_move(probe, move)["board"], color)]


def evaluate(state):
    score = 0
    bishops = {"w": 0, "b": 0}
    for r in range(8):
        for c in range(8):
            piece = state["board"][r][c]
            if not piece:
                continue
            kind = type_of(piece)
            color = color_of(piece)
            pst = PST[kind][r][c] if color == "w" else PST[kind][7 - r][c]
            value = VALUE[kind] + pst
            score += value if color == "w" else -value
            if kind == "b":
                bishops[color] += 1
    if bishops["w"] >= 2:
        score += 28
    if bishops["b"] >= 2:
        score -= 28
    return score


def order_moves(state, moves):
    def key(move):
        target = state["board"][move["tr"]][move["tc"]]
        attacker = state["board"][move["fr"]][move["fc"]]
        score = 0
        if target:
            score += 10 * VALUE[type_of(target)] - VALUE[type_of(attacker)]
        if move.get("promo"):
            score += 800
        if move.get("castle"):
            score += 60
        return score
    return sorted(moves, key=key, reverse=True)


def terminal(state):
    moves = legal_moves(state)
    if moves:
        return None
    if in_check(state["board"], state["turn"]):
        return -100000 if state["turn"] == "w" else 100000
    return 0


def quiesce(state, alpha, beta, maximizing, deadline):
    import time
    if time.perf_counter() > deadline:
        raise Timeout()
    stand = evaluate(state)
    if maximizing:
        if stand >= beta:
            return beta
        alpha = max(alpha, stand)
    else:
        if stand <= alpha:
            return alpha
        beta = min(beta, stand)
    captures = [move for move in legal_moves(state) if state["board"][move["tr"]][move["tc"]] or move.get("ep") or move.get("promo")]
    for move in order_moves(state, captures)[:12]:
        score = quiesce(apply_move(state, move), alpha, beta, not maximizing, deadline)
        if maximizing:
            alpha = max(alpha, score)
            if alpha >= beta:
                return beta
        else:
            beta = min(beta, score)
            if alpha >= beta:
                return alpha
    return alpha if maximizing else beta


def search_best(state, difficulty):
    moves = legal_moves(state)
    if not moves:
        return None
    if difficulty == "easy":
        scored = []
        for move in moves:
            nxt = apply_move(state, move)
            capture = 20 if state["board"][move["tr"]][move["tc"]] else 0
            base = evaluate(nxt) if state["turn"] == "w" else -evaluate(nxt)
            scored.append({"move": move, "score": base + capture})
        return pick_best(scored, "easy")
    maximizing = state["turn"] == "w"
    depth = search_depth(difficulty, 6)
    qfn = quiesce if difficulty in ("hard", "expert") else None
    return iterative_search(
        evaluate, legal_moves, apply_move, terminal, state, maximizing, depth, time_budget(difficulty), order_moves, qfn
    )


def move_text(state, move):
    piece = state["board"][move["fr"]][move["fc"]]
    capture = state["board"][move["tr"]][move["tc"]] or move.get("ep")
    names = {"k": "國王", "q": "皇后", "r": "城堡", "b": "主教", "n": "騎士", "p": "士兵"}
    promo = f"={names[move['promo']]}" if move.get("promo") else ""
    if move.get("castle") == "k":
        return "短易位"
    if move.get("castle") == "q":
        return "長易位"
    return f"{names[type_of(piece)]}{algebraic(move['fr'], move['fc'])}{'×' if capture else '-'}{algebraic(move['tr'], move['tc'])}{promo}"


class ChessGame:
    id = "chess"
    name = "西洋棋"
    tag = "CHESS"
    blurb = "王車易位、吃過路兵與兵升變。專家級會做更深的搜尋與吃子延伸。"
    sides = [("w", "白方"), ("b", "黑方")]
    sizes = None

    def __init__(self, size=None):
        self.size = 8
        self.reset()

    def reset(self, size=None):
        self.state = {
            "board": [row[:] for row in START],
            "turn": "w",
            "castle": {"w": {"k": True, "q": True}, "b": {"k": True, "q": True}},
            "ep": None,
            "half": 0,
        }
        self.selected = None
        self.pending_promo = None
        self.history = []
        self.snapshots = []
        self.last_move = None

    def snapshot(self):
        self.snapshots.append({
            "state": clone(self.state),
            "selected": self.selected,
            "pending_promo": clone(self.pending_promo),
            "history": self.history[:],
            "last_move": clone(self.last_move),
        })

    def undo(self):
        if not self.snapshots:
            return False
        prev = self.snapshots.pop()
        self.state = prev["state"]
        self.selected = prev["selected"]
        self.pending_promo = prev["pending_promo"]
        self.history = prev["history"]
        self.last_move = prev["last_move"]
        return True

    def legal_from(self, r, c):
        return [move for move in legal_moves(self.state) if move["fr"] == r and move["fc"] == c]

    def finish_move(self, move):
        self.history.append(move_text(self.state, move))
        self.state = apply_move(self.state, move)
        self.last_move = move
        self.selected = None
        self.pending_promo = None

    def click(self, r, c):
        if self.pending_promo or self.is_over():
            return {"ok": False}
        piece = self.state["board"][r][c]
        if self.selected:
            options = [move for move in self.legal_from(*self.selected) if move["tr"] == r and move["tc"] == c]
            if options:
                self.snapshot()
                if any(move.get("promo") for move in options):
                    self.pending_promo = {"r": r, "c": c, "options": options}
                    return {"ok": True, "promo": True}
                self.finish_move(options[0])
                return {"ok": True}
        if piece and color_of(piece) == self.state["turn"]:
            self.selected = [r, c]
            return {"ok": True, "select": True}
        self.selected = None
        return {"ok": False}

    def promote(self, kind):
        if not self.pending_promo:
            return False
        move = next((item for item in self.pending_promo["options"] if item.get("promo") == kind), self.pending_promo["options"][0])
        self.finish_move(move)
        return True

    def ai_move(self, difficulty):
        move = search_best(self.state, difficulty)
        if not move:
            return False
        self.snapshot()
        self.finish_move(move)
        return True

    def is_over(self):
        return len(legal_moves(self.state)) == 0

    def view(self):
        pieces = []
        for r in range(8):
            for c in range(8):
                piece = self.state["board"][r][c]
                if piece:
                    pieces.append({"r": r, "c": c, "kind": type_of(piece), "color": color_of(piece), "glyph": piece})
        highlights = []
        if self.selected:
            highlights.append({"r": self.selected[0], "c": self.selected[1], "kind": "select"})
            for move in self.legal_from(*self.selected):
                capture = self.state["board"][move["tr"]][move["tc"]] or move.get("ep")
                highlights.append({"r": move["tr"], "c": move["tc"], "kind": "capture" if capture else "move"})
        if self.last_move:
            highlights.append({"r": self.last_move["fr"], "c": self.last_move["fc"], "kind": "last"})
            highlights.append({"r": self.last_move["tr"], "c": self.last_move["tc"], "kind": "last"})
        over = self.is_over()
        check = in_check(self.state["board"], self.state["turn"])
        status = "白方行棋" if self.state["turn"] == "w" else "黑方行棋"
        result = ""
        if over and check:
            result = "黑方將死白方" if self.state["turn"] == "w" else "白方將死黑方"
            status = "將死"
        elif over:
            result = "無子可動，和棋"
            status = "和棋"
        elif check:
            status += " · 將軍"
        if self.pending_promo:
            status = "請選擇升變棋子"
        return {
            "board": {"type": "squares", "rows": 8, "cols": 8, "theme": "chess"},
            "pieces": pieces,
            "highlights": highlights,
            "turn": self.state["turn"],
            "turnLabel": "白方" if self.state["turn"] == "w" else "黑方",
            "status": status,
            "over": over,
            "result": result,
            "history": self.history,
            "pendingPromo": bool(self.pending_promo),
            "extra": [],
        }
