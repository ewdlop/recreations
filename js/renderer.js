import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const THEMES = {
  chess: { light: 0xe8d3a2, dark: 0x8b5a2b, frame: 0x4a2f1b, line: 0x3b2716 },
  checkers: { light: 0xe7c89a, dark: 0x6b2d2d, frame: 0x3d2416, line: 0x2a160e },
  reversi: { light: 0x2f8f55, dark: 0x1f6d40, frame: 0x3d2a16, line: 0x0f3d24 },
  wood: { light: 0xd7b06a, dark: 0xd7b06a, frame: 0x6b4423, line: 0x3d2714 },
  kaya: { light: 0xe0b15a, dark: 0xe0b15a, frame: 0x7a4e22, line: 0x4a2e12 },
  xiangqi: { light: 0xd9b277, dark: 0xd9b277, frame: 0x6a3f1d, line: 0x4a2a12 },
  star: { light: 0xd2ae72, dark: 0xd2ae72, frame: 0x5c3a1c, line: 0x4a2e12 },
};

function makeLabelTexture(text, fg, bg) {
  const canvas = document.createElement("canvas");
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = bg;
  ctx.beginPath();
  ctx.arc(64, 64, 60, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = fg;
  ctx.lineWidth = 6;
  ctx.stroke();
  ctx.fillStyle = fg;
  ctx.font = "bold 64px 'Noto Serif TC', serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, 64, 70);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function woodMaterial(color, roughness = 0.55) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness: 0.08 });
}

function indexHintColor(rank = 1) {
  return [0x5ee0ff, 0x7ad0ff, 0x9ad8ff, 0xb7e2ff, 0xd0ecff][Math.max(0, rank - 1)] || 0x5ee0ff;
}

export class BoardRenderer {
  constructor(canvas) {
    this.canvas = canvas;
    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x120e0b);
    this.scene.fog = new THREE.Fog(0x120e0b, 18, 36);
    this.camera = new THREE.PerspectiveCamera(42, 1, 0.1, 80);
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.enableDamping = true;
    this.controls.maxPolarAngle = Math.PI * 0.48;
    this.controls.minDistance = 6;
    this.controls.maxDistance = 24;
    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    this.boardGroup = new THREE.Group();
    this.pieceGroup = new THREE.Group();
    this.markGroup = new THREE.Group();
    this.scene.add(this.boardGroup, this.pieceGroup, this.markGroup);
    this.hitPlane = null;
    this.meta = null;
    this.clickHandler = null;
    this.down = null;
    this.pieceCache = new Map();
    this.addLights();
    this.addRoom();
    this.bind();
    this.resize();
    this.animate = this.animate.bind(this);
    requestAnimationFrame(this.animate);
  }

  addLights() {
    this.scene.add(new THREE.AmbientLight(0xffe6c8, 0.55));
    const key = new THREE.DirectionalLight(0xfff1d6, 1.15);
    key.position.set(6, 12, 8);
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    key.shadow.camera.left = -12;
    key.shadow.camera.right = 12;
    key.shadow.camera.top = 12;
    key.shadow.camera.bottom = -12;
    this.scene.add(key);
    const fill = new THREE.DirectionalLight(0x9bb7ff, 0.25);
    fill.position.set(-8, 6, -4);
    this.scene.add(fill);
  }

  addRoom() {
    const table = new THREE.Mesh(
      new THREE.CylinderGeometry(11, 11.4, 0.4, 48),
      woodMaterial(0x2a1b12, 0.7)
    );
    table.position.y = -0.55;
    table.receiveShadow = true;
    this.scene.add(table);
    const floor = new THREE.Mesh(
      new THREE.CircleGeometry(20, 48),
      new THREE.MeshStandardMaterial({ color: 0x0c0908, roughness: 1 })
    );
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -0.76;
    floor.receiveShadow = true;
    this.scene.add(floor);
  }

  bind() {
    window.addEventListener("resize", () => this.resize());
    this.canvas.addEventListener("pointerdown", (event) => {
      this.down = { x: event.clientX, y: event.clientY };
    });
    this.canvas.addEventListener("pointerup", (event) => {
      if (!this.down || !this.meta) return;
      const dx = event.clientX - this.down.x;
      const dy = event.clientY - this.down.y;
      this.down = null;
      if (Math.hypot(dx, dy) > 6) return;
      const cell = this.pick(event);
      if (cell && this.clickHandler) this.clickHandler(cell.r, cell.c);
    });
  }

  resize() {
    const width = this.canvas.clientWidth || this.canvas.parentElement.clientWidth;
    const height = this.canvas.clientHeight || this.canvas.parentElement.clientHeight;
    this.camera.aspect = width / Math.max(height, 1);
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);
  }

  setClickHandler(handler) {
    this.clickHandler = handler;
  }

  clearGroup(group) {
    while (group.children.length) {
      const child = group.children.pop();
      child.traverse((node) => {
        if (node.geometry) node.geometry.dispose();
        if (node.material) {
          const mats = Array.isArray(node.material) ? node.material : [node.material];
          mats.forEach((mat) => {
            if (mat.map) mat.map.dispose();
            mat.dispose();
          });
        }
      });
    }
  }

  cellSize(meta) {
    if (meta.board.type === "star") return 0.5;
    if (meta.board.type === "xiangqi") return 0.72;
    if (meta.board.rows >= 19) return 0.42;
    if (meta.board.rows >= 15) return 0.5;
    if (meta.board.rows >= 13) return 0.56;
    return 0.78;
  }

  origin(meta) {
    const size = this.cellSize(meta);
    const cols = meta.board.cols;
    const rows = meta.board.rows;
    if (meta.board.type === "intersections" || meta.board.type === "xiangqi") {
      return {
        size,
        x0: -((cols - 1) * size) / 2,
        z0: -((rows - 1) * size) / 2,
      };
    }
    return {
      size,
      x0: -((cols - 1) * size) / 2,
      z0: -((rows - 1) * size) / 2,
    };
  }

  worldOf(meta, r, c) {
    const size = this.cellSize(meta);
    if (meta.board.type === "star") {
      const hole = (meta.board.holes || []).find((item) => item.r === r && item.c === c);
      if (!hole) return { x: 0, z: 0, size };
      return { x: hole.x * size, z: hole.z * size, size };
    }
    const { x0, z0 } = this.origin(meta);
    return { x: x0 + c * size, z: z0 + r * size, size };
  }

  load(meta) {
    this.meta = meta;
    this.clearGroup(this.boardGroup);
    this.clearGroup(this.pieceGroup);
    this.clearGroup(this.markGroup);
    this.pieceCache.clear();
    this.buildBoard(meta);
    const span = meta.board.type === "star" ? 8.4 : Math.max(meta.board.rows, meta.board.cols) * this.cellSize(meta);
    this.camera.position.set(0, span * 1.28, span * 1.18);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  buildBoard(meta) {
    if (meta.board.type === "star") {
      this.buildStarBoard(meta);
      return;
    }
    const theme = THEMES[meta.board.theme] || THEMES.wood;
    const { size } = this.origin(meta);
    const rows = meta.board.rows;
    const cols = meta.board.cols;
    const intersections = meta.board.type !== "squares";
    const width = intersections ? (cols - 1) * size + size * 1.3 : cols * size + size * 0.7;
    const depth = intersections ? (rows - 1) * size + size * 1.3 : rows * size + size * 0.7;
    const frame = new THREE.Mesh(new THREE.BoxGeometry(width + 0.5, 0.28, depth + 0.5), woodMaterial(theme.frame, 0.48));
    frame.position.y = -0.16;
    frame.castShadow = true;
    frame.receiveShadow = true;
    this.boardGroup.add(frame);

    if (!intersections) {
      for (let r = 0; r < rows; r += 1) {
        for (let c = 0; c < cols; c += 1) {
          const dark = (r + c) % 2 === 1;
          const color = meta.board.theme === "reversi" ? (dark ? theme.dark : theme.light) : dark ? theme.dark : theme.light;
          const square = new THREE.Mesh(new THREE.BoxGeometry(size * 0.98, 0.06, size * 0.98), woodMaterial(color, 0.62));
          const pos = this.worldOf(meta, r, c);
          square.position.set(pos.x, 0.02, pos.z);
          square.receiveShadow = true;
          this.boardGroup.add(square);
        }
      }
    } else {
      const top = new THREE.Mesh(new THREE.BoxGeometry(width, 0.08, depth), woodMaterial(theme.light, 0.58));
      top.position.y = 0.02;
      top.receiveShadow = true;
      this.boardGroup.add(top);
      const lineMat = new THREE.LineBasicMaterial({ color: theme.line });
      const { x0, z0 } = this.origin(meta);
      for (let r = 0; r < rows; r += 1) {
        const z = z0 + r * size;
        const points = [new THREE.Vector3(x0, 0.07, z), new THREE.Vector3(x0 + (cols - 1) * size, 0.07, z)];
        this.boardGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), lineMat));
      }
      for (let c = 0; c < cols; c += 1) {
        const x = x0 + c * size;
        let segments;
        if (meta.board.type === "xiangqi") {
          segments = [
            [z0, z0 + 4 * size],
            [z0 + 5 * size, z0 + 9 * size],
          ];
          if (c === 0 || c === cols - 1) segments = [[z0, z0 + 9 * size]];
        } else segments = [[z0, z0 + (rows - 1) * size]];
        for (const [z1, z2] of segments) {
          const points = [new THREE.Vector3(x, 0.07, z1), new THREE.Vector3(x, 0.07, z2)];
          this.boardGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), lineMat));
        }
      }
      if (meta.board.type === "xiangqi") {
        const palace = [
          [0, 3, 2, 5],
          [2, 3, 0, 5],
          [7, 3, 9, 5],
          [9, 3, 7, 5],
        ];
        for (const [r1, c1, r2, c2] of palace) {
          const a = this.worldOf(meta, r1, c1);
          const b = this.worldOf(meta, r2, c2);
          const points = [new THREE.Vector3(a.x, 0.07, a.z), new THREE.Vector3(b.x, 0.07, b.z)];
          this.boardGroup.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), lineMat));
        }
      }
      if (meta.board.type === "intersections") {
        const stars = this.starPoints(rows);
        for (const [r, c] of stars) {
          const pos = this.worldOf(meta, r, c);
          const dot = new THREE.Mesh(new THREE.SphereGeometry(size * 0.08, 12, 12), woodMaterial(theme.line, 0.4));
          dot.position.set(pos.x, 0.08, pos.z);
          this.boardGroup.add(dot);
        }
      }
    }

    this.hitPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(width + 1, depth + 1),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    this.hitPlane.rotation.x = -Math.PI / 2;
    this.hitPlane.position.y = 0.08;
    this.boardGroup.add(this.hitPlane);
  }

  buildStarBoard(meta) {
    const theme = THEMES.star;
    const size = this.cellSize(meta);
    const base = new THREE.Mesh(
      new THREE.CylinderGeometry(5.6, 5.9, 0.28, 6),
      woodMaterial(theme.frame, 0.48)
    );
    base.position.y = -0.16;
    base.rotation.y = Math.PI / 6;
    base.castShadow = true;
    base.receiveShadow = true;
    this.boardGroup.add(base);
    const top = new THREE.Mesh(
      new THREE.CylinderGeometry(5.25, 5.25, 0.08, 6),
      woodMaterial(theme.light, 0.58)
    );
    top.position.y = 0.02;
    top.rotation.y = Math.PI / 6;
    top.receiveShadow = true;
    this.boardGroup.add(top);
    const holeMat = woodMaterial(0x5a3a1c, 0.5);
    for (const hole of meta.board.holes || []) {
      const pos = this.worldOf(meta, hole.r, hole.c);
      const pit = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.22, size * 0.22, 0.04, 16), holeMat);
      pit.position.set(pos.x, 0.07, pos.z);
      this.boardGroup.add(pit);
    }
    this.hitPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(12, 12),
      new THREE.MeshBasicMaterial({ visible: false })
    );
    this.hitPlane.rotation.x = -Math.PI / 2;
    this.hitPlane.position.y = 0.08;
    this.boardGroup.add(this.hitPlane);
  }

  starPoints(size) {
    if (size === 19) return [[3, 3], [3, 9], [3, 15], [9, 3], [9, 9], [9, 15], [15, 3], [15, 9], [15, 15]];
    if (size === 13) return [[3, 3], [3, 9], [6, 6], [9, 3], [9, 9]];
    if (size === 15) return [[3, 3], [3, 11], [7, 7], [11, 3], [11, 11]];
    if (size === 9) return [[2, 2], [2, 6], [4, 4], [6, 2], [6, 6]];
    return [];
  }

  pieceKey(piece) {
    return `${piece.kind}:${piece.color}:${piece.label || ""}:${piece.king ? 1 : 0}:${piece.glyph || ""}`;
  }

  makePiece(piece, size) {
    const group = new THREE.Group();
    if (piece.kind === "marble") {
      const color = piece.color === "red" ? 0xc44536 : 0x2f62b0;
      const marble = new THREE.Mesh(
        new THREE.SphereGeometry(size * 0.34, 22, 16),
        new THREE.MeshStandardMaterial({ color, roughness: 0.28, metalness: 0.18 })
      );
      marble.position.y = size * 0.28;
      marble.castShadow = true;
      group.add(marble);
    } else if (piece.kind === "stone") {
      const color = piece.color === "b" ? 0x1a1614 : 0xf3efe6;
      const stone = new THREE.Mesh(
        new THREE.SphereGeometry(size * 0.42, 24, 18),
        new THREE.MeshStandardMaterial({ color, roughness: piece.color === "b" ? 0.35 : 0.28, metalness: 0.12 })
      );
      stone.scale.y = 0.55;
      stone.position.y = size * 0.18;
      stone.castShadow = true;
      group.add(stone);
    } else if (piece.kind === "disc" || piece.kind === "checker") {
      const color = piece.color === "b" ? 0x1c1714 : 0xf0e6d2;
      const disc = new THREE.Mesh(
        new THREE.CylinderGeometry(size * 0.36, size * 0.38, size * 0.16, 28),
        new THREE.MeshStandardMaterial({ color, roughness: 0.4, metalness: 0.1 })
      );
      disc.position.y = size * 0.12;
      disc.castShadow = true;
      group.add(disc);
      if (piece.king) {
        const crown = new THREE.Mesh(
          new THREE.TorusGeometry(size * 0.16, size * 0.035, 8, 18),
          new THREE.MeshStandardMaterial({ color: 0xd4af37, metalness: 0.7, roughness: 0.3 })
        );
        crown.rotation.x = Math.PI / 2;
        crown.position.y = size * 0.22;
        group.add(crown);
      }
    } else if (piece.kind === "xiangqi") {
      const bg = piece.color === "red" ? "#f3d7b0" : "#efe4cf";
      const fg = piece.color === "red" ? "#b42318" : "#1c1917";
      const body = new THREE.Mesh(
        new THREE.CylinderGeometry(size * 0.38, size * 0.4, size * 0.18, 28),
        new THREE.MeshStandardMaterial({ color: 0xc9a36a, roughness: 0.45 })
      );
      body.position.y = size * 0.12;
      body.castShadow = true;
      const face = new THREE.Mesh(
        new THREE.CircleGeometry(size * 0.34, 28),
        new THREE.MeshStandardMaterial({ map: makeLabelTexture(piece.label, fg, bg), roughness: 0.5 })
      );
      face.rotation.x = -Math.PI / 2;
      face.position.y = size * 0.215;
      group.add(body, face);
    } else {
      this.buildChessPiece(group, piece, size);
    }
    return group;
  }

  buildChessPiece(group, piece, size) {
    const white = piece.color === "w";
    const mat = new THREE.MeshStandardMaterial({
      color: white ? 0xf2e6cf : 0x2a211c,
      roughness: 0.38,
      metalness: white ? 0.08 : 0.18,
    });
    const base = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.28, size * 0.32, size * 0.12, 20), mat);
    base.position.y = size * 0.08;
    base.castShadow = true;
    group.add(base);
    const kind = piece.kind;
    if (kind === "p") {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.12, size * 0.18, size * 0.28, 16), mat);
      body.position.y = size * 0.28;
      const head = new THREE.Mesh(new THREE.SphereGeometry(size * 0.14, 16, 12), mat);
      head.position.y = size * 0.48;
      group.add(body, head);
    } else if (kind === "r") {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.18, size * 0.2, size * 0.38, 16), mat);
      body.position.y = size * 0.32;
      const top = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.22, size * 0.2, size * 0.12, 8), mat);
      top.position.y = size * 0.56;
      group.add(body, top);
    } else if (kind === "n") {
      const neck = new THREE.Mesh(new THREE.BoxGeometry(size * 0.16, size * 0.38, size * 0.22), mat);
      neck.position.set(0, size * 0.36, size * 0.02);
      neck.rotation.x = -0.3;
      const head = new THREE.Mesh(new THREE.BoxGeometry(size * 0.16, size * 0.16, size * 0.3), mat);
      head.position.set(0, size * 0.52, size * 0.12);
      group.add(neck, head);
    } else if (kind === "b") {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.08, size * 0.18, size * 0.42, 16), mat);
      body.position.y = size * 0.34;
      const head = new THREE.Mesh(new THREE.SphereGeometry(size * 0.13, 16, 12), mat);
      head.position.y = size * 0.6;
      const tip = new THREE.Mesh(new THREE.SphereGeometry(size * 0.05, 12, 10), mat);
      tip.position.y = size * 0.74;
      group.add(body, head, tip);
    } else if (kind === "q") {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.1, size * 0.2, size * 0.5, 16), mat);
      body.position.y = size * 0.38;
      const crown = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.2, size * 0.12, size * 0.12, 8), mat);
      crown.position.y = size * 0.68;
      const jewel = new THREE.Mesh(new THREE.SphereGeometry(size * 0.07, 12, 10), mat);
      jewel.position.y = size * 0.8;
      group.add(body, crown, jewel);
    } else {
      const body = new THREE.Mesh(new THREE.CylinderGeometry(size * 0.1, size * 0.2, size * 0.52, 16), mat);
      body.position.y = size * 0.4;
      const crossV = new THREE.Mesh(new THREE.BoxGeometry(size * 0.07, size * 0.28, size * 0.07), mat);
      crossV.position.y = size * 0.8;
      const crossH = new THREE.Mesh(new THREE.BoxGeometry(size * 0.2, size * 0.07, size * 0.07), mat);
      crossH.position.y = size * 0.84;
      group.add(body, crossV, crossH);
    }
    group.traverse((node) => {
      if (node.isMesh) node.castShadow = true;
    });
  }

  render(view) {
    if (!this.meta) return;
    this.clearGroup(this.pieceGroup);
    this.clearGroup(this.markGroup);
    const size = this.cellSize(this.meta);
    for (const piece of view.pieces) {
      const mesh = this.makePiece(piece, size);
      const pos = this.worldOf(this.meta, piece.r, piece.c);
      mesh.position.set(pos.x, 0.06, pos.z);
      this.pieceGroup.add(mesh);
    }
    for (const mark of view.highlights) {
      const pos = this.worldOf(this.meta, mark.r, mark.c);
      let color = 0xd4af37;
      let radius = size * 0.16;
      if (mark.kind === "select") {
        color = 0x7ec8ff;
        radius = size * 0.42;
      } else if (mark.kind === "capture") {
        color = 0xc45c4a;
        radius = size * 0.4;
      } else if (mark.kind === "last") {
        color = 0xf0d78c;
        radius = size * 0.18;
      } else if (mark.kind === "move") {
        color = 0x9ad18a;
      } else if (mark.kind === "hint") {
        color = indexHintColor(mark.rank);
        radius = size * 0.2;
      }
      const ring = new THREE.Mesh(
        mark.kind === "move" || mark.kind === "last" || mark.kind === "hint"
          ? new THREE.SphereGeometry(radius, 12, 10)
          : new THREE.TorusGeometry(radius, size * 0.035, 8, 24),
        new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.92 })
      );
      if (mark.kind !== "move" && mark.kind !== "last" && mark.kind !== "hint") ring.rotation.x = Math.PI / 2;
      ring.position.set(pos.x, 0.1, pos.z);
      this.markGroup.add(ring);
    }
  }

  pick(event) {
    const rect = this.canvas.getBoundingClientRect();
    this.pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    this.pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const hits = this.raycaster.intersectObject(this.hitPlane);
    if (!hits.length) return null;
    const point = hits[0].point;
    if (this.meta.board.type === "star") {
      const size = this.cellSize(this.meta);
      let best = null;
      let bestDist = size * 0.48;
      for (const hole of this.meta.board.holes || []) {
        const dist = Math.hypot(point.x - hole.x * size, point.z - hole.z * size);
        if (dist < bestDist) {
          bestDist = dist;
          best = hole;
        }
      }
      return best ? { r: best.r, c: best.c } : null;
    }
    const { size, x0, z0 } = this.origin(this.meta);
    const c = Math.round((point.x - x0) / size);
    const r = Math.round((point.z - z0) / size);
    if (r < 0 || c < 0 || r >= this.meta.board.rows || c >= this.meta.board.cols) return null;
    return { r, c };
  }

  animate() {
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
    requestAnimationFrame(this.animate);
  }
}
