import { inBounds, pickBest } from "../util.js";

const DIRS = [[-1, -1], [-1, 0], [-1, 1], [0, -1], [0, 1], [1, -1], [1, 0], [1, 1]];
const WEIGHTS = [
  [120, -20, 20, 5, 5, 20, -20, 120],
  [-20, -40, -5, -5, -5, -5, -40, -20],
  [20, -5, 15, 3, 3, 15, -5, 20],
  [5, -5, 3, 3, 3, 3, -5, 5],
  [5, -5, 3, 3, 3, 3, -5, 5],
  [20, -5, 15, 3, 3, 15, -5, 20],
  [-20, -40, -5, -5, -5, -5, -40, -20],
  [120, -20, 20, 5, 5, 20, -20, 120],
];

function startBoard() {
  const board = Array.from({ length: 8 }, () => Array(8).fill(null));
  board[3][3] = "w";
  board[3][4] = "b";
  board[4][3] = "b";
  board[4][4] = "w";
  return board;
}

function flipsFor(board, r, c, color) {
  if (board[r][c]) return [];
  const foe = color === "b" ? "w" : "b";
  const flips = [];
  for (const [dr, dc] of DIRS) {
    const line = [];
    let nr = r + dr;
    let nc = c + dc;
    while (inBounds(nr, nc, 8, 8) && board[nr][nc] === foe) {
      line.push([nr, nc]);
      nr += dr;
      nc += dc;
    }
    if (line.length && inBounds(nr, nc, 8, 8) && board[nr][nc] === color) flips.push(...line);
  }
  return flips;
}

function legalMoves(board, color) {
  const moves = [];
  for (let r = 0; r < 8; r += 1) {
    for (let c = 0; c < 8; c += 1) {
      const flips = flipsFor(board, r, c, color);
      if (flips.length) moves.push({ r, c, flips });
    }
  }
  return moves;
}

function apply(board, move, color) {
  const next = board.map((row) => row.slice());
  next[move.r][move.c] = color;
  for (const [r, c] of move.flips) next[r][c] = color;
  return next;
}

function count(board) {
  let b = 0;
  let w = 0;
  for (const row of board) {
    for (const cell of row) {
      if (cell === "b") b += 1;
      if (cell === "w") w += 1;
    }
  }
  return { b, w };
}

export function createReversi() {
  const game = {
    id: "reversi",
    name: "黑白棋",
    tag: "REVERSI",
    blurb: "落子後翻轉夾住的對方棋子。無子可下則停一手，雙方皆無步時子多者勝。",
    board: { type: "squares", rows: 8, cols: 8, theme: "reversi" },
    sides: [
      { id: "b", label: "黑棋" },
      { id: "w", label: "白棋" },
    ],
    sizes: null,
    state: null,
    history: [],
    snapshots: [],
    lastMove: null,
    result: null,
    reset() {
      this.state = { board: startBoard(), turn: "b", passes: 0 };
      this.history = [];
      this.snapshots = [];
      this.lastMove = null;
      this.result = null;
    },
    snapshot() {
      this.snapshots.push({
        state: { board: this.state.board.map((row) => row.slice()), turn: this.state.turn, passes: this.state.passes },
        history: this.history.slice(),
        lastMove: this.lastMove ? { ...this.lastMove } : null,
        result: this.result,
      });
    },
    undo() {
      const prev = this.snapshots.pop();
      if (!prev) return false;
      this.state = prev.state;
      this.history = prev.history;
      this.lastMove = prev.lastMove;
      this.result = prev.result;
      return true;
    },
    settle() {
      const mine = legalMoves(this.state.board, this.state.turn);
      if (mine.length) {
        this.state.passes = 0;
        return;
      }
      this.state.passes += 1;
      this.history.push(`${this.state.turn === "b" ? "黑" : "白"} 停一手`);
      this.state.turn = this.state.turn === "b" ? "w" : "b";
      const other = legalMoves(this.state.board, this.state.turn);
      if (!other.length) {
        const tally = count(this.state.board);
        this.result = tally.b === tally.w ? "和棋" : tally.b > tally.w ? `黑勝 ${tally.b}：${tally.w}` : `白勝 ${tally.w}：${tally.b}`;
      }
    },
    click(r, c) {
      if (this.result) return { ok: false };
      const move = legalMoves(this.state.board, this.state.turn).find((item) => item.r === r && item.c === c);
      if (!move) return { ok: false };
      this.snapshot();
      const color = this.state.turn;
      this.state.board = apply(this.state.board, move, color);
      this.lastMove = { r, c };
      this.history.push(`${color === "b" ? "黑" : "白"} ${"abcdefgh"[c]}${8 - r} 翻${move.flips.length}`);
      this.state.turn = color === "b" ? "w" : "b";
      this.settle();
      return { ok: true };
    },
    aiMove(difficulty) {
      if (this.result) return false;
      const color = this.state.turn;
      const moves = legalMoves(this.state.board, color);
      if (!moves.length) {
        this.snapshot();
        this.settle();
        return true;
      }
      const scored = moves.map((move) => {
        const next = apply(this.state.board, move, color);
        const tally = count(next);
        const mobility = legalMoves(next, color === "b" ? "w" : "b").length;
        let score = WEIGHTS[move.r][move.c] + move.flips.length * 2 - mobility * 3;
        if (difficulty === "easy") score = move.flips.length + Math.random() * 8;
        if (difficulty === "hard") score += (color === "b" ? tally.b - tally.w : tally.w - tally.b) * 0.4;
        return { move, score };
      });
      const chosen = pickBest(scored, difficulty);
      return this.click(chosen.r, chosen.c).ok;
    },
    isOver() {
      return Boolean(this.result);
    },
    getView() {
      const pieces = [];
      for (let r = 0; r < 8; r += 1) {
        for (let c = 0; c < 8; c += 1) {
          const color = this.state.board[r][c];
          if (color) pieces.push({ r, c, kind: "disc", color });
        }
      }
      const highlights = legalMoves(this.state.board, this.state.turn).map((move) => ({ r: move.r, c: move.c, kind: "move" }));
      if (this.lastMove) highlights.push({ r: this.lastMove.r, c: this.lastMove.c, kind: "last" });
      const tally = count(this.state.board);
      let status = `${this.state.turn === "b" ? "黑棋" : "白棋"}行棋 · 黑 ${tally.b} · 白 ${tally.w}`;
      if (this.result) status = "對局結束";
      return {
        pieces,
        highlights: this.result ? [] : highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "b" ? "黑棋" : "白棋",
        status,
        over: Boolean(this.result),
        result: this.result || "",
        history: this.history,
        extra: [],
      };
    },
  };
  game.reset();
  return game;
}
