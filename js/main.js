import { BoardRenderer } from "./renderer.js";
import { createChess } from "./games/chess.js";
import { createGomoku } from "./games/gomoku.js";
import { createGo } from "./games/go.js";
import { createXiangqi } from "./games/xiangqi.js";
import { createReversi } from "./games/reversi.js";
import { createCheckers } from "./games/checkers.js";
import { createConnect6 } from "./games/connect6.js";
import { createChineseCheckers } from "./games/chinese-checkers.js";

const CATALOG = [
  { id: "chess", title: "西洋棋", tag: "CHESS", text: "王車易位、吃過路兵與兵升變，將死對方國王。", create: () => createChess() },
  { id: "gomoku", title: "五子棋", tag: "GOMOKU", text: "十五或十九路，先連成五子者勝。", create: (size) => createGomoku(size || 15) },
  { id: "go", title: "圍棋", tag: "GO", text: "提子、打劫、虛手，終局以中國規則數子。", create: (size) => createGo(size || 9) },
  { id: "xiangqi", title: "中國象棋", tag: "XIANGQI", text: "九宮河界、蹩馬腿與炮翻山，紅先黑後。", create: () => createXiangqi() },
  { id: "reversi", title: "黑白棋", tag: "REVERSI", text: "夾吃翻子，終局子多者勝。", create: () => createReversi() },
  { id: "checkers", title: "西洋跳棋", tag: "CHECKERS", text: "強制吃子與連跳，到底線升王。", create: () => createCheckers() },
  { id: "connect6", title: "六子棋", tag: "CONNECT6", text: "黑先一子，其後每手兩子，先連六子者勝。", create: (size) => createConnect6(size || 19) },
  { id: "chinese-checkers", title: "中華跳棋", tag: "STERNHALMA", text: "走子或連跳，先把十子移到對面三角者勝。", create: () => createChineseCheckers() },
];

const lobby = document.getElementById("lobby");
const table = document.getElementById("table");
const grid = document.getElementById("game-grid");
const canvas = document.getElementById("board-canvas");
let renderer = null;

function getRenderer() {
  if (!renderer) {
    renderer = new BoardRenderer(canvas);
    renderer.setClickHandler(onBoardClick);
  }
  return renderer;
}

const ui = {
  home: document.getElementById("btn-home"),
  topStatus: document.getElementById("top-status"),
  topActions: document.getElementById("top-actions"),
  title: document.getElementById("game-title"),
  blurb: document.getElementById("game-blurb"),
  mode: document.getElementById("opt-mode"),
  side: document.getElementById("opt-side"),
  diff: document.getElementById("opt-diff"),
  size: document.getElementById("opt-size"),
  fieldSide: document.getElementById("field-side"),
  fieldDiff: document.getElementById("field-diff"),
  fieldSize: document.getElementById("field-size"),
  turn: document.getElementById("turn-label"),
  status: document.getElementById("status-text"),
  extra: document.getElementById("extra-actions"),
  moves: document.getElementById("move-list"),
  overlay: document.getElementById("overlay"),
  overlayTitle: document.getElementById("overlay-title"),
  overlayText: document.getElementById("overlay-text"),
  promo: document.getElementById("promo"),
};

let current = null;
let catalogItem = null;
let thinking = false;
let audioCtx = null;

function beep(freq = 420, duration = 0.06) {
  try {
    audioCtx = audioCtx || new AudioContext();
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.frequency.value = freq;
    gain.gain.value = 0.04;
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + duration);
  } catch {
    /* ignore */
  }
}

function humanColor() {
  return ui.side.value;
}

function isAiTurn() {
  if (!current || ui.mode.value !== "ai" || current.getView().over) return false;
  return current.getView().turn !== humanColor();
}

function fillLobby() {
  if (grid.querySelector("[data-game]")) return;
  grid.innerHTML = CATALOG.map((item) => `
    <button class="game-card" type="button" data-game="${item.id}">
      <span class="tag">${item.tag}</span>
      <h2>${item.title}</h2>
      <p>${item.text}</p>
      <span class="go">入座對弈 →</span>
    </button>
  `).join("");
}

function showLobby() {
  current = null;
  catalogItem = null;
  thinking = false;
  lobby.hidden = false;
  table.hidden = true;
  ui.home.hidden = false;
  ui.topStatus.hidden = true;
  ui.topActions.hidden = true;
  ui.overlay.hidden = true;
  ui.promo.hidden = true;
}

function setupOptions(game) {
  ui.side.innerHTML = game.sides.map((side) => `<option value="${side.id}">${side.label}</option>`).join("");
  if (game.sizes) {
    ui.fieldSize.hidden = false;
    ui.size.innerHTML = game.sizes.map((item) => `<option value="${item.id}">${item.label}</option>`).join("");
    ui.size.value = String(game.size);
  } else {
    ui.fieldSize.hidden = true;
  }
  ui.fieldSide.hidden = ui.mode.value !== "ai";
  ui.fieldDiff.hidden = ui.mode.value !== "ai";
}

function startGame(id, keepSize = false) {
  catalogItem = CATALOG.find((item) => item.id === id);
  const size = keepSize && catalogItem.id !== "chess" ? Number(ui.size.value) : undefined;
  current = catalogItem.create(size);
  lobby.hidden = true;
  table.hidden = false;
  ui.home.hidden = false;
  ui.topStatus.hidden = false;
  ui.topActions.hidden = false;
  ui.title.textContent = current.name;
  ui.blurb.textContent = current.blurb;
  setupOptions(current);
  const view = getRenderer();
  view.load(current);
  view.resize();
  sync();
  maybeAi();
}

function sync() {
  if (!current) return;
  const view = current.getView();
  getRenderer().render(view);
  ui.turn.textContent = view.over ? "對局結束" : `輪到${view.turnLabel}`;
  ui.status.textContent = view.status;
  ui.topStatus.textContent = `${current.name} · ${view.status}`;
  ui.moves.innerHTML = view.history.map((item) => `<li>${item}</li>`).join("");
  ui.moves.scrollTop = ui.moves.scrollHeight;
  ui.extra.innerHTML = (view.extra || []).map((item) => `<button type="button" data-extra="${item.id}">${item.label}</button>`).join("");
  if (view.pendingPromo) {
    const glyphs = current.getView().turn === "w"
      ? [["q", "后"], ["r", "車"], ["b", "象"], ["n", "馬"]]
      : [["q", "后"], ["r", "車"], ["b", "象"], ["n", "馬"]];
    ui.promo.hidden = false;
    ui.promo.innerHTML = `<div class="promo-card">${glyphs.map(([id, label]) => `<button type="button" data-promo="${id}">${label}</button>`).join("")}</div>`;
  } else ui.promo.hidden = true;
  if (view.over) {
    ui.overlay.hidden = false;
    ui.overlayTitle.textContent = "對局結束";
    ui.overlayText.textContent = view.result || view.status;
  } else ui.overlay.hidden = true;
}

function maybeAi() {
  if (!isAiTurn() || thinking) return;
  thinking = true;
  ui.status.textContent = "電腦思考中…";
  window.setTimeout(() => {
    if (!current || !isAiTurn()) {
      thinking = false;
      return;
    }
    current.aiMove(ui.diff.value);
    thinking = false;
    beep(360, 0.05);
    sync();
    maybeAi();
  }, 280);
}

function onBoardClick(r, c) {
  if (!current || thinking || current.getView().over || current.getView().pendingPromo) return;
  if (isAiTurn()) return;
  const result = current.click(r, c);
  if (result.ok) beep(result.select ? 520 : 440);
  sync();
  maybeAi();
}

fillLobby();

grid.addEventListener("click", (event) => {
  const card = event.target.closest("[data-game]");
  if (card) startGame(card.dataset.game);
});

ui.home.addEventListener("click", showLobby);

document.body.addEventListener("click", (event) => {
  const action = event.target.closest("[data-action]")?.dataset.action;
  if (action === "lobby") showLobby();
  if (action === "restart" && catalogItem) startGame(catalogItem.id, true);
  if (action === "undo" && current && !thinking) {
    current.undo();
    if (ui.mode.value === "ai") current.undo();
    sync();
  }
  const extra = event.target.closest("[data-extra]")?.dataset.extra;
  if (extra === "pass" && current && !thinking && !isAiTurn()) {
    current.pass();
    beep(300);
    sync();
    maybeAi();
  }
  if (extra === "hint" && current && !thinking && current.suggest) {
    current.suggest();
    beep(480);
    sync();
  }
  const promo = event.target.closest("[data-promo]")?.dataset.promo;
  if (promo && current) {
    current.promote(promo);
    beep(500);
    sync();
    maybeAi();
  }
});

ui.mode.addEventListener("change", () => {
  ui.fieldSide.hidden = ui.mode.value !== "ai";
  ui.fieldDiff.hidden = ui.mode.value !== "ai";
  if (catalogItem) startGame(catalogItem.id, true);
});
ui.side.addEventListener("change", () => {
  if (catalogItem) startGame(catalogItem.id, true);
});
ui.diff.addEventListener("change", () => maybeAi());
ui.size.addEventListener("change", () => {
  if (catalogItem) startGame(catalogItem.id, true);
});

window.addEventListener("resize", () => {
  if (renderer) renderer.resize();
});
showLobby();

window.addEventListener("error", (event) => {
  const message = String(event.message || "");
  if (message.includes("setPointerCapture") || message.includes("releasePointerCapture")) return;
  const box = document.getElementById("boot-error");
  if (!box) return;
  box.hidden = false;
  box.textContent = `載入失敗：${message || "請改用本機伺服器開啟 index.html"}`;
});
