import { clone, inBounds, pickBest } from "../util.js";

const DIRS = [[0, 1], [0, -1], [1, 0], [-1, 0]];

function emptyBoard(size) {
  return Array.from({ length: size }, () => Array(size).fill(null));
}

function boardKey(board) {
  return board.map((row) => row.map((cell) => cell || ".").join("")).join("/");
}

function neighbors(r, c, size) {
  return DIRS.map(([dr, dc]) => [r + dr, c + dc]).filter(([nr, nc]) => inBounds(nr, nc, size, size));
}

function collectGroup(board, r, c) {
  const color = board[r][c];
  const size = board.length;
  const stones = [];
  const liberties = new Set();
  const seen = new Set([`${r},${c}`]);
  const stack = [[r, c]];
  while (stack.length) {
    const [cr, cc] = stack.pop();
    stones.push([cr, cc]);
    for (const [nr, nc] of neighbors(cr, cc, size)) {
      const key = `${nr},${nc}`;
      if (!board[nr][nc]) liberties.add(key);
      else if (board[nr][nc] === color && !seen.has(key)) {
        seen.add(key);
        stack.push([nr, nc]);
      }
    }
  }
  return { stones, liberties };
}

function tryPlay(state, r, c, color) {
  if (state.board[r][c]) return null;
  const board = state.board.map((row) => row.slice());
  board[r][c] = color;
  const foe = color === "b" ? "w" : "b";
  const captured = [];
  const seen = new Set();
  for (const [nr, nc] of neighbors(r, c, board.length)) {
    if (board[nr][nc] !== foe) continue;
    const key = `${nr},${nc}`;
    if (seen.has(key)) continue;
    const group = collectGroup(board, nr, nc);
    group.stones.forEach(([gr, gc]) => seen.add(`${gr},${gc}`));
    if (group.liberties.size === 0) {
      for (const [gr, gc] of group.stones) {
        board[gr][gc] = null;
        captured.push([gr, gc]);
      }
    }
  }
  const own = collectGroup(board, r, c);
  if (own.liberties.size === 0) return null;
  const key = boardKey(board);
  if (key === state.ko) return null;
  return { board, captured, key };
}

function legalMoves(state) {
  const moves = [];
  const size = state.board.length;
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      if (tryPlay(state, r, c, state.turn)) moves.push([r, c]);
    }
  }
  return moves;
}

function scoreBoard(board) {
  const size = board.length;
  const owner = Array.from({ length: size }, () => Array(size).fill(null));
  let black = 0;
  let white = 0;
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      if (board[r][c] === "b") black += 1;
      if (board[r][c] === "w") white += 1;
    }
  }
  const seen = new Set();
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      if (board[r][c] || seen.has(`${r},${c}`)) continue;
      const region = [];
      const colors = new Set();
      const stack = [[r, c]];
      seen.add(`${r},${c}`);
      while (stack.length) {
        const [cr, cc] = stack.pop();
        region.push([cr, cc]);
        for (const [nr, nc] of neighbors(cr, cc, size)) {
          if (!board[nr][nc]) {
            const key = `${nr},${nc}`;
            if (!seen.has(key)) {
              seen.add(key);
              stack.push([nr, nc]);
            }
          } else colors.add(board[nr][nc]);
        }
      }
      if (colors.size === 1) {
        const color = [...colors][0];
        for (const [rr, cc] of region) owner[rr][cc] = color;
        if (color === "b") black += region.length;
        else white += region.length;
      }
    }
  }
  return { black, white, owner };
}

function komiFor(size) {
  if (size <= 9) return 5.5;
  if (size <= 13) return 6.5;
  return 7.5;
}

function coordLabel(size, r, c) {
  return `${"ABCDEFGHJKLMNOPQRST"[c]}${size - r}`;
}

function scoreMove(state, r, c, lastMove) {
  const color = state.turn;
  const foe = color === "b" ? "w" : "b";
  const played = tryPlay(state, r, c, color);
  if (!played) return null;
  let score = played.captured.length * 48;
  const group = collectGroup(played.board, r, c);
  score += group.liberties.size * 4;
  if (group.liberties.size === 1 && played.captured.length === 0) score -= 22;
  const size = state.board.length;
  const center = (size - 1) / 2;
  score += Math.max(0, 7 - (Math.abs(r - center) + Math.abs(c - center)) * 0.35);
  if (lastMove) {
    const dist = Math.abs(r - lastMove[0]) + Math.abs(c - lastMove[1]);
    if (dist <= 2) score += 9;
  }
  const seen = new Set();
  for (const [nr, nc] of neighbors(r, c, size)) {
    if (played.board[nr][nc] === foe) {
      const key = `${nr},${nc}`;
      if (seen.has(key)) continue;
      const enemy = collectGroup(played.board, nr, nc);
      enemy.stones.forEach(([gr, gc]) => seen.add(`${gr},${gc}`));
      if (enemy.liberties.size === 1) score += 16;
    } else if (state.board[nr][nc] === color) {
      const own = collectGroup(state.board, nr, nc);
      if (own.liberties.size === 1) score += 20;
    }
  }
  const around = neighbors(r, c, size);
  if (around.length && around.every(([nr, nc]) => state.board[nr][nc] === color)) score -= 30;
  return { r, c, score, captured: played.captured.length, liberties: group.liberties.size };
}

function rankMoves(state, lastMove) {
  const ranked = [];
  const size = state.board.length;
  for (let r = 0; r < size; r += 1) {
    for (let c = 0; c < size; c += 1) {
      const item = scoreMove(state, r, c, lastMove);
      if (item) ranked.push(item);
    }
  }
  ranked.sort((a, b) => b.score - a.score);
  return ranked;
}

export function createGo(size = 9) {
  const game = {
    id: "go",
    name: "圍棋",
    tag: "GO",
    blurb: "可虛手，也可按「下子建議」查看較佳落點。氣盡提子，禁止自殺與打劫。雙方連續虛手後以中國規則數子。",
    board: { type: "intersections", rows: size, cols: size, theme: "kaya" },
    sides: [
      { id: "b", label: "黑棋" },
      { id: "w", label: "白棋" },
    ],
    sizes: [
      { id: 9, label: "9 × 9" },
      { id: 13, label: "13 × 13" },
      { id: 19, label: "19 × 19" },
    ],
    size,
    state: null,
    history: [],
    snapshots: [],
    lastMove: null,
    result: null,
    hints: [],
    showHints: false,
    reset(nextSize = this.size) {
      this.size = Number(nextSize) || 9;
      this.board.rows = this.size;
      this.board.cols = this.size;
      this.state = {
        board: emptyBoard(this.size),
        turn: "b",
        ko: null,
        passes: 0,
        captures: { b: 0, w: 0 },
      };
      this.history = [];
      this.snapshots = [];
      this.lastMove = null;
      this.result = null;
      this.hints = [];
      this.showHints = false;
    },
    snapshot() {
      this.snapshots.push({
        state: clone(this.state),
        history: this.history.slice(),
        lastMove: clone(this.lastMove),
        result: this.result,
        hints: clone(this.hints),
        showHints: this.showHints,
      });
    },
    undo() {
      const prev = this.snapshots.pop();
      if (!prev) return false;
      this.state = prev.state;
      this.history = prev.history;
      this.lastMove = prev.lastMove;
      this.result = prev.result;
      this.hints = prev.hints || [];
      this.showHints = Boolean(prev.showHints);
      return true;
    },
    suggest() {
      if (this.result) return false;
      if (this.showHints) {
        this.showHints = false;
        this.hints = [];
        return true;
      }
      this.hints = rankMoves(this.state, this.lastMove).slice(0, 5);
      this.showHints = this.hints.length > 0;
      return this.showHints;
    },
    finishIfNeeded() {
      if (this.state.passes < 2) return;
      const scored = scoreBoard(this.state.board);
      const komi = komiFor(this.size);
      const white = scored.white + komi;
      this.result = {
        black: scored.black,
        white,
        komi,
        winner: scored.black > white ? "b" : "w",
        text: `黑 ${scored.black} 子，白 ${scored.white} + 貼目 ${komi} = ${white}`,
      };
    },
    play(r, c) {
      const color = this.state.turn;
      const played = tryPlay(this.state, r, c, color);
      if (!played) return false;
      this.snapshot();
      const prevKey = boardKey(this.snapshots[this.snapshots.length - 1].state.board);
      this.state.board = played.board;
      this.state.captures[color] += played.captured.length;
      this.state.ko = played.captured.length === 1 ? prevKey : null;
      this.state.passes = 0;
      this.state.turn = color === "b" ? "w" : "b";
      this.lastMove = [r, c];
      this.hints = [];
      this.showHints = false;
      this.history.push(`${color === "b" ? "黑" : "白"} ${coordLabel(this.size, r, c)}${played.captured.length ? ` 提${played.captured.length}` : ""}`);
      return true;
    },
    pass() {
      if (this.result) return false;
      this.snapshot();
      this.state.passes += 1;
      this.state.ko = null;
      this.history.push(`${this.state.turn === "b" ? "黑" : "白"} 虛手`);
      this.state.turn = this.state.turn === "b" ? "w" : "b";
      this.lastMove = null;
      this.hints = [];
      this.showHints = false;
      this.finishIfNeeded();
      return true;
    },
    click(r, c) {
      if (this.result) return { ok: false };
      return { ok: this.play(r, c) };
    },
    aiMove(difficulty) {
      if (this.result) return false;
      const ranked = rankMoves(this.state, this.lastMove);
      if (!ranked.length) return this.pass();
      const scored = ranked.map((item) => {
        let score = item.score;
        if (difficulty !== "hard") score += Math.random() * 16;
        if (difficulty === "easy") score += Math.random() * 24;
        return { move: [item.r, item.c], score };
      });
      const filled = this.state.board.flat().filter(Boolean).length;
      if (filled > this.size * this.size * 0.72 && scored[0].score < 12) return this.pass();
      const move = pickBest(scored, difficulty === "hard" ? "hard" : difficulty);
      return this.play(move[0], move[1]);
    },
    isOver() {
      return Boolean(this.result);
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
      if (this.showHints) {
        this.hints.forEach((hint, index) => {
          highlights.push({ r: hint.r, c: hint.c, kind: "hint", rank: index + 1 });
        });
      }
      let status = `${this.state.turn === "b" ? "黑棋" : "白棋"}行棋 · 黑提 ${this.state.captures.b} · 白提 ${this.state.captures.w}`;
      if (this.showHints && this.hints.length) {
        status += ` · 建議 ${this.hints.map((hint, index) => `${index + 1}.${coordLabel(this.size, hint.r, hint.c)}`).join(" ")}`;
      }
      let result = "";
      if (this.result) {
        status = "對局結束";
        result = `${this.result.winner === "b" ? "黑勝" : "白勝"}。${this.result.text}`;
      }
      return {
        pieces,
        highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "b" ? "黑棋" : "白棋",
        status,
        over: Boolean(this.result),
        result,
        history: this.history,
        extra: this.result ? [] : [
          { id: "hint", label: this.showHints ? "隱藏建議" : "下子建議" },
          { id: "pass", label: "虛手" },
        ],
      };
    },
  };
  game.reset(size);
  return game;
}
