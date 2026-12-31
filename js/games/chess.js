import { clone, inBounds, pickBest } from "../util.js";

const START = [
  ["r", "n", "b", "q", "k", "b", "n", "r"],
  ["p", "p", "p", "p", "p", "p", "p", "p"],
  [null, null, null, null, null, null, null, null],
  [null, null, null, null, null, null, null, null],
  [null, null, null, null, null, null, null, null],
  [null, null, null, null, null, null, null, null],
  ["P", "P", "P", "P", "P", "P", "P", "P"],
  ["R", "N", "B", "Q", "K", "B", "N", "R"],
];

const VALUE = { p: 100, n: 320, b: 330, r: 500, q: 900, k: 20000 };
const KNIGHT = [[-2, -1], [-2, 1], [-1, -2], [-1, 2], [1, -2], [1, 2], [2, -1], [2, 1]];
const KING = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]];
const BISHOP = [[-1, -1], [-1, 1], [1, -1], [1, 1]];
const ROOK = [[-1, 0], [1, 0], [0, -1], [0, 1]];
const PST = {
  p: [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [50, 50, 50, 50, 50, 50, 50, 50],
    [10, 10, 20, 30, 30, 20, 10, 10],
    [5, 5, 10, 25, 25, 10, 5, 5],
    [0, 0, 0, 20, 20, 0, 0, 0],
    [5, -5, -10, 0, 0, -10, -5, 5],
    [5, 10, 10, -20, -20, 10, 10, 5],
    [0, 0, 0, 0, 0, 0, 0, 0],
  ],
  n: [
    [-50, -40, -30, -30, -30, -30, -40, -50],
    [-40, -20, 0, 0, 0, 0, -20, -40],
    [-30, 0, 10, 15, 15, 10, 0, -30],
    [-30, 5, 15, 20, 20, 15, 5, -30],
    [-30, 0, 15, 20, 20, 15, 0, -30],
    [-30, 5, 10, 15, 15, 10, 5, -30],
    [-40, -20, 0, 5, 5, 0, -20, -40],
    [-50, -40, -30, -30, -30, -30, -40, -50],
  ],
  b: [
    [-20, -10, -10, -10, -10, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 5, 10, 10, 5, 0, -10],
    [-10, 5, 5, 10, 10, 5, 5, -10],
    [-10, 0, 10, 10, 10, 10, 0, -10],
    [-10, 10, 10, 10, 10, 10, 10, -10],
    [-10, 5, 0, 0, 0, 0, 5, -10],
    [-20, -10, -10, -10, -10, -10, -10, -20],
  ],
  r: [
    [0, 0, 0, 0, 0, 0, 0, 0],
    [5, 10, 10, 10, 10, 10, 10, 5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [-5, 0, 0, 0, 0, 0, 0, -5],
    [0, 0, 0, 5, 5, 0, 0, 0],
  ],
  q: [
    [-20, -10, -10, -5, -5, -10, -10, -20],
    [-10, 0, 0, 0, 0, 0, 0, -10],
    [-10, 0, 5, 5, 5, 5, 0, -10],
    [-5, 0, 5, 5, 5, 5, 0, -5],
    [0, 0, 5, 5, 5, 5, 0, -5],
    [-10, 5, 5, 5, 5, 5, 0, -10],
    [-10, 0, 5, 0, 0, 0, 0, -10],
    [-20, -10, -10, -5, -5, -10, -10, -20],
  ],
  k: [
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-30, -40, -40, -50, -50, -40, -40, -30],
    [-20, -30, -30, -40, -40, -30, -30, -20],
    [-10, -20, -20, -20, -20, -20, -20, -10],
    [20, 20, 0, 0, 0, 0, 20, 20],
    [20, 30, 10, 0, 0, 10, 30, 20],
  ],
};

function colorOf(piece) {
  if (!piece) return null;
  return piece === piece.toUpperCase() ? "w" : "b";
}

function typeOf(piece) {
  return piece ? piece.toLowerCase() : null;
}

function algebraic(r, c) {
  return `${"abcdefgh"[c]}${8 - r}`;
}

function findKing(board, color) {
  const king = color === "w" ? "K" : "k";
  for (let r = 0; r < 8; r += 1) {
    for (let c = 0; c < 8; c += 1) {
      if (board[r][c] === king) return [r, c];
    }
  }
  return null;
}

function attacked(board, r, c, by) {
  const pawnDir = by === "w" ? 1 : -1;
  const pawn = by === "w" ? "P" : "p";
  for (const dc of [-1, 1]) {
    const pr = r + pawnDir;
    const pc = c + dc;
    if (inBounds(pr, pc, 8, 8) && board[pr][pc] === pawn) return true;
  }
  for (const [dr, dc] of KNIGHT) {
    const nr = r + dr;
    const nc = c + dc;
    if (inBounds(nr, nc, 8, 8) && board[nr][nc] && colorOf(board[nr][nc]) === by && typeOf(board[nr][nc]) === "n") return true;
  }
  for (const [dr, dc] of KING) {
    const nr = r + dr;
    const nc = c + dc;
    if (inBounds(nr, nc, 8, 8) && board[nr][nc] && colorOf(board[nr][nc]) === by && typeOf(board[nr][nc]) === "k") return true;
  }
  const slides = [
    [BISHOP, "b"],
    [ROOK, "r"],
  ];
  for (const [dirs, kind] of slides) {
    for (const [dr, dc] of dirs) {
      let nr = r + dr;
      let nc = c + dc;
      while (inBounds(nr, nc, 8, 8)) {
        const piece = board[nr][nc];
        if (piece) {
          if (colorOf(piece) === by && (typeOf(piece) === kind || typeOf(piece) === "q")) return true;
          break;
        }
        nr += dr;
        nc += dc;
      }
    }
  }
  return false;
}

function inCheck(board, color) {
  const king = findKing(board, color);
  if (!king) return true;
  return attacked(board, king[0], king[1], color === "w" ? "b" : "w");
}

function addSlide(board, moves, r, c, dirs, color) {
  for (const [dr, dc] of dirs) {
    let nr = r + dr;
    let nc = c + dc;
    while (inBounds(nr, nc, 8, 8)) {
      const target = board[nr][nc];
      if (!target) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
      else {
        if (colorOf(target) !== color) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
        break;
      }
      nr += dr;
      nc += dc;
    }
  }
}

function pseudoMoves(state, color) {
  const { board, castle, ep } = state;
  const moves = [];
  for (let r = 0; r < 8; r += 1) {
    for (let c = 0; c < 8; c += 1) {
      const piece = board[r][c];
      if (!piece || colorOf(piece) !== color) continue;
      const kind = typeOf(piece);
      if (kind === "p") {
        const dir = color === "w" ? -1 : 1;
        const start = color === "w" ? 6 : 1;
        const last = color === "w" ? 0 : 7;
        const one = r + dir;
        if (inBounds(one, c, 8, 8) && !board[one][c]) {
          if (one === last) {
            for (const promo of ["q", "r", "b", "n"]) moves.push({ fr: r, fc: c, tr: one, tc: c, promo });
          } else {
            moves.push({ fr: r, fc: c, tr: one, tc: c });
            const two = r + dir * 2;
            if (r === start && !board[two][c]) moves.push({ fr: r, fc: c, tr: two, tc: c, double: true });
          }
        }
        for (const dc of [-1, 1]) {
          const nr = r + dir;
          const nc = c + dc;
          if (!inBounds(nr, nc, 8, 8)) continue;
          const target = board[nr][nc];
          if (target && colorOf(target) !== color) {
            if (nr === last) {
              for (const promo of ["q", "r", "b", "n"]) moves.push({ fr: r, fc: c, tr: nr, tc: nc, promo });
            } else moves.push({ fr: r, fc: c, tr: nr, tc: nc });
          } else if (ep && ep[0] === nr && ep[1] === nc) {
            moves.push({ fr: r, fc: c, tr: nr, tc: nc, ep: true });
          }
        }
      } else if (kind === "n") {
        for (const [dr, dc] of KNIGHT) {
          const nr = r + dr;
          const nc = c + dc;
          if (!inBounds(nr, nc, 8, 8)) continue;
          const target = board[nr][nc];
          if (!target || colorOf(target) !== color) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
        }
      } else if (kind === "k") {
        for (const [dr, dc] of KING) {
          const nr = r + dr;
          const nc = c + dc;
          if (!inBounds(nr, nc, 8, 8)) continue;
          const target = board[nr][nc];
          if (!target || colorOf(target) !== color) moves.push({ fr: r, fc: c, tr: nr, tc: nc });
        }
        const rights = color === "w" ? castle.w : castle.b;
        const row = color === "w" ? 7 : 0;
        const enemy = color === "w" ? "b" : "w";
        if (r === row && c === 4 && !attacked(board, row, 4, enemy)) {
          if (rights.k && !board[row][5] && !board[row][6] && !attacked(board, row, 5, enemy) && !attacked(board, row, 6, enemy)) {
            moves.push({ fr: r, fc: c, tr: row, tc: 6, castle: "k" });
          }
          if (rights.q && !board[row][1] && !board[row][2] && !board[row][3] && !attacked(board, row, 3, enemy) && !attacked(board, row, 2, enemy)) {
            moves.push({ fr: r, fc: c, tr: row, tc: 2, castle: "q" });
          }
        }
      } else if (kind === "b") addSlide(board, moves, r, c, BISHOP, color);
      else if (kind === "r") addSlide(board, moves, r, c, ROOK, color);
      else if (kind === "q") addSlide(board, moves, r, c, [...BISHOP, ...ROOK], color);
    }
  }
  return moves;
}

function applyMove(state, move) {
  const next = {
    board: state.board.map((row) => row.slice()),
    turn: state.turn === "w" ? "b" : "w",
    castle: clone(state.castle),
    ep: null,
    half: state.half + 1,
  };
  const piece = next.board[move.fr][move.fc];
  const captured = next.board[move.tr][move.tc];
  next.board[move.tr][move.tc] = move.promo ? (colorOf(piece) === "w" ? move.promo.toUpperCase() : move.promo) : piece;
  next.board[move.fr][move.fc] = null;
  if (typeOf(piece) === "p" || captured) next.half = 0;
  if (move.double) next.ep = [(move.fr + move.tr) / 2, move.fc];
  if (move.ep) next.board[move.fr][move.tc] = null;
  if (move.castle === "k") {
    next.board[move.tr][5] = next.board[move.tr][7];
    next.board[move.tr][7] = null;
  }
  if (move.castle === "q") {
    next.board[move.tr][3] = next.board[move.tr][0];
    next.board[move.tr][0] = null;
  }
  if (piece === "K") next.castle.w = { k: false, q: false };
  if (piece === "k") next.castle.b = { k: false, q: false };
  if (piece === "R" && move.fr === 7 && move.fc === 0) next.castle.w.q = false;
  if (piece === "R" && move.fr === 7 && move.fc === 7) next.castle.w.k = false;
  if (piece === "r" && move.fr === 0 && move.fc === 0) next.castle.b.q = false;
  if (piece === "r" && move.fr === 0 && move.fc === 7) next.castle.b.k = false;
  if (move.tr === 7 && move.tc === 0) next.castle.w.q = false;
  if (move.tr === 7 && move.tc === 7) next.castle.w.k = false;
  if (move.tr === 0 && move.tc === 0) next.castle.b.q = false;
  if (move.tr === 0 && move.tc === 7) next.castle.b.k = false;
  return next;
}

function legalMoves(state, color = state.turn) {
  return pseudoMoves(state, color).filter((move) => !inCheck(applyMove({ ...state, turn: color }, move).board, color));
}

function evaluate(state) {
  let score = 0;
  for (let r = 0; r < 8; r += 1) {
    for (let c = 0; c < 8; c += 1) {
      const piece = state.board[r][c];
      if (!piece) continue;
      const kind = typeOf(piece);
      const color = colorOf(piece);
      const table = PST[kind];
      const pst = color === "w" ? table[r][c] : table[7 - r][c];
      const value = VALUE[kind] + pst;
      score += color === "w" ? value : -value;
    }
  }
  return score;
}

function orderMoves(state, moves) {
  return moves
    .map((move) => {
      const target = state.board[move.tr][move.tc];
      const attacker = state.board[move.fr][move.fc];
      let score = 0;
      if (target) score += 10 * VALUE[typeOf(target)] - VALUE[typeOf(attacker)];
      if (move.promo) score += 800;
      return { move, score };
    })
    .sort((a, b) => b.score - a.score)
    .map((item) => item.move);
}

function alphabeta(state, depth, alpha, beta, maximizing, deadline) {
  if (Date.now() > deadline) return evaluate(state);
  const moves = legalMoves(state);
  if (!moves.length) {
    if (inCheck(state.board, state.turn)) return state.turn === "w" ? -100000 + (8 - depth) : 100000 - (8 - depth);
    return 0;
  }
  if (depth === 0) return evaluate(state);
  const ordered = orderMoves(state, moves);
  if (maximizing) {
    let best = -Infinity;
    for (const move of ordered) {
      best = Math.max(best, alphabeta(applyMove(state, move), depth - 1, alpha, beta, false, deadline));
      alpha = Math.max(alpha, best);
      if (beta <= alpha) break;
    }
    return best;
  }
  let best = Infinity;
  for (const move of ordered) {
    best = Math.min(best, alphabeta(applyMove(state, move), depth - 1, alpha, beta, true, deadline));
    beta = Math.min(beta, best);
    if (beta <= alpha) break;
  }
  return best;
}

function searchBest(state, difficulty) {
  const moves = legalMoves(state);
  if (!moves.length) return null;
  if (difficulty === "easy") {
    const scored = moves.map((move) => {
      const next = applyMove(state, move);
      const capture = state.board[move.tr][move.tc] ? 20 : 0;
      return { move, score: (state.turn === "w" ? evaluate(next) : -evaluate(next)) + capture + Math.random() * 30 };
    });
    return pickBest(scored, "easy");
  }
  const depth = difficulty === "hard" ? 3 : 2;
  const deadline = Date.now() + (difficulty === "hard" ? 900 : 350);
  const maximizing = state.turn === "w";
  let bestMove = moves[0];
  let bestScore = maximizing ? -Infinity : Infinity;
  for (const move of orderMoves(state, moves)) {
    const score = alphabeta(applyMove(state, move), depth - 1, -Infinity, Infinity, !maximizing, deadline);
    if (maximizing ? score > bestScore : score < bestScore) {
      bestScore = score;
      bestMove = move;
    }
    if (Date.now() > deadline) break;
  }
  return bestMove;
}

function moveText(state, move) {
  const piece = state.board[move.fr][move.fc];
  const capture = state.board[move.tr][move.tc] || move.ep;
  const names = { k: "王", q: "后", r: "車", b: "象", n: "馬", p: "兵" };
  const promo = move.promo ? `=${names[move.promo]}` : "";
  if (move.castle === "k") return "短易位";
  if (move.castle === "q") return "長易位";
  return `${names[typeOf(piece)]}${algebraic(move.fr, move.fc)}${capture ? "×" : "-"}${algebraic(move.tr, move.tc)}${promo}`;
}

export function createChess() {
  const game = {
    id: "chess",
    name: "西洋棋",
    tag: "CHESS",
    blurb: "完整規則：王車易位、吃過路兵、兵升變。將死對方國王即勝。",
    board: { type: "squares", rows: 8, cols: 8, theme: "chess" },
    sides: [
      { id: "w", label: "白方" },
      { id: "b", label: "黑方" },
    ],
    sizes: null,
    state: null,
    selected: null,
    pendingPromo: null,
    history: [],
    snapshots: [],
    lastMove: null,
    reset() {
      this.state = {
        board: START.map((row) => row.slice()),
        turn: "w",
        castle: { w: { k: true, q: true }, b: { k: true, q: true } },
        ep: null,
        half: 0,
      };
      this.selected = null;
      this.pendingPromo = null;
      this.history = [];
      this.snapshots = [];
      this.lastMove = null;
    },
    snapshot() {
      this.snapshots.push({
        state: clone(this.state),
        selected: this.selected,
        pendingPromo: clone(this.pendingPromo),
        history: this.history.slice(),
        lastMove: clone(this.lastMove),
      });
    },
    undo() {
      const prev = this.snapshots.pop();
      if (!prev) return false;
      this.state = prev.state;
      this.selected = prev.selected;
      this.pendingPromo = prev.pendingPromo;
      this.history = prev.history;
      this.lastMove = prev.lastMove;
      return true;
    },
    legalFrom(r, c) {
      return legalMoves(this.state).filter((move) => move.fr === r && move.fc === c);
    },
    finishMove(move) {
      this.history.push(moveText(this.state, move));
      this.state = applyMove(this.state, move);
      this.lastMove = move;
      this.selected = null;
      this.pendingPromo = null;
    },
    click(r, c) {
      if (this.pendingPromo || this.isOver()) return { ok: false };
      const piece = this.state.board[r][c];
      if (this.selected) {
        const options = this.legalFrom(this.selected[0], this.selected[1]).filter((move) => move.tr === r && move.tc === c);
        if (options.length) {
          this.snapshot();
          if (options.some((move) => move.promo)) {
            this.pendingPromo = { r, c, options };
            return { ok: true, promo: true };
          }
          this.finishMove(options[0]);
          return { ok: true };
        }
      }
      if (piece && colorOf(piece) === this.state.turn) {
        this.selected = [r, c];
        return { ok: true, select: true };
      }
      this.selected = null;
      return { ok: false };
    },
    promote(kind) {
      if (!this.pendingPromo) return false;
      const move = this.pendingPromo.options.find((item) => item.promo === kind) || this.pendingPromo.options[0];
      this.finishMove(move);
      return true;
    },
    aiMove(difficulty) {
      const move = searchBest(this.state, difficulty);
      if (!move) return false;
      this.snapshot();
      this.finishMove(move);
      return true;
    },
    isOver() {
      return legalMoves(this.state).length === 0;
    },
    getView() {
      const pieces = [];
      for (let r = 0; r < 8; r += 1) {
        for (let c = 0; c < 8; c += 1) {
          const piece = this.state.board[r][c];
          if (!piece) continue;
          pieces.push({ r, c, kind: typeOf(piece), color: colorOf(piece), glyph: piece });
        }
      }
      const highlights = [];
      if (this.selected) {
        highlights.push({ r: this.selected[0], c: this.selected[1], kind: "select" });
        for (const move of this.legalFrom(this.selected[0], this.selected[1])) {
          highlights.push({ r: move.tr, c: move.tc, kind: this.state.board[move.tr][move.tc] || move.ep ? "capture" : "move" });
        }
      }
      if (this.lastMove) {
        highlights.push({ r: this.lastMove.fr, c: this.lastMove.fc, kind: "last" });
        highlights.push({ r: this.lastMove.tr, c: this.lastMove.tc, kind: "last" });
      }
      const over = this.isOver();
      const check = inCheck(this.state.board, this.state.turn);
      let status = this.state.turn === "w" ? "白方行棋" : "黑方行棋";
      let result = "";
      if (over && check) {
        result = this.state.turn === "w" ? "黑方將死白方" : "白方將死黑方";
        status = "將死";
      } else if (over) {
        result = "無子可動，和棋";
        status = "和棋";
      } else if (check) status += " · 將軍";
      if (this.pendingPromo) status = "請選擇升變棋子";
      return {
        pieces,
        highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "w" ? "白方" : "黑方",
        status,
        over,
        result,
        history: this.history,
        pendingPromo: this.pendingPromo,
        extra: [],
      };
    },
  };
  game.reset();
  return game;
}
