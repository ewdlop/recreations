import { inBounds, pickBest } from "../util.js";

const DIRS = [[0, 1], [1, 0], [1, 1], [1, -1]];

function emptyBoard(size) {
  return Array.from({ length: size }, () => Array(size).fill(null));
}

function countDir(board, r, c, dr, dc, color) {
  let n = 0;
  let nr = r + dr;
  let nc = c + dc;
  while (inBounds(nr, nc, board.length, board.length) && board[nr][nc] === color) {
    n += 1;
    nr += dr;
    nc += dc;
  }
  return n;
}

function winnerAt(board, r, c, color) {
  for (const [dr, dc] of DIRS) {
    const total = 1 + countDir(board, r, c, dr, dc, color) + countDir(board, r, c, -dr, -dc, color);
    if (total >= 5) return true;
  }
  return false;
}

function lineScore(board, r, c, dr, dc, color) {
  let count = 1;
  let open = 0;
  let nr = r + dr;
  let nc = c + dc;
  while (inBounds(nr, nc, board.length, board.length) && board[nr][nc] === color) {
    count += 1;
    nr += dr;
    nc += dc;
  }
  if (inBounds(nr, nc, board.length, board.length) && !board[nr][nc]) open += 1;
  nr = r - dr;
  nc = c - dc;
  while (inBounds(nr, nc, board.length, board.length) && board[nr][nc] === color) {
    count += 1;
    nr -= dr;
    nc -= dc;
  }
  if (inBounds(nr, nc, board.length, board.length) && !board[nr][nc]) open += 1;
  if (count >= 5) return 100000;
  if (count === 4 && open === 2) return 12000;
  if (count === 4 && open === 1) return 2500;
  if (count === 3 && open === 2) return 1200;
  if (count === 3 && open === 1) return 180;
  if (count === 2 && open === 2) return 80;
  if (count === 2 && open === 1) return 12;
  return open ? 2 : 0;
}

function evaluatePoint(board, r, c, color) {
  const foe = color === "b" ? "w" : "b";
  let attack = 0;
  let defend = 0;
  board[r][c] = color;
  for (const [dr, dc] of DIRS) attack += lineScore(board, r, c, dr, dc, color);
  board[r][c] = foe;
  for (const [dr, dc] of DIRS) defend += lineScore(board, r, c, dr, dc, foe);
  board[r][c] = null;
  const center = (board.length - 1) / 2;
  const dist = Math.abs(r - center) + Math.abs(c - center);
  return attack * 1.1 + defend + Math.max(0, 8 - dist);
}

function candidates(board) {
  const size = board.length;
  const seen = new Set();
  const list = [];
  let any = false;
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      if (!board[r][c]) continue;
      any = true;
      for (let dr = -2; dr <= 2; dr += 1) {
        for (let dc = -2; dc <= 2; dc += 1) {
          const nr = r + dr;
          const nc = c + dc;
          const key = `${nr},${nc}`;
          if (!inBounds(nr, nc, size, size) || board[nr][nc] || seen.has(key)) continue;
          seen.add(key);
          list.push([nr, nc]);
        }
      }
    }
  }
  if (!any) return [[Math.floor(size / 2), Math.floor(size / 2)]];
  return list;
}

export function createGomoku(size = 15) {
  const game = {
    id: "gomoku",
    name: "五子棋",
    tag: "GOMOKU",
    blurb: "黑先白後，橫、直、斜先連成五子者勝。可選 15 路或 19 路棋盤。",
    board: { type: "intersections", rows: size, cols: size, theme: "wood" },
    sides: [
      { id: "b", label: "黑棋" },
      { id: "w", label: "白棋" },
    ],
    sizes: [
      { id: 15, label: "15 × 15" },
      { id: 19, label: "19 × 19" },
    ],
    size,
    state: null,
    history: [],
    snapshots: [],
    lastMove: null,
    winner: null,
    reset(nextSize = this.size) {
      this.size = Number(nextSize) || 15;
      this.board.rows = this.size;
      this.board.cols = this.size;
      this.state = { board: emptyBoard(this.size), turn: "b" };
      this.history = [];
      this.snapshots = [];
      this.lastMove = null;
      this.winner = null;
    },
    snapshot() {
      this.snapshots.push({
        state: { board: this.state.board.map((row) => row.slice()), turn: this.state.turn },
        history: this.history.slice(),
        lastMove: this.lastMove ? this.lastMove.slice() : null,
        winner: this.winner,
      });
    },
    undo() {
      const prev = this.snapshots.pop();
      if (!prev) return false;
      this.state = prev.state;
      this.history = prev.history;
      this.lastMove = prev.lastMove;
      this.winner = prev.winner;
      return true;
    },
    place(r, c) {
      this.snapshot();
      const color = this.state.turn;
      this.state.board[r][c] = color;
      this.lastMove = [r, c];
      this.history.push(`${color === "b" ? "黑" : "白"} ${"ABCDEFGHJKLMNOPQRST"[c]}${this.size - r}`);
      if (winnerAt(this.state.board, r, c, color)) this.winner = color;
      else if (this.state.board.every((row) => row.every(Boolean))) this.winner = "draw";
      else this.state.turn = color === "b" ? "w" : "b";
    },
    click(r, c) {
      if (this.winner || this.state.board[r][c]) return { ok: false };
      this.place(r, c);
      return { ok: true };
    },
    aiMove(difficulty) {
      if (this.winner) return false;
      const color = this.state.turn;
      const scored = candidates(this.state.board).map(([r, c]) => ({
        move: [r, c],
        score: evaluatePoint(this.state.board, r, c, color) + (difficulty === "hard" ? 0 : Math.random() * 20),
      }));
      const move = pickBest(scored, difficulty);
      if (!move) return false;
      this.place(move[0], move[1]);
      return true;
    },
    isOver() {
      return Boolean(this.winner);
    },
    getView() {
      const pieces = [];
      for (let r = 0; r < this.size; r += 1) {
        for (let c = 0; c < this.size; c += 1) {
          const color = this.state.board[r][c];
          if (color) pieces.push({ r, c, kind: "stone", color });
        }
      }
      const highlights = [];
      if (this.lastMove) highlights.push({ r: this.lastMove[0], c: this.lastMove[1], kind: "last" });
      let status = this.state.turn === "b" ? "黑棋落子" : "白棋落子";
      let result = "";
      if (this.winner === "draw") {
        status = "和棋";
        result = "棋盤已滿，不分勝負";
      } else if (this.winner) {
        status = "對局結束";
        result = this.winner === "b" ? "黑棋五子連線" : "白棋五子連線";
      }
      return {
        pieces,
        highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "b" ? "黑棋" : "白棋",
        status,
        over: Boolean(this.winner),
        result,
        history: this.history,
        extra: [],
      };
    },
  };
  game.reset(size);
  return game;
}
