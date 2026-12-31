import copy
import random


DIFFICULTIES = ("easy", "normal", "hard", "expert")


def clone(value):
    return copy.deepcopy(value)


def in_bounds(r, c, rows, cols):
    return 0 <= r < rows and 0 <= c < cols


def pick_best(scored, difficulty):
    if not scored:
        return None
    scored = sorted(scored, key=lambda item: item["score"], reverse=True)
    if difficulty == "easy":
        pool = scored[: min(6, len(scored))]
        return random.choice(pool)["move"]
    if difficulty == "normal":
        best = scored[0]["score"]
        pool = [item for item in scored if item["score"] >= best - 8][:3]
        return random.choice(pool)["move"]
    return scored[0]["move"]


def time_budget(difficulty):
    return {"easy": 0.04, "normal": 0.22, "hard": 0.7, "expert": 2.0}[difficulty]


def search_depth(difficulty, expert_depth):
    return {"easy": 1, "normal": 2, "hard": 3, "expert": expert_depth}[difficulty]
