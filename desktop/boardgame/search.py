import time


class Timeout(Exception):
    pass


def alphabeta(eval_fn, moves_fn, apply_fn, terminal_fn, state, depth, alpha, beta, maximizing, deadline, order_fn=None, quiesce_fn=None):
    if time.perf_counter() > deadline:
        raise Timeout()
    terminal = terminal_fn(state)
    if terminal is not None:
        return terminal
    if depth <= 0:
        if quiesce_fn:
            return quiesce_fn(state, alpha, beta, maximizing, deadline)
        return eval_fn(state)
    moves = moves_fn(state)
    if order_fn:
        moves = order_fn(state, moves)
    if maximizing:
        best = float("-inf")
        for move in moves:
            score = alphabeta(
                eval_fn, moves_fn, apply_fn, terminal_fn, apply_fn(state, move),
                depth - 1, alpha, beta, False, deadline, order_fn, quiesce_fn,
            )
            best = max(best, score)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    best = float("inf")
    for move in moves:
        score = alphabeta(
            eval_fn, moves_fn, apply_fn, terminal_fn, apply_fn(state, move),
            depth - 1, alpha, beta, True, deadline, order_fn, quiesce_fn,
        )
        best = min(best, score)
        beta = min(beta, best)
        if beta <= alpha:
            break
    return best


def iterative_search(eval_fn, moves_fn, apply_fn, terminal_fn, state, maximizing, max_depth, seconds, order_fn=None, quiesce_fn=None):
    moves = moves_fn(state)
    if not moves:
        return None
    if order_fn:
        moves = order_fn(state, moves)
    deadline = time.perf_counter() + seconds
    best_move = moves[0]
    for depth in range(1, max_depth + 1):
        current_best = best_move
        current_score = float("-inf") if maximizing else float("inf")
        try:
            for move in moves:
                score = alphabeta(
                    eval_fn, moves_fn, apply_fn, terminal_fn, apply_fn(state, move),
                    depth - 1, float("-inf"), float("inf"), not maximizing, deadline, order_fn, quiesce_fn,
                )
                if maximizing and score > current_score:
                    current_score = score
                    current_best = move
                elif not maximizing and score < current_score:
                    current_score = score
                    current_best = move
            best_move = current_best
            moves = [best_move] + [move for move in moves if move != best_move]
        except Timeout:
            break
        if time.perf_counter() > deadline:
            break
    return best_move
