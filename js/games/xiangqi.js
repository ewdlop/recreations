import { clone, inBounds, pickBest } from "../util.js";

const START = [
  ["r", "n", "b", "a", "k", "a", "b", "n", "r"],
  [null, null, null, null, null, null, null, null, null],
  [null, "c", null, null, null, null, null, "c", null],
  ["p", null, "p", null, "p", null, "p", null, "p"],
  [null, null, null, null, null, null, null, null, null],
  [null, null, null, null, null, null, null, null, null],
  ["P", null, "P", null, "P", null, "P", null, "P"],
  [null, "C", null, null, null, null, null, "C", null],
  [null, null, null, null, null, null, null, null, null],
  ["R", "N", "B", "A", "K", "A", "B", "N", "R"],
];

const VALUE = { k: 10000, a: 120, b: 120, n: 270, r: 600, c: 300, p: 70 };
const NAMES = {
  K: "帥", A: "仕", B: "相", N: "傌", R: "俥", C: "炮", P: "兵",
  k: "將", a: "士", b: "象", n: "馬", r: "車", c: "砲", p: "卒",
};
const ORTHO = [[-1, 0], [1, 0], [0, -1], [0, 1]];
const DIAG = [[-1, -1], [-1, 1], [1, -1], [1, 1]];
const HORSE = [
  [-2, -1, -1, 0], [-2, 1, -1, 0], [2, -1, 1, 0], [2, 1, 1, 0],
  [-1, -2, 0, -1], [1, -2, 0, -1], [-1, 2, 0, 1], [1, 2, 0, 1],
];
const ELEPHANT = [[-2, -2, -1, -1], [-2, 2, -1, 1], [2, -2, 1, -1], [2, 2, 1, 1]];

function colorOf(piece) {
  if (!piece) return null;
  return piece === piece.toUpperCase() ? "red" : "black";
}

function typeOf(piece) {
  return piece ? piece.toLowerCase() : null;
}

function palace(r, c, color) {
  if (c < 3 || c > 5) return false;
  return color === "red" ? r >= 7 && r <= 9 : r >= 0 && r <= 2;
}

function crossedRiver(r, color) {
  return color === "red" ? r <= 4 : r >= 5;
}

function findKing(board, color) {
  const king = color === "red" ? "K" : "k";
  for (let r = 0; r < 10; r += 1) {
    for (let c = 0; c < 9; c += 1) {
      if (board[r][c] === king) return [r, c];
    }
  }
  return null;
}

function flyingGeneral(board) {
  const red = findKing(board, "red");
  const black = findKing(board, "black");
  if (!red || !black || red[1] !== black[1]) return false;
  const [r1, r2] = red[0] < black[0] ? [red[0], black[0]] : [black[0], red[0]];
  for (let r = r1 + 1; r < r2; r += 1) {
    if (board[r][red[1]]) return false;
  }
  return true;
}

function rawMoves(board, color) {
  const moves = [];
  const push = (fr, fc, tr, tc) => {
    if (!inBounds(tr, tc, 10, 9)) return;
    const target = board[tr][tc];
    if (!target || colorOf(target) !== color) moves.push({ fr, fc, tr, tc });
  };
  for (let r = 0; r < 10; r += 1) {
    for (let c = 0; c < 9; c += 1) {
      const piece = board[r][c];
      if (!piece || colorOf(piece) !== color) continue;
      const kind = typeOf(piece);
      if (kind === "k") {
        for (const [dr, dc] of ORTHO) {
          const nr = r + dr;
          const nc = c + dc;
          if (palace(nr, nc, color)) push(r, c, nr, nc);
        }
      } else if (kind === "a") {
        for (const [dr, dc] of DIAG) {
          const nr = r + dr;
          const nc = c + dc;
          if (palace(nr, nc, color)) push(r, c, nr, nc);
        }
      } else if (kind === "b") {
        for (const [dr, dc, er, ec] of ELEPHANT) {
          const nr = r + dr;
          const nc = c + dc;
          if (!inBounds(nr, nc, 10, 9) || board[r + er][c + ec]) continue;
          if (color === "red" && nr < 5) continue;
          if (color === "black" && nr > 4) continue;
          push(r, c, nr, nc);
        }
      } else if (kind === "n") {
        for (const [dr, dc, lr, lc] of HORSE) {
          if (!inBounds(r + lr, c + lc, 10, 9) || board[r + lr][c + lc]) continue;
          push(r, c, r + dr, c + dc);
        }
      } else if (kind === "r") {
        for (const [dr, dc] of ORTHO) {
          let nr = r + dr;
          let nc = c + dc;
          while (inBounds(nr, nc, 10, 9)) {
            if (!board[nr][nc]) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
            else {
              if (colorOf(board[nr][nc]) !== color) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
              break;
            }
            nr += dr;
            nc += dc;
          }
        }
      } else if (kind === "c") {
        for (const [dr, dc] of ORTHO) {
          let nr = r + dr;
          let nc = c + dc;
          let jumped = false;
          while (inBounds(nr, nc, 10, 9)) {
            if (!jumped) {
              if (!board[nr][nc]) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
              else jumped = true;
            } else if (board[nr][nc]) {
              if (colorOf(board[nr][nc]) !== color) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
              break;
            }
            nr += dr;
            nc += dc;
          }
        }
      } else if (kind === "p") {
        const dir = color === "red" ? -1 : 1;
        push(r, c, r + dir, c);
        if (crossedRiver(r, color)) {
          push(r, c, r, c - 1);
          push(r, c, r, c + 1);
        }
      }
    }
  }
  return moves;
}

function applyMove(board, move) {
  const next = board.map((row) => row.slice());
  next[move.tr][move.tc] = next[move.fr][move.fc];
  next[move.fr][move.fc] = null;
  return next;
}

function attacked(board, r, c, by) {
  return rawMoves(board, by).some((move) => move.tr === r && move.tc === c) || (flyingGeneral(board) && findKing(board, by === "red" ? "black" : "red")?.[1] === c);
}

function inCheck(board, color) {
  if (flyingGeneral(board)) return true;
  const king = findKing(board, color);
  if (!king) return true;
  return rawMoves(board, color === "red" ? "black" : "red").some((move) => move.tr === king[0] && move.tc === king[1]);
}

function legalMoves(board, color) {
  return rawMoves(board, color).filter((move) => !inCheck(applyMove(board, move), color));
}

function evaluate(board) {
  let score = 0;
  for (let r = 0; r < 10; r += 1) {
    for (let c = 0; c < 9; c += 1) {
      const piece = board[r][c];
      if (!piece) continue;
      const kind = typeOf(piece);
      let value = VALUE[kind];
      if (kind === "p" && crossedRiver(r, colorOf(piece))) value += 40;
      score += colorOf(piece) === "red" ? value : -value;
    }
  }
  return score;
}

function searchBest(board, color, difficulty) {
  const moves = legalMoves(board, color);
  if (!moves.length) return null;
  if (difficulty === "easy") {
    const scored = moves.map((move) => {
      const next = applyMove(board, move);
      const capture = board[move.tr][move.tc] ? 30 : 0;
      const base = color === "red" ? evaluate(next) : -evaluate(next);
      return { move, score: base + capture + Math.random() * 40 };
    });
    return pickBest(scored, "easy");
  }
  const depth = difficulty === "hard" ? 2 : 1;
  const deadline = Date.now() + (difficulty === "hard" ? 800 : 250);
  let best = moves[0];
  let bestScore = -Infinity;
  const ordered = moves
    .map((move) => ({ move, cap: board[move.tr][move.tc] ? VALUE[typeOf(board[move.tr][move.tc])] : 0 }))
    .sort((a, b) => b.cap - a.cap)
    .map((item) => item.move);

  function ab(pos, side, d, alpha, beta) {
    if (Date.now() > deadline) return side === "red" ? evaluate(pos) : -evaluate(pos);
    const list = legalMoves(pos, side);
    if (!list.length) return inCheck(pos, side) ? -90000 : 0;
    if (d === 0) return side === "red" ? evaluate(pos) : -evaluate(pos);
    let bestLocal = -Infinity;
    for (const move of list) {
      const score = -ab(applyMove(pos, move), side === "red" ? "black" : "red", d - 1, -beta, -alpha);
      bestLocal = Math.max(bestLocal, score);
      alpha = Math.max(alpha, score);
      if (alpha >= beta) break;
    }
    return bestLocal;
  }

  for (const move of ordered) {
    const score = -ab(applyMove(board, move), color === "red" ? "black" : "red", depth, -Infinity, Infinity);
    if (score > bestScore) {
      bestScore = score;
      best = move;
    }
    if (Date.now() > deadline) break;
  }
  return best;
}

export function createXiangqi() {
  const game = {
    id: "xiangqi",
    name: "中國象棋",
    tag: "XIANGQI",
    blurb: "紅先黑後。含九宮、河界、蹩馬腿、塞象眼、炮翻山與將帥不可照面。",
    board: { type: "xiangqi", rows: 10, cols: 9, theme: "xiangqi" },
    sides: [
      { id: "red", label: "紅方" },
      { id: "black", label: "黑方" },
    ],
    sizes: null,
    state: null,
    selected: null,
    history: [],
    snapshots: [],
    lastMove: null,
    reset() {
      this.state = { board: START.map((row) => row.slice()), turn: "red" };
      this.selected = null;
      this.history = [];
      this.snapshots = [];
      this.lastMove = null;
    },
    snapshot() {
      this.snapshots.push({
        state: clone(this.state),
        selected: this.selected,
        history: this.history.slice(),
        lastMove: clone(this.lastMove),
      });
    },
    undo() {
      const prev = this.snapshots.pop();
      if (!prev) return false;
      this.state = prev.state;
      this.selected = prev.selected;
      this.history = prev.history;
      this.lastMove = prev.lastMove;
      return true;
    },
    legalFrom(r, c) {
      return legalMoves(this.state.board, this.state.turn).filter((move) => move.fr === r && move.fc === c);
    },
    click(r, c) {
      if (this.isOver()) return { ok: false };
      const piece = this.state.board[r][c];
      if (this.selected) {
        const move = this.legalFrom(this.selected[0], this.selected[1]).find((item) => item.tr === r && item.tc === c);
        if (move) {
          this.snapshot();
          const moving = this.state.board[move.fr][move.fc];
          const captured = this.state.board[move.tr][move.tc];
          this.history.push(`${NAMES[moving]}${captured ? "吃" : "走"}${NAMES[captured] || ""}`);
          this.state.board = applyMove(this.state.board, move);
          this.state.turn = this.state.turn === "red" ? "black" : "red";
          this.lastMove = move;
          this.selected = null;
          return { ok: true };
        }
      }
      if (piece && colorOf(piece) === this.state.turn) {
        this.selected = [r, c];
        return { ok: true };
      }
      this.selected = null;
      return { ok: false };
    },
    aiMove(difficulty) {
      const move = searchBest(this.state.board, this.state.turn, difficulty);
      if (!move) return false;
      this.selected = [move.fr, move.fc];
      return this.click(move.tr, move.tc).ok;
    },
    isOver() {
      return legalMoves(this.state.board, this.state.turn).length === 0;
    },
    getView() {
      const pieces = [];
      for (let r = 0; r < 10; r += 1) {
        for (let c = 0; c < 9; c += 1) {
          const piece = this.state.board[r][c];
          if (!piece) continue;
          pieces.push({ r, c, kind: "xiangqi", color: colorOf(piece), label: NAMES[piece] });
        }
      }
      const highlights = [];
      if (this.selected) {
        highlights.push({ r: this.selected[0], c: this.selected[1], kind: "select" });
        for (const move of this.legalFrom(this.selected[0], this.selected[1])) {
          highlights.push({ r: move.tr, c: move.tc, kind: this.state.board[move.tr][move.tc] ? "capture" : "move" });
        }
      }
      if (this.lastMove) {
        highlights.push({ r: this.lastMove.fr, c: this.lastMove.fc, kind: "last" });
        highlights.push({ r: this.lastMove.tr, c: this.lastMove.tc, kind: "last" });
      }
      const over = this.isOver();
      const check = inCheck(this.state.board, this.state.turn);
      let status = this.state.turn === "red" ? "紅方行棋" : "黑方行棋";
      let result = "";
      if (over && check) {
        result = this.state.turn === "red" ? "黑方將死紅方" : "紅方將死黑方";
        status = "將死";
      } else if (over) {
        result = this.state.turn === "red" ? "紅方困斃，黑勝" : "黑方困斃，紅勝";
        status = "困斃";
      } else if (check) status += " · 將軍";
      return {
        pieces,
        highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "red" ? "紅方" : "黑方",
        status,
        over,
        result,
        history: this.history,
        extra: [],
      };
    },
  };
  game.reset();
  return game;
}
