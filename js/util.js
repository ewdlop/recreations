export function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

export function inBounds(r, c, rows, cols) {
  return r >= 0 && c >= 0 && r < rows && c < cols;
}

export function opponent(color) {
  return color === "w" || color === "red" ? (color === "w" ? "b" : "black") : color === "b" ? "w" : "red";
}

export function shuffle(list) {
  const arr = list.slice();
  for (let i = arr.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

export function pickBest(scored, difficulty) {
  if (!scored.length) return null;
  scored.sort((a, b) => b.score - a.score);
  if (difficulty === "easy") {
    const pool = scored.slice(0, Math.min(6, scored.length));
    return pool[Math.floor(Math.random() * pool.length)].move;
  }
  if (difficulty === "normal") {
    const best = scored[0].score;
    const pool = scored.filter((item) => item.score >= best - 8).slice(0, 3);
    return pool[Math.floor(Math.random() * pool.length)].move;
  }
  return scored[0].move;
}

export function fileRank(r, c, rows) {
  return `${"abcdefghi"[c]}${rows - r}`;
}
