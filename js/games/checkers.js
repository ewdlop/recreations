import { clone, inBounds, pickBest } from "../util.js";

function startBoard() {
  const board = Array.from({ length: 8 }, () => Array(8).fill(null));
  for (let r = 0; r < 8; r += 1) {
    for (let c = 0; c < 8; c += 1) {
      if ((r + c) % 2 === 0) continue;
      if (r < 3) board[r][c] = { color: "b", king: false };
      if (r > 4) board[r][c] = { color: "w", king: false };
    }
  }
  return board;
}

function dirsFor(piece) {
  if (piece.king) return [[-1, -1], [-1, 1], [1, -1], [1, 1]];
  return piece.color === "w" ? [[-1, -1], [-1, 1]] : [[1, -1], [1, 1]];
}

function jumpsFrom(board, r, c, piece, path = []) {
  const found = [];
  for (const [dr, dc] of dirsFor(piece)) {
    const mr = r + dr;
    const mc = c + dc;
    const tr = r + dr * 2;
    const tc = c + dc * 2;
    if (!inBounds(tr, tc, 8, 8) || board[tr][tc]) continue;
    const mid = board[mr][mc];
    if (!mid || mid.color === piece.color) continue;
    const nextBoard = board.map((row) => row.map((cell) => (cell ? { ...cell } : null)));
    nextBoard[r][c] = null;
    nextBoard[mr][mc] = null;
    const crowned = !piece.king && ((piece.color === "w" && tr === 0) || (piece.color === "b" && tr === 7));
    const nextPiece = { color: piece.color, king: piece.king || crowned };
    nextBoard[tr][tc] = nextPiece;
    const step = { fr: r, fc: c, tr, tc, mr, mc, crowned };
    const further = crowned ? [] : jumpsFrom(nextBoard, tr, tc, nextPiece, path.concat(step));
    if (further.length) found.push(...further.map((seq) => [step, ...seq]));
    else found.push([step]);
  }
  return found;
}

function slidesFrom(board, r, c, piece) {
  const moves = [];
  for (const [dr, dc] of dirsFor(piece)) {
    const tr = r + dr;
    const tc = c + dc;
    if (inBounds(tr, tc, 8, 8) && !board[tr][tc]) moves.push([{ fr: r, fc: c, tr, tc }]);
  }
  return moves;
}

function allMoves(board, color) {
  const jumps = [];
  const slides = [];
  for (let r = 0; r < 8; r += 1) {
    for (let c = 0; c < 8; c += 1) {
      const piece = board[r][c];
      if (!piece || piece.color !== color) continue;
      jumps.push(...jumpsFrom(board, r, c, piece));
      slides.push(...slidesFrom(board, r, c, piece));
    }
  }
  return jumps.length ? jumps : slides;
}

function applySeq(board, seq) {
  const next = board.map((row) => row.map((cell) => (cell ? { ...cell } : null)));
  for (const step of seq) {
    const piece = next[step.fr][step.fc];
    next[step.fr][step.fc] = null;
    if (step.mr != null) next[step.mr][step.mc] = null;
    const crowned = !piece.king && ((piece.color === "w" && step.tr === 0) || (piece.color === "b" && step.tr === 7));
    next[step.tr][step.tc] = { color: piece.color, king: piece.king || crowned };
  }
  return next;
}

function evaluate(board) {
  let score = 0;
  for (const row of board) {
    for (const cell of row) {
      if (!cell) continue;
      const value = cell.king ? 180 : 100;
      score += cell.color === "w" ? value : -value;
    }
  }
  return score;
}

export function createCheckers() {
  const game = {
    id: "checkers",
    name: "西洋跳棋",
    tag: "CHECKERS",
    blurb: "深色格行棋。必須吃子，可連跳；到底線升王，王可前後斜走。",
    board: { type: "squares", rows: 8, cols: 8, theme: "checkers" },
    sides: [
      { id: "w", label: "白方" },
      { id: "b", label: "黑方" },
    ],
    sizes: null,
    state: null,
    selected: null,
    history: [],
    snapshots: [],
    lastMove: null,
    reset() {
      this.state = { board: startBoard(), turn: "b" };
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
    moves() {
      return allMoves(this.state.board, this.state.turn);
    },
    click(r, c) {
      if (this.isOver()) return { ok: false };
      const piece = this.state.board[r][c];
      const moves = this.moves();
      if (this.selected) {
        const seq = moves.find((item) => item[0].fr === this.selected[0] && item[0].fc === this.selected[1] && item[item.length - 1].tr === r && item[item.length - 1].tc === c);
        if (seq) {
          this.snapshot();
          this.state.board = applySeq(this.state.board, seq);
          this.history.push(`${this.state.turn === "w" ? "白" : "黑"} ${seq.some((step) => step.mr != null) ? "跳吃" : "走子"}`);
          this.lastMove = seq[seq.length - 1];
          this.state.turn = this.state.turn === "w" ? "b" : "w";
          this.selected = null;
          return { ok: true };
        }
      }
      if (piece && piece.color === this.state.turn && moves.some((item) => item[0].fr === r && item[0].fc === c)) {
        this.selected = [r, c];
        return { ok: true };
      }
      this.selected = null;
      return { ok: false };
    },
    aiMove(difficulty) {
      const moves = this.moves();
      if (!moves.length) return false;
      const scored = moves.map((seq) => {
        const next = applySeq(this.state.board, seq);
        const capture = seq.filter((step) => step.mr != null).length;
        let score = (this.state.turn === "w" ? evaluate(next) : -evaluate(next)) + capture * 25;
        if (difficulty === "easy") score += Math.random() * 40;
        return { move: seq, score };
      });
      const seq = pickBest(scored, difficulty);
      this.selected = [seq[0].fr, seq[0].fc];
      const end = seq[seq.length - 1];
      return this.click(end.tr, end.tc).ok;
    },
    isOver() {
      return this.moves().length === 0;
    },
    getView() {
      const pieces = [];
      for (let r = 0; r < 8; r += 1) {
        for (let c = 0; c < 8; c += 1) {
          const cell = this.state.board[r][c];
          if (!cell) continue;
          pieces.push({ r, c, kind: "checker", color: cell.color, king: cell.king });
        }
      }
      const highlights = [];
      const moves = this.moves();
      if (this.selected) {
        highlights.push({ r: this.selected[0], c: this.selected[1], kind: "select" });
        for (const seq of moves.filter((item) => item[0].fr === this.selected[0] && item[0].fc === this.selected[1])) {
          const end = seq[seq.length - 1];
          highlights.push({ r: end.tr, c: end.tc, kind: seq.some((step) => step.mr != null) ? "capture" : "move" });
        }
      }
      if (this.lastMove) {
        highlights.push({ r: this.lastMove.fr, c: this.lastMove.fc, kind: "last" });
        highlights.push({ r: this.lastMove.tr, c: this.lastMove.tc, kind: "last" });
      }
      const over = this.isOver();
      return {
        pieces,
        highlights,
        turn: this.state.turn,
        turnLabel: this.state.turn === "w" ? "白方" : "黑方",
        status: over ? "對局結束" : this.state.turn === "w" ? "白方行棋" : "黑方行棋",
        over,
        result: over ? (this.state.turn === "w" ? "黑方勝" : "白方勝") : "",
        history: this.history,
        extra: [],
      };
    },
  };
  game.reset();
  return game;
}
