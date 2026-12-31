import { clone, pickBest } from "../util.js";

const ROW_LEN = [1, 2, 3, 4, 13, 12, 11, 10, 9, 10, 11, 12, 13, 4, 3, 2, 1];

function holeKey(r, c) {
  return `${r},${c}`;
}

function buildGeometry() {
  const holes = [];
  const index = new Map();
  for (let r = 0; r < ROW_LEN.length; r += 1) {
    const len = ROW_LEN[r];
    for (let c = 0; c < len; c += 1) {
      const hole = {
        r,
        c,
        x: c - (len - 1) / 2,
        z: (r - 8) * Math.sqrt(3) / 2,
        n: [],
      };
      holes.push(hole);
      index.set(holeKey(r, c), hole);
    }
  }
  for (const a of holes) {
    for (const b of holes) {
      if (a === b) continue;
      const dist = Math.hypot(a.x - b.x, a.z - b.z);
      if (dist > 0.9 && dist < 1.1) a.n.push(b);
    }
  }
  return { holes, index };
}

const GEO = buildGeometry();

function beyond(a, b) {
  const x = b.x + (b.x - a.x);
  const z = b.z + (b.z - a.z);
  return GEO.holes.find((hole) => Math.hypot(hole.x - x, hole.z - z) < 0.2) || null;
}

function startBoard() {
  const board = {};
  for (const hole of GEO.holes) {
    if (hole.r <= 3) board[holeKey(hole.r, hole.c)] = "blue";
    else if (hole.r >= 13) board[holeKey(hole.r, hole.c)] = "red";
    else board[holeKey(hole.r, hole.c)] = null;
  }
  return board;
}

function inGoal(r, color) {
  return color === "blue" ? r >= 13 : r <= 3;
}

function won(board, color) {
  return GEO.holes.filter((hole) => inGoal(hole.r, color)).every((hole) => board[holeKey(hole.r, hole.c)] === color);
}

function jumpLandings(board, r, c) {
  const start = GEO.index.get(holeKey(r, c));
  const found = new Map();
  const stack = [start];
  const seen = new Set([holeKey(r, c)]);
  while (stack.length) {
    const cur = stack.pop();
    for (const mid of cur.n) {
      if (!board[holeKey(mid.r, mid.c)]) continue;
      const land = beyond(cur, mid);
      if (!land) continue;
      const key = holeKey(land.r, land.c);
      if (board[key] || seen.has(key)) continue;
      seen.add(key);
      found.set(key, land);
      stack.push(land);
    }
  }
  return [...found.values()];
}

function destinations(board, r, c) {
  const start = GEO.index.get(holeKey(r, c));
  const steps = start.n.filter((hole) => !board[holeKey(hole.r, hole.c)]);
  const jumps = jumpLandings(board, r, c);
  const map = new Map();
  for (const hole of steps) map.set(holeKey(hole.r, hole.c), { r: hole.r, c: hole.c, jump: false });
  for (const hole of jumps) map.set(holeKey(hole.r, hole.c), { r: hole.r, c: hole.c, jump: true });
  return [...map.values()];
}

function allMoves(board, color) {
  const moves = [];
  for (const hole of GEO.holes) {
    if (board[holeKey(hole.r, hole.c)] !== color) continue;
    for (const dest of destinations(board, hole.r, hole.c)) {
      moves.push({ fr: hole.r, fc: hole.c, tr: dest.r, tc: dest.c, jump: dest.jump });
    }
  }
  return moves;
}

function progress(color, r) {
  return color === "blue" ? r : 16 - r;
}

export function createChineseCheckers() {
  const game = {
    id: "chinese-checkers",
    name: "中華跳棋",
    tag: "STERNHALMA",
    blurb: "紅先藍後。棋子可走到相鄰空位，或跳過鄰子落到對面空位，並可連跳。先把十子全部移到對面三角者勝。",
    board: {
      type: "star",
      rows: 17,
      cols: 13,
      theme: "star",
      holes: GEO.holes.map((hole) => ({ r: hole.r, c: hole.c, x: hole.x, z: hole.z })),
    },
    sides: [
      { id: "red", label: "紅方" },
      { id: "blue", label: "藍方" },
    ],
    sizes: null,
    state: null,
    selected: null,
    history: [],
    snapshots: [],
    lastMove: null,
    winner: null,
    reset() {
      this.state = { board: startBoard(), turn: "red" };
      this.selected = null;
      this.history = [];
      this.snapshots = [];
      this.lastMove = null;
      this.winner = null;
    },
    snapshot() {
      this.snapshots.push({
        state: clone(this.state),
        selected: this.selected,
        history: this.history.slice(),
        lastMove: clone(this.lastMove),
        winner: this.winner,
      });
    },
    undo() {
      const prev = this.snapshots.pop();
      if (!prev) return false;
      this.state = prev.state;
      this.selected = prev.selected;
      this.history = prev.history;
      this.lastMove = prev.lastMove;
      this.winner = prev.winner;
      return true;
    },
    click(r, c) {
      if (this.winner) return { ok: false };
      const key = holeKey(r, c);
      if (!(key in this.state.board)) return { ok: false };
      const piece = this.state.board[key];
      if (this.selected) {
        const dest = destinations(this.state.board, this.selected[0], this.selected[1])
          .find((item) => item.r === r && item.c === c);
        if (dest) {
          this.snapshot();
          const from = holeKey(this.selected[0], this.selected[1]);
          this.state.board[key] = this.state.board[from];
          this.state.board[from] = null;
          this.history.push(`${this.state.turn === "red" ? "紅" : "藍"} ${dest.jump ? "跳" : "走"}`);
          this.lastMove = { fr: this.selected[0], fc: this.selected[1], tr: r, tc: c };
          if (won(this.state.board, this.state.turn)) this.winner = this.state.turn;
          else this.state.turn = this.state.turn === "red" ? "blue" : "red";
          this.selected = null;
          return { ok: true };
        }
      }
      if (piece === this.state.turn) {
        this.selected = [r, c];
        return { ok: true, select: true };
      }
      this.selected = null;
      return { ok: false };
    },
    aiMove(difficulty) {
      if (this.winner) return false;
      const color = this.state.turn;
      const moves = allMoves(this.state.board, color);
      if (!moves.length) return false;
      const scored = moves.map((move) => {
        const gain = progress(color, move.tr) - progress(color, move.fr);
        let score = gain * 14 + (move.jump ? 10 : 0) + progress(color, move.tr);
        if (inGoal(move.tr, color)) score += 18;
        if (inGoal(move.fr, color) && !inGoal(move.tr, color)) score -= 24;
        if (difficulty !== "hard") score += Math.random() * 10;
        if (difficulty === "easy") score += Math.random() * 16;
        return { move, score };
      });
      const chosen = pickBest(scored, difficulty);
      this.selected = [chosen.fr, chosen.fc];
      return this.click(chosen.tr, chosen.tc).ok;
    },
    isOver() {
      return Boolean(this.winner);
    },
    getView() {
      const pieces = [];
      for (const hole of GEO.holes) {
        const color = this.state.board[holeKey(hole.r, hole.c)];
        if (color) pieces.push({ r: hole.r, c: hole.c, kind: "marble", color });
      }
      const highlights = [];
      if (this.selected) {
        highlights.push({ r: this.selected[0], c: this.selected[1], kind: "select" });
        for (const dest of destinations(this.state.board, this.selected[0], this.selected[1])) {
          highlights.push({ r: dest.r, c: dest.c, kind: dest.jump ? "capture" : "move" });
        }
      }
      if (this.lastMove) {
        highlights.push({ r: this.lastMove.fr, c: this.lastMove.fc, kind: "last" });
        highlights.push({ r: this.lastMove.tr, c: this.lastMove.tc, kind: "last" });
      }
      let status = this.state.turn === "red" ? "紅方行棋" : "藍方行棋";
      let result = "";
      if (this.winner) {
        status = "對局結束";
        result = this.winner === "red" ? "紅方先抵達對面營地" : "藍方先抵達對面營地";
      }
      return {
        pieces,
        highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "red" ? "紅方" : "藍方",
        status,
        over: Boolean(this.winner),
        result,
        history: this.history,
        extra: [],
      };
    },
  };
  game.reset();
  return game;
}
