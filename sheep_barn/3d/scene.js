// 3D-модель овчарни 117 x 15 м по эскизному проекту ОВ-117/15-ЭП.
// Оси: x — вдоль здания (0..117, ось 1 -> ось 21), z — поперёк (0 = ось А, 15 = ось Б), y — вверх.
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";

const L = 117, B = 15;
const AX = [0, ...Array.from({ length: 19 }, (_, i) => 4.5 + 6 * i), 117];
const PLINTH = 1.2, WIN_B = 1.2, WIN_T = 2.4, EAVE = 3.6, ROOF_MID = 4.9, LANT_EAVE = 6.2, RIDGE = 6.5;
const OVH = 0.4, K = 1.3 / 6;
const DOOR_BAYS = [4, 8, 13, 17];
const GATE = [5.7, 9.3, 3.0];
const END_WINS = [[0.4, 2.8], [3.0, 5.4], [9.6, 12.0], [12.2, 14.6]];

function bayWindows(k) {
  const a = AX[k - 1], b = AX[k], c = (a + b) / 2;
  if (b - a < 5) return [[c - 1.2, c + 1.2]];
  if (DOOR_BAYS.includes(k)) return [[c - 2.75, c - 1.25], [c + 1.25, c + 2.75]];
  return [[c - 2.7, c - 0.3], [c + 0.3, c + 2.7]];
}
function lanternWindows(k) {
  const a = AX[k - 1], b = AX[k], c = (a + b) / 2;
  const offs = b - a < 5 ? [-1.1, 1.1] : [-2, 0, 2];
  return offs.map((o) => [c + o - 0.9, c + o + 0.9]);
}
const doorOf = (k) => { const c = (AX[k - 1] + AX[k]) / 2; return [c - 0.6, c + 0.6]; };

// ------------------------------------------------------------ procedural textures
function canvasTex(w, h, draw, sx, sy) {
  const c = document.createElement("canvas");
  c.width = w; c.height = h;
  draw(c.getContext("2d"), w, h);
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.repeat.set(1 / sx, 1 / sy);
  return t;
}
function rnd(seed) { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

const texBlocks = canvasTex(1024, 512, (g, w, h) => {
  const r = rnd(7);
  g.fillStyle = "#8f8d88"; g.fillRect(0, 0, w, h);
  const rows = 8, bh = h / rows, bw = w / 5;
  for (let j = 0; j < rows; j++) {
    for (let i = -1; i < 6; i++) {
      const x = i * bw + (j % 2 ? bw / 2 : 0);
      const v = 150 + r() * 45 | 0;
      g.fillStyle = `rgb(${v},${v - 2},${v - 6})`;
      g.fillRect(x + 3, j * bh + 3, bw - 6, bh - 6);
      for (let n = 0; n < 220; n++) {
        const q = v - 25 + r() * 50 | 0;
        g.fillStyle = `rgba(${q},${q},${q - 4},0.35)`;
        g.fillRect(x + 3 + r() * (bw - 8), j * bh + 3 + r() * (bh - 8), 2 + r() * 4, 2 + r() * 4);
      }
    }
  }
}, 2.0, 1.6); // 5 блоков по 0,4 м, 8 рядов по 0,2 м

const texPanel = canvasTex(256, 64, (g, w, h) => {
  g.fillStyle = "#eef0f2"; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 4; i++) {
    const x = i * w / 4;
    const gr = g.createLinearGradient(x, 0, x + 18, 0);
    gr.addColorStop(0, "#c9ced4"); gr.addColorStop(0.5, "#ffffff"); gr.addColorStop(1, "#cfd4da");
    g.fillStyle = gr; g.fillRect(x + 2, 0, 16, h);
  }
}, 1.0, 1.0);

const texRoof = canvasTex(256, 64, (g, w, h) => {
  g.fillStyle = "#b8bec6"; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 5; i++) {
    const x = i * w / 5;
    const gr = g.createLinearGradient(x, 0, x + 51, 0);
    gr.addColorStop(0, "#9aa1aa"); gr.addColorStop(0.15, "#e3e7ec"); gr.addColorStop(0.3, "#a7aeb7");
    gr.addColorStop(1, "#b5bcc4");
    g.fillStyle = gr; g.fillRect(x, 0, 51, h);
  }
}, 1.0, 1.0);

const texGrass = canvasTex(512, 512, (g, w, h) => {
  const r = rnd(3);
  g.fillStyle = "#7f8c4c"; g.fillRect(0, 0, w, h);
  for (let n = 0; n < 26000; n++) {
    const v = r();
    g.fillStyle = v < 0.33 ? "#6b7a3c" : v < 0.66 ? "#939c57" : "#a39f62";
    g.fillRect(r() * w, r() * h, 1 + r() * 2, 2 + r() * 4);
  }
}, 4, 4);

const texGravel = canvasTex(512, 512, (g, w, h) => {
  const r = rnd(11);
  g.fillStyle = "#a59a86"; g.fillRect(0, 0, w, h);
  for (let n = 0; n < 30000; n++) {
    const v = 120 + r() * 90 | 0;
    g.fillStyle = `rgb(${v},${v - 8},${v - 22})`;
    g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3);
  }
}, 3, 3);

const texConcrete = canvasTex(512, 512, (g, w, h) => {
  const r = rnd(5);
  g.fillStyle = "#b9b7b1"; g.fillRect(0, 0, w, h);
  for (let n = 0; n < 9000; n++) {
    const v = 160 + r() * 50 | 0;
    g.fillStyle = `rgba(${v},${v},${v - 4},0.5)`;
    g.fillRect(r() * w, r() * h, 1 + r() * 3, 1 + r() * 3);
  }
  g.strokeStyle = "rgba(90,90,90,0.35)"; g.lineWidth = 2;
  g.strokeRect(0, 0, w, h);
}, 3, 3);

const texStraw = canvasTex(512, 512, (g, w, h) => {
  const r = rnd(9);
  g.fillStyle = "#b79a5e"; g.fillRect(0, 0, w, h);
  for (let n = 0; n < 9000; n++) {
    const v = r();
    g.strokeStyle = v < 0.5 ? "rgba(225,196,130,0.8)" : "rgba(140,110,60,0.6)";
    g.lineWidth = 1 + r() * 1.5;
    const x = r() * w, y = r() * h, a = r() * Math.PI, l = 6 + r() * 16;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
}, 1.5, 1.5);

const texWool = canvasTex(256, 256, (g, w, h) => {
  const r = rnd(13);
  g.fillStyle = "#e9e3d3"; g.fillRect(0, 0, w, h);
  for (let n = 0; n < 2500; n++) {
    const v = 200 + r() * 50 | 0;
    g.fillStyle = `rgba(${v},${v - 6},${v - 20},0.6)`;
    g.beginPath(); g.arc(r() * w, r() * h, 1.5 + r() * 3, 0, 7); g.fill();
  }
}, 0.4, 0.4);

// ------------------------------------------------------------ materials
const M = {
  blocks: new THREE.MeshStandardMaterial({ map: texBlocks, roughness: 0.95 }),
  panel: new THREE.MeshStandardMaterial({ map: texPanel, roughness: 0.5, metalness: 0.15 }),
  roof: new THREE.MeshStandardMaterial({ map: texRoof, roughness: 0.38, metalness: 0.55 }),
  trim: new THREE.MeshStandardMaterial({ color: 0x1f3f73, roughness: 0.45, metalness: 0.3 }),
  frame: new THREE.MeshStandardMaterial({ color: 0x223e66, roughness: 0.4, metalness: 0.2 }),
  glass: new THREE.MeshStandardMaterial({ color: 0x5f84ad, roughness: 0.05, metalness: 0.6, envMapIntensity: 1.4 }),
  gate: new THREE.MeshStandardMaterial({ map: texPanel, color: 0x2a6f6b, roughness: 0.45, metalness: 0.25 }),
  door: new THREE.MeshStandardMaterial({ color: 0xe9ecef, roughness: 0.5, metalness: 0.2 }),
  steel: new THREE.MeshStandardMaterial({ color: 0x59606b, roughness: 0.55, metalness: 0.6 }),
  galv: new THREE.MeshStandardMaterial({ color: 0xb9bfc6, roughness: 0.3, metalness: 0.8 }),
  conc: new THREE.MeshStandardMaterial({ map: texConcrete, roughness: 0.9 }),
  feed: new THREE.MeshStandardMaterial({ color: 0xa8a49a, roughness: 0.9 }),
  straw: new THREE.MeshStandardMaterial({ map: texStraw, roughness: 1 }),
  inner: new THREE.MeshStandardMaterial({ map: texPanel, color: 0xd8dce1, roughness: 0.6, metalness: 0.1 }),
  gutter: new THREE.MeshStandardMaterial({ color: 0xd6dadf, roughness: 0.4, metalness: 0.4 }),
  lamp: new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff3d8, emissiveIntensity: 3 }),
  poly: new THREE.MeshStandardMaterial({ color: 0xe4ebef, roughness: 0.35, metalness: 0.1, emissive: 0x8a959c, emissiveIntensity: 0.25 }),
  sect: new THREE.MeshStandardMaterial({ map: texPanel, color: 0xc9d1da, roughness: 0.45, metalness: 0.3 }),
  wall2: new THREE.MeshStandardMaterial({ map: texPanel, color: 0xead9b6, roughness: 0.55, metalness: 0.1 }),
  roof2: new THREE.MeshStandardMaterial({ map: texRoof, color: 0x9fb4d4, roughness: 0.38, metalness: 0.5 }),
};

// ------------------------------------------------------------ geometry buckets
const buckets = {};
const _n = new THREE.Vector3();
function worldUV(geo) {
  const p = geo.attributes.position, n = geo.attributes.normal;
  const uv = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) {
    _n.set(Math.abs(n.getX(i)), Math.abs(n.getY(i)), Math.abs(n.getZ(i)));
    let u, v;
    if (_n.y >= _n.x && _n.y >= _n.z) { u = p.getX(i); v = p.getZ(i); }
    else if (_n.z >= _n.x) { u = p.getX(i); v = p.getY(i); }
    else { u = p.getZ(i); v = p.getY(i); }
    uv[2 * i] = u; uv[2 * i + 1] = v;
  }
  geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  return geo;
}
function put(mat, geo) {
  geo = geo.index ? geo.toNonIndexed() : geo;
  worldUV(geo);
  for (const k of Object.keys(geo.attributes)) if (!["position", "normal", "uv"].includes(k)) geo.deleteAttribute(k);
  (buckets[mat] ||= []).push(geo);
}
function box(mat, x1, x2, y1, y2, z1, z2) {
  if (x2 - x1 <= 1e-4 || y2 - y1 <= 1e-4 || z2 - z1 <= 1e-4) return;
  const g = new THREE.BoxGeometry(x2 - x1, y2 - y1, z2 - z1);
  g.translate((x1 + x2) / 2, (y1 + y2) / 2, (z1 + z2) / 2);
  put(mat, g);
}
// плита вдоль x между точками (z1,y1)-(z2,y2) толщиной t (смещение вверх по нормали)
function slab(mat, x1, x2, z1, y1, z2, y2, t, w = null) {
  const dz = z2 - z1, dy = y2 - y1, s = Math.hypot(dz, dy);
  const g = new THREE.BoxGeometry(x2 - x1, t, s);
  g.applyMatrix4(new THREE.Matrix4().makeRotationX(Math.atan2(-dy, dz)));
  const nz = -dy / s, ny = dz / s;
  g.translate((x1 + x2) / 2, (y1 + y2) / 2 + ny * t / 2, (z1 + z2) / 2 + nz * t / 2);
  put(mat, g);
}
// наклонный брусок в плоскости (z,y) при x = x0, сечение w (по x) * h
function beam(mat, x0, w, z1, y1, z2, y2, h) {
  const dz = z2 - z1, dy = y2 - y1, s = Math.hypot(dz, dy);
  const g = new THREE.BoxGeometry(w, h, s);
  g.applyMatrix4(new THREE.Matrix4().makeRotationX(Math.atan2(-dy, dz)));
  g.translate(x0, (y1 + y2) / 2, (z1 + z2) / 2);
  put(mat, g);
}
// плоская фигура в плоскости (z,y), выдавленная по x от x0 на depth
function shapeWall(mat, outer, holes, x0, depth) {
  const sh = new THREE.Shape(outer.map(([z, y]) => new THREE.Vector2(z, y)));
  for (const h of holes) sh.holes.push(new THREE.Path(h.map(([z, y]) => new THREE.Vector2(z, y))));
  const g = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: false });
  g.applyMatrix4(new THREE.Matrix4().makeRotationY(-Math.PI / 2)); // shape x -> world z, depth -> -x
  g.translate(x0 + depth, 0, 0);
  put(mat, g);
}
const rectPath = (z1, y1, z2, y2) => [[z1, y1], [z2, y1], [z2, y2], [z1, y2]];

// окно в плоскости стены вдоль x (стена с внешней гранью в zf, нормаль sgn)
function windowX(x1, x2, y1, y2, zf, sgn, mullions = 1) {
  const f = 0.06, d = 0.08;
  const zo = zf, zi = zf - sgn * d;
  const [za, zb] = [Math.min(zo, zi), Math.max(zo, zi)];
  box("frame", x1, x2, y1, y1 + f, za, zb);
  box("frame", x1, x2, y2 - f, y2, za, zb);
  box("frame", x1, x1 + f, y1, y2, za, zb);
  box("frame", x2 - f, x2, y1, y2, za, zb);
  for (let m = 1; m <= mullions; m++) {
    const xm = x1 + (x2 - x1) * m / (mullions + 1);
    box("frame", xm - f / 2, xm + f / 2, y1, y2, za, zb);
  }
  const zg = zf - sgn * 0.05;
  box("glass", x1 + f, x2 - f, y1 + f, y2 - f, zg - 0.006, zg + 0.006);
}
function windowZ(z1, z2, y1, y2, xf, sgn, mullions = 1) {
  const f = 0.06, d = 0.08;
  const xa = Math.min(xf, xf - sgn * d), xb = Math.max(xf, xf - sgn * d);
  box("frame", xa, xb, y1, y1 + f, z1, z2);
  box("frame", xa, xb, y2 - f, y2, z1, z2);
  box("frame", xa, xb, y1, y2, z1, z1 + f);
  box("frame", xa, xb, y1, y2, z2 - f, z2);
  for (let m = 1; m <= mullions; m++) {
    const zm = z1 + (z2 - z1) * m / (mullions + 1);
    box("frame", xa, xb, y1, y2, zm - f / 2, zm + f / 2);
  }
  const xg = xf - sgn * 0.05;
  box("glass", xg - 0.006, xg + 0.006, y1 + f, y2 - f, z1 + f, z2 - f);
}
function complement(intervals, a, b) {
  const s = [...intervals].sort((p, q) => p[0] - q[0]);
  const out = []; let cur = a;
  for (const [x1, x2] of s) { if (x1 > cur) out.push([cur, x1]); cur = Math.max(cur, x2); }
  if (cur < b) out.push([cur, b]);
  return out;
}

// ------------------------------------------------------------ building
function buildLongWall(side) {
  // side 0: ось А (внешняя грань z=-0.2), side 1: ось Б (z=15.2)
  const sgn = side ? 1 : -1;
  const zOut = side ? B + 0.2 : -0.2;
  const zIn = side ? B - 0.19 : 0.19;
  const [pz1, pz2] = [Math.min(zOut, zIn), Math.max(zOut, zIn)];
  const doors = DOOR_BAYS.map(doorOf);
  // цоколь из блоков
  for (const [a, b] of complement(doors, 0, L)) box("blocks", a, b, 0, PLINTH, pz1, pz2);
  box("gutter", 0, L, PLINTH, PLINTH + 0.04, Math.min(zOut + sgn * 0.04, zOut), Math.max(zOut + sgn * 0.04, zOut) + 0.25 * (side ? -1 : 1) * 0 + 0.0);
  // панели
  const pOut = side ? B + 0.16 : -0.16, pIn = side ? B + 0.04 : -0.04;
  const [qz1, qz2] = [Math.min(pOut, pIn), Math.max(pOut, pIn)];
  box("panel", 0, L, WIN_T, EAVE, qz1, qz2);
  const wins = [];
  for (let k = 1; k < AX.length; k++) wins.push(...bayWindows(k));
  for (const [a, b] of complement([...wins, ...doors], 0, L)) box("panel", a, b, WIN_B, WIN_T, qz1, qz2);
  for (const [a, b] of doors) {
    box("panel", a, b, 2.1, WIN_T, qz1, qz2);
    box("door", a + 0.02, b - 0.02, 0, 2.1, Math.min(zOut - sgn * 0.02, zOut - sgn * 0.08), Math.max(zOut - sgn * 0.02, zOut - sgn * 0.08));
    box("trim", a - 0.06, b + 0.06, 2.1, 2.18, Math.min(zOut, zOut + sgn * 0.03), Math.max(zOut, zOut + sgn * 0.03));
    box("trim", a - 0.06, a, 0, 2.1, Math.min(zOut, zOut + sgn * 0.03), Math.max(zOut, zOut + sgn * 0.03));
    box("trim", b, b + 0.06, 0, 2.1, Math.min(zOut, zOut + sgn * 0.03), Math.max(zOut, zOut + sgn * 0.03));
    // ручка
    box("steel", b - 0.2, b - 0.1, 1.0, 1.04, Math.min(zOut, zOut + sgn * 0.05), Math.max(zOut, zOut + sgn * 0.05));
  }
  for (const [a, b] of wins) windowX(a, b, WIN_B, WIN_T, pOut, sgn, 1);
  // синие нащельники: низ и верх оконной ленты, углы
  const tz = [Math.min(pOut, pOut + sgn * 0.03), Math.max(pOut, pOut + sgn * 0.03)];
  box("trim", 0, L, WIN_T, WIN_T + 0.06, ...tz);
  for (const x of [0, L]) box("trim", x - 0.12, x + 0.12, PLINTH, EAVE, Math.min(zOut, zOut + sgn * 0.06) - 0.0, Math.max(zOut, zOut + sgn * 0.06));
  // водосточные трубы
  for (const x of [0.35, 30, 58.5, 87, L - 0.35]) {
    const g = new THREE.CylinderGeometry(0.05, 0.05, EAVE - 0.3, 10);
    g.translate(x, (EAVE - 0.3) / 2 + 0.25, side ? B + 0.32 : -0.32);
    put("gutter", g);
  }
}

function buildEndWall(atEnd) {
  const x0 = atEnd ? L - 0.0 : 0;
  const sgn = atEnd ? 1 : -1;
  // цоколь
  const xa = atEnd ? L - 0.19 : -0.2, xb = atEnd ? L + 0.2 : 0.19;
  box("blocks", xa, xb, 0, PLINTH, -0.2, GATE[0]);
  box("blocks", xa, xb, 0, PLINTH, GATE[1], B + 0.2);
  // панель-фронтон с вырезом ворот и проёмами окон
  const outer = [[-0.16, PLINTH], [GATE[0], PLINTH], [GATE[0], GATE[2]], [GATE[1], GATE[2]], [GATE[1], PLINTH],
    [B + 0.16, PLINTH], [B + 0.16, EAVE - 0.03], [9, ROOF_MID], [9, LANT_EAVE], [7.5, RIDGE], [6, LANT_EAVE],
    [6, ROOF_MID], [-0.16, EAVE - 0.03]];
  const holes = END_WINS.map(([a, b]) => rectPath(a, WIN_B + 0.06, b, WIN_T));
  holes.push(rectPath(6.3, 5.0, 8.7, 5.9));
  const px = atEnd ? L + 0.04 : -0.16;
  shapeWall("panel", outer, holes, px, 0.12);
  const xf = atEnd ? L + 0.16 : -0.16;
  for (const [a, b] of END_WINS) windowZ(a, b, WIN_B + 0.06, WIN_T, xf, sgn, 1);
  windowZ(6.3, 8.7, 5.0, 5.9, xf, sgn, 1);
  // ворота (2 створки)
  const gx1 = atEnd ? L + 0.16 : -0.24, gx2 = gx1 + 0.08;
  box("gate", gx1, gx2, 0, GATE[2], GATE[0] + 0.03, 7.49);
  box("gate", gx1, gx2, 0, GATE[2], 7.51, GATE[1] - 0.03);
  box("trim", gx1 - 0.02, gx2 + 0.02, GATE[2], GATE[2] + 0.1, GATE[0] - 0.1, GATE[1] + 0.1);
  for (const z of [GATE[0] - 0.1, GATE[1]]) box("trim", gx1 - 0.02, gx2 + 0.02, 0, GATE[2], z, z + 0.1);
  for (const z of [7.1, 7.9]) box("steel", atEnd ? gx2 : gx1 - 0.04, atEnd ? gx2 + 0.04 : gx1, 1.1, 1.6, z - 0.02, z + 0.02);
  // синие обрамления фронтона
  const tx = atEnd ? L + 0.16 : -0.22;
  for (const [z1, y1, z2, y2] of [[-OVH, EAVE - OVH * K, 6, ROOF_MID], [B + OVH, EAVE - OVH * K, 9, ROOF_MID]]) {
    beam("trim", tx + 0.03, 0.08, z1, y1 + 0.12, z2, y2 + 0.12, 0.22);
  }
  for (const [z1, z2] of [[5.6, 7.5], [9.4, 7.5]]) {
    const y1 = LANT_EAVE - 0.1 * 0.2, y2 = RIDGE;
    beam("trim", tx + 0.03, 0.08, z1, LANT_EAVE - 0.02 + 0.08, z2, RIDGE + 0.08, 0.2);
  }
  box("trim", tx, tx + 0.08, ROOF_MID, LANT_EAVE, 5.96, 6.08);
  box("trim", tx, tx + 0.08, ROOF_MID, LANT_EAVE, 8.92, 9.04);
  box("trim", tx, tx + 0.08, WIN_T, WIN_T + 0.06, -0.2, GATE[0] - 0.1);
  box("trim", tx, tx + 0.08, WIN_T, WIN_T + 0.06, GATE[1] + 0.1, B + 0.2);
}

function buildRoof() {
  const x1 = -0.3, x2 = L + 0.3;
  slab("roof", x1, x2, -OVH, EAVE - OVH * K, 6.02, ROOF_MID + 0.0, 0.06);
  slab("roof", x1, x2, 8.98, ROOF_MID, B + OVH, EAVE - OVH * K, 0.06);
  // фонарь: стены
  for (const zw of [6, 9]) {
    const sgn = zw === 6 ? -1 : 1;
    const zo = zw + sgn * 0.0, zi = zw - sgn * 0.12;
    const [a1, a2] = [Math.min(zo, zi), Math.max(zo, zi)];
    const wins = [];
    for (let k = 1; k < AX.length; k++) wins.push(...lanternWindows(k));
    box("panel", 0, L, ROOF_MID, 5.1, a1, a2);
    box("panel", 0, L, 6.0, LANT_EAVE, a1, a2);
    for (const [a, b] of complement(wins, 0, L)) box("panel", a, b, 5.1, 6.0, a1, a2);
    for (const [a, b] of wins) windowX(a, b, 5.1, 6.0, zo, sgn, 1);
    box("trim", 0, L, ROOF_MID, ROOF_MID + 0.1, Math.min(zo, zo + sgn * 0.05), Math.max(zo, zo + sgn * 0.05));
  }
  slab("roof", x1, x2, 5.6, LANT_EAVE - 0.4 * 0.2, 7.52, RIDGE, 0.06);
  slab("roof", x1, x2, 7.48, RIDGE, 9.4, LANT_EAVE - 0.4 * 0.2, 0.06);
  // конёк, карнизы
  box("trim", x1, x2, RIDGE, RIDGE + 0.1, 7.38, 7.62);
  for (const z of [-OVH, B + OVH]) {
    box("trim", x1, x2, EAVE - OVH * K - 0.14, EAVE - OVH * K + 0.08, z - 0.04, z + 0.04);
    const g = new THREE.CylinderGeometry(0.08, 0.08, x2 - x1, 12, 1, false, 0, Math.PI);
    g.rotateZ(Math.PI / 2);
    g.rotateX(z < 0 ? Math.PI / 2 : -Math.PI / 2);
    g.translate(L / 2, EAVE - OVH * K - 0.05, z + (z < 0 ? -0.1 : 0.1));
    put("gutter", g);
  }
  for (const z of [5.6, 9.4]) box("trim", x1, x2, LANT_EAVE - 0.08 - 0.12, LANT_EAVE - 0.08 + 0.03, z - 0.04, z + 0.04);
  // нижняя подшивка кровли изнутри (утеплённый потолок не делаем — видны прогоны)
}

function buildFrame() {
  for (const x of AX) {
    for (const z of [0.1, B - 0.1]) box("steel", x - 0.1, x + 0.1, 0, EAVE - 0.1, z - 0.1, z + 0.1);
    beam("steel", x, 0.12, 0.0, EAVE - 0.18, 6, ROOF_MID - 0.18, 0.25);
    beam("steel", x, 0.12, 9, ROOF_MID - 0.18, B, EAVE - 0.18, 0.25);
    box("steel", x - 0.06, x + 0.06, ROOF_MID - 0.3, ROOF_MID - 0.08, 6, 9);
    for (const z of [6.06, 8.94]) box("steel", x - 0.05, x + 0.05, ROOF_MID - 0.1, LANT_EAVE, z - 0.05, z + 0.05);
    beam("steel", x, 0.08, 6, LANT_EAVE - 0.1, 7.5, RIDGE - 0.1, 0.12);
    beam("steel", x, 0.08, 7.5, RIDGE - 0.1, 9, LANT_EAVE - 0.1, 0.12);
  }
  // прогоны
  for (let i = 0; i < 5; i++) {
    const t = (i + 0.5) / 5;
    for (const [z, y] of [[6 * t, EAVE + 1.3 * t], [B - 6 * t, EAVE + 1.3 * t]]) box("steel", 0, L, y - 0.16, y - 0.01, z - 0.04, z + 0.04);
  }
  // внутренняя обшивка панелей видна изнутри (те же панели) — достаточно
}

function buildInterior() {
  const xs = AX[1], xe = AX[AX.length - 2];
  // полы
  box("conc", 0, L, -0.15, 0.0, 6.0, 9.0);
  box("straw", 0.19, L - 0.19, -0.1, 0.02, 0.19, 5.4);
  box("straw", 0.19, L - 0.19, -0.1, 0.02, 9.6, B - 0.19);
  // кормушки (бетонные лотки)
  for (const [z1, z2] of [[5.4, 6.0], [9.0, 9.6]]) {
    box("feed", xs, xe, 0, 0.45, z1, z1 + 0.08);
    box("feed", xs, xe, 0, 0.45, z2 - 0.08, z2);
    box("feed", xs, xe, 0, 0.18, z1, z2);
    box("straw", xs, xe, 0.18, 0.26, z1 + 0.08, z2 - 0.08);
  }
  // ограждения вдоль кормушек: стойки + 3 трубы
  const posts = [], rails = [];
  for (const zf of [5.35, 9.65]) {
    for (let x = xs; x <= xe + 0.01; x += 1.5) posts.push([x, zf]);
    for (const y of [0.6, 0.95, 1.2]) rails.push([xs, xe, y, zf]);
  }
  // перегородки секций по осям
  for (let k = 1; k < AX.length - 1; k++) {
    const x = AX[k];
    for (const [z1, z2] of [[0.2, 5.35], [9.65, B - 0.2]]) {
      for (let z = z1; z <= z2 + 0.01; z += 1.3) posts.push([x, z]);
      for (const y of [0.4, 0.8, 1.2]) {
        const g = new THREE.CylinderGeometry(0.03, 0.03, z2 - z1, 8);
        g.rotateX(Math.PI / 2); g.translate(x, y, (z1 + z2) / 2);
        put("galv", g);
      }
    }
  }
  for (const [x, z] of posts) {
    const g = new THREE.CylinderGeometry(0.04, 0.04, 1.25, 8);
    g.translate(x, 0.625, z);
    put("galv", g);
  }
  for (const [a, b, y, z] of rails) {
    const g = new THREE.CylinderGeometry(0.03, 0.03, b - a, 8);
    g.rotateZ(Math.PI / 2); g.translate((a + b) / 2, y, z);
    put("galv", g);
  }
  // торцевые подсобные помещения
  for (const xw of [AX[1], AX[AX.length - 2]]) {
    box("inner", xw - 0.06, xw + 0.06, 0, 3.0, 0.2, 5.7);
    box("inner", xw - 0.06, xw + 0.06, 0, 3.0, 9.3, B - 0.2);
  }
  // светильники
  for (let x = 7.5; x < L; x += 6) {
    const g = new THREE.CylinderGeometry(0.25, 0.32, 0.12, 16);
    g.translate(x, ROOF_MID - 0.6, 7.5);
    put("lamp", g);
    box("steel", x - 0.01, x + 0.01, ROOF_MID - 0.55, ROOF_MID - 0.25, 7.49, 7.51);
  }
}

function buildSheep(scene) {
  const r = rnd(21);
  const pts = [];
  for (let k = 2; k < AX.length - 1; k++) {
    const a = AX[k - 1] + 0.5, b = AX[k] - 0.5;
    for (const [z1, z2, face] of [[0.6, 5.0, 1], [10.0, 14.4, -1]]) {
      const n = 26;
      for (let i = 0; i < n; i++) {
        const nearFeed = r() < 0.55;
        const x = a + r() * (b - a);
        const z = nearFeed ? (face > 0 ? z2 - r() * 0.5 : z1 + r() * 0.5) : z1 + r() * (z2 - z1);
        const ang = nearFeed ? (face > 0 ? -Math.PI / 2 : Math.PI / 2) + (r() - 0.5) * 0.5 : r() * Math.PI * 2;
        if (pts.some((p) => Math.hypot(p[0] - x, p[1] - z) < 0.7)) continue;
        pts.push([x, z, ang, 0.9 + r() * 0.2]);
      }
    }
  }
  const body = new THREE.SphereGeometry(0.5, 20, 14); body.scale(1.0, 0.62, 0.62);
  const head = new THREE.SphereGeometry(0.5, 14, 10); head.scale(0.42, 0.34, 0.28);
  const leg = new THREE.CylinderGeometry(0.035, 0.03, 0.42, 6);
  const ear = new THREE.SphereGeometry(0.5, 8, 6); ear.scale(0.16, 0.05, 0.08);
  const mWool = new THREE.MeshStandardMaterial({ map: texWool, color: 0xf2ece0, roughness: 1 });
  const mHead = new THREE.MeshStandardMaterial({ color: 0xe8ddd0, roughness: 0.9 });
  const mLeg = new THREE.MeshStandardMaterial({ color: 0xcfc3b4, roughness: 0.9 });
  const ib = new THREE.InstancedMesh(body, mWool, pts.length);
  const ih = new THREE.InstancedMesh(head, mHead, pts.length);
  const ie = new THREE.InstancedMesh(ear, mHead, pts.length * 2);
  const il = new THREE.InstancedMesh(leg, mLeg, pts.length * 4);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  pts.forEach(([x, z, ang, sc], i) => {
    const base = new THREE.Matrix4().compose(new THREE.Vector3(x, 0, z), q.setFromAxisAngle(up, ang), s.set(sc, sc, sc));
    const local = (lx, ly, lz, rx = 0) => new THREE.Matrix4().multiplyMatrices(base,
      new THREE.Matrix4().makeTranslation(lx, ly, lz).multiply(new THREE.Matrix4().makeRotationZ(rx)));
    ib.setMatrixAt(i, local(0, 0.68, 0));
    const down = (i % 3 === 0) ? -0.35 : 0;
    ih.setMatrixAt(i, local(0.55, 0.82 + down, 0, -0.5 + down));
    ie.setMatrixAt(2 * i, local(0.5, 0.92 + down, 0.13));
    ie.setMatrixAt(2 * i + 1, local(0.5, 0.92 + down, -0.13));
    [[0.3, 0.13], [0.3, -0.13], [-0.3, 0.13], [-0.3, -0.13]].forEach(([lx, lz], j) => il.setMatrixAt(4 * i + j, local(lx, 0.21, lz)));
  });
  for (const im of [ib, ih, ie, il]) { im.castShadow = true; im.receiveShadow = true; scene.add(im); }
  return pts.length;
}

function buildSite(scene) {
  const grass = new THREE.Mesh(new THREE.PlaneGeometry(5000, 5000), new THREE.MeshStandardMaterial({ map: texGrass, roughness: 1 }));
  grass.rotation.x = -Math.PI / 2; grass.position.set(58, -0.02, 7.5);
  worldUV(grass.geometry.rotateX(0)); // uv по x/y плоскости -> после поворота это x/z
  grass.receiveShadow = true; scene.add(grass);
  const gm = new THREE.MeshStandardMaterial({ map: texGravel, roughness: 1 });
  const mk = (x1, x2, z1, z2, mat, y = 0.0) => {
    const g = new THREE.PlaneGeometry(x2 - x1, z2 - z1); g.rotateX(-Math.PI / 2); g.translate((x1 + x2) / 2, y, (z1 + z2) / 2);
    worldUV(g); const me = new THREE.Mesh(g, mat); me.receiveShadow = true; scene.add(me);
  };
  mk(-40, L + 40, -14, -6, gm, 0.005);        // дорога вдоль оси А
  mk(-30, 0, -6, B + 6, gm, 0.004);           // площадка у ворот 1
  mk(L, L + 30, -6, B + 6, gm, 0.004);        // площадка у ворот 21
  mk(-1.2, L + 1.2, -1.2, B + 1.2, M.conc, 0.01); // отмостка
  // деревья (тополя / карагачи) на заднем плане
  const r = rnd(33);
  const trunk = new THREE.MeshStandardMaterial({ color: 0x5a4632, roughness: 1 });
  const leaves = [0x3f5a26, 0x4c6a2c, 0x5a7232].map((c) => new THREE.MeshStandardMaterial({ color: c, roughness: 1 }));
  const tg = new THREE.CylinderGeometry(0.15, 0.25, 3, 6);
  const add = (x, z, h, w) => {
    const t = new THREE.Mesh(tg, trunk); t.position.set(x, 1.5, z); t.castShadow = true; scene.add(t);
    const mat = leaves[(r() * 3) | 0];
    for (let i = 0; i < 4; i++) {
      const c = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 2), mat);
      const sx = w * (0.6 + r() * 0.3);
      c.scale.set(sx, h * (0.5 + r() * 0.2), sx);
      c.position.set(x + (r() - 0.5) * w * 0.8, 2.5 + h * (0.5 + i * 0.25), z + (r() - 0.5) * w * 0.8);
      c.castShadow = true; scene.add(c);
    }
  };
  for (let x = -80; x < 200; x += 5 + r() * 5) add(x, 60 + r() * 15, 4 + r() * 4, 2 + r() * 1.5);
  for (let z = -40; z < 60; z += 6 + r() * 6) add(-90 - r() * 10, z, 4 + r() * 3, 2.5);
  for (let z = -40; z < 60; z += 6 + r() * 6) add(L + 90 + r() * 10, z, 4 + r() * 3, 2.5);
  for (let x = -80; x < 200; x += 7 + r() * 6) add(x, -90 - r() * 20, 4 + r() * 4, 2 + r() * 1.5);
}

// ------------------------------------------------------------ scene setup
export async function init(width, height, mode = "barn") {
  const CX = mode === "complex";
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  renderer.setSize(width, height);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.9;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const skyTex = canvasTex(1024, 512, (g, w, h) => {
    const gr = g.createLinearGradient(0, 0, 0, h / 2);
    gr.addColorStop(0, "#2f6fc4"); gr.addColorStop(0.55, "#6fa6e0"); gr.addColorStop(1, "#d6e6f4");
    g.fillStyle = gr; g.fillRect(0, 0, w, h / 2);
    const r = rnd(17);
    for (let c = 0; c < 26; c++) {           // перистые облака
      const cx = r() * w, cy = h * (0.2 + r() * 0.26), len = 80 + r() * 220;
      for (let n = 0; n < 40; n++) {
        g.fillStyle = `rgba(255,255,255,${0.04 + r() * 0.06})`;
        g.beginPath(); g.ellipse(cx + (r() - 0.5) * len, cy + (r() - 0.5) * 10, 20 + r() * 50, 3 + r() * 6, 0, 0, 7); g.fill();
      }
    }
    const gg = g.createLinearGradient(0, h / 2, 0, h);
    gg.addColorStop(0, "#9aa275"); gg.addColorStop(1, "#5d6640");
    g.fillStyle = gg; g.fillRect(0, h / 2, w, h / 2);
  }, 1, 1);
  skyTex.repeat.set(1, 1);
  skyTex.mapping = THREE.EquirectangularReflectionMapping;
  scene.background = skyTex;
  scene.backgroundIntensity = 1.0;
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromEquirectangular(skyTex).texture;
  scene.environmentIntensity = 0.8;
  scene.fog = CX ? new THREE.Fog(0xc9d6c8, 500, 2600) : new THREE.Fog(0xcfdeea, 250, 2200);
  const sun = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(48), THREE.MathUtils.degToRad(-125));

  const dl = new THREE.DirectionalLight(0xfff1dc, 3.2);
  const C0 = CX ? new THREE.Vector3(117, 0, -159) : new THREE.Vector3(58, 0, 7.5);
  dl.position.copy(sun).multiplyScalar(CX ? 400 : 150).add(C0);
  dl.target.position.copy(C0);
  dl.castShadow = true;
  dl.shadow.mapSize.set(8192, 8192);
  const sc = dl.shadow.camera; const E = CX ? 215 : 80;
  sc.left = -E; sc.right = E; sc.top = E; sc.bottom = -E; sc.near = 1; sc.far = CX ? 900 : 400;
  dl.shadow.bias = -0.0004; dl.shadow.normalBias = 0.03;
  scene.add(dl, dl.target);
  const hemi = new THREE.HemisphereLight(0xcfe3ff, 0x6c6a4f, 0.6);
  scene.add(hemi);

  if (CX) { buildComplex(scene); return { renderer, scene, dl, hemi, lamps: [], nSheep: 0 }; }
  buildLongWall(0); buildLongWall(1); buildEndWall(false); buildEndWall(true);
  buildRoof(); buildFrame(); buildInterior();
  for (const [k, list] of Object.entries(buckets)) {
    const mesh = new THREE.Mesh(mergeGeometries(list, false), M[k]);
    mesh.castShadow = k !== "glass" && k !== "lamp"; mesh.receiveShadow = true;
    if (["panel", "inner", "roof"].includes(k)) M[k].side = THREE.DoubleSide;
    scene.add(mesh);
  }
  const nSheep = buildSheep(scene);
  buildSite(scene);

  // интерьерные лампы (включаются для вида изнутри)
  const lamps = [];
  for (let x = 10.5; x < L; x += 12) {
    const pl = new THREE.PointLight(0xfff0d6, 0, 22, 1.6);
    pl.position.set(x, ROOF_MID - 0.8, 7.5); scene.add(pl); lamps.push(pl);
  }
  return { renderer, scene, dl, hemi, lamps, nSheep };
}

export const VIEWS = {
  aerial: { pos: [-40, 26, -48], look: [40, 2, 10], fov: 38 },
  front: { pos: [-27, 1.7, 7.5], look: [0, 3.3, 7.5], fov: 42 },
  corner: { pos: [-19, 1.75, -21], look: [22, 2.6, 6], fov: 52 },
  side: { pos: [58.5, 5, -60], look: [58.5, 3.0, 7.5], fov: 58 },
  back: { pos: [L + 30, 22, B + 42], look: [60, 0, 5], fov: 40 },
  interior: { pos: [6.2, 1.75, 7.5], look: [60, 1.5, 7.5], fov: 62, inside: true },
  pens: { pos: [20.5, 2.6, 8.4], look: [27, 0.6, 2.0], fov: 60, inside: true },
};

export function render(ctx, name) {
  const v = VIEWS[name] || VIEWS_COMPLEX[name];
  const { renderer, scene } = ctx;
  const size = renderer.getSize(new THREE.Vector2());
  const cam = new THREE.PerspectiveCamera(v.fov, size.x / size.y, v.pos[1] > 40 ? 2 : 0.1, 5000);
  cam.position.set(...v.pos); cam.lookAt(...v.look);
  ctx.lamps.forEach((l) => (l.intensity = v.inside ? 45 : 0));
  ctx.hemi.intensity = v.inside ? 0.8 : 0.6;
  renderer.toneMappingExposure = v.inside ? 0.95 : 0.9;
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL("image/png");
}

// ============================================================ комплекс ОВК-6-ЭП
// Генплан: X — на восток, Y — на север (м, от ЮЗ угла ограждения). three: x = X, z = -Y.
// Компоновка по референсам: 2 ряда по 3 овчарни по обе стороны центральной асфальтированной дороги.
const SITE = [235, 318];
const BARN_X = [115, 150, 185], ROAD_C = [154, 162], BARN_S = [25, 142], BARN_N = [174, 291], PADDOCK = 8;
const ROADS = [[0, 154, 222, 162], [95, 10, 102, 305], [215, 10, 222, 305], [95, 10, 222, 17], [95, 298, 222, 305],
  [30, 142, 78, 154], [58, 164, 82, 170]];
for (const x of BARN_X) {
  ROADS.push([x + 3, 148, x + 12, 154], [x + 3, 162, x + 12, 168], [x + 4.5, 17, x + 10.5, 25], [x + 4.5, 291, x + 10.5, 298]);
}

function flush(group) {
  for (const [k, list] of Object.entries(buckets)) {
    const mesh = new THREE.Mesh(mergeGeometries(list, false), M[k]);
    mesh.castShadow = k !== "glass" && k !== "lamp"; mesh.receiveShadow = true;
    if (["panel", "inner", "roof", "wall2", "roof2", "sect"].includes(k)) M[k].side = THREE.DoubleSide;
    group.add(mesh);
    delete buckets[k];
  }
  return group;
}
// контур стены в плоскости (u,y): низ y0, вырезы-ниши снизу [a,b,h], верх по точкам top (u убывает)
function wallOutline(len, y0, notches, top) {
  const o = [[0, y0]];
  for (const [a, b, h] of [...notches].sort((p, q) => p[0] - q[0])) o.push([a, y0], [a, h], [b, h], [b, y0]);
  o.push([len, y0], ...top);
  return o;
}
function wallX(mat, outer, holes, z0, depth) {           // стена в плоскости (x,y), толщина по z
  const sh = new THREE.Shape(outer.map(([u, y]) => new THREE.Vector2(u, y)));
  for (const h of holes) sh.holes.push(new THREE.Path(h.map(([u, y]) => new THREE.Vector2(u, y))));
  const g = new THREE.ExtrudeGeometry(sh, { depth, bevelEnabled: false });
  g.translate(0, 0, z0);
  put(mat, g);
}
// door: [a, b, h, kind]  kind: "door" | "sect"
function opening(axis, a, b, h, kind, f, sgn) {
  const o = f - sgn * 0.06, [p1, p2] = [Math.min(f, o), Math.max(f, o)];
  const [t1, t2] = [Math.min(f, f + sgn * 0.04), Math.max(f, f + sgn * 0.04)];
  const B3 = axis === "x" ? (m, u1, u2, y1, y2, q1, q2) => box(m, u1, u2, y1, y2, q1, q2) : (m, u1, u2, y1, y2, q1, q2) => box(m, q1, q2, y1, y2, u1, u2);
  B3(kind, a + 0.02, b - 0.02, 0, h, p1, p2);
  if (kind === "sect") for (let y = 0.5; y < h; y += 0.5) B3("steel", a + 0.05, b - 0.05, y - 0.015, y + 0.015, ...[Math.min(f, f + sgn * 0.01), Math.max(f, f + sgn * 0.01)]);
  else B3("steel", b - 0.22, b - 0.12, 1.0, 1.04, t1, t2);
  B3("trim", a - 0.08, b + 0.08, h, h + 0.1, t1, t2);
  B3("trim", a - 0.08, a, 0, h, t1, t2);
  B3("trim", b, b + 0.08, 0, h, t1, t2);
}
// двускатное здание, конёк вдоль x. o: {Lb, W, eave, ridge, wall, roof, S:{wins,doors}, N:{..}, E0:{..}, E1:{..}, strip}
function gable(o) {
  const { Lb, W, eave, ridge } = o, P = 1.0, t = 0.2, ov = 0.45, k = (ridge - eave) / (W / 2);
  const wall = o.wall || "panel", roofm = o.roof || "roof";
  // длинные стены: S — z = W (нормаль +z), N — z = 0 (нормаль -z)
  for (const [key, zf, sgn] of [["S", W + t / 2, 1], ["N", -t / 2, -1]]) {
    const sd = o[key] || {}, wins = [...(sd.wins || [])], doors = sd.doors || [];
    if (o.strip) for (let x = 0; x < Lb - 0.1; x += 6) {
      const [a, b] = [x + 0.15, Math.min(x + 5.85, Lb - 0.15)];
      if (!doors.some((d) => d[2] > o.strip[0] && d[0] < b && d[1] > a)) wins.push([a, b, o.strip[0], o.strip[1], 2]);
    }
    for (const [a, b] of complement(doors.map((d) => [d[0], d[1]]), 0, Lb)) box("blocks", a, b, 0, P, Math.min(zf, zf - sgn * t), Math.max(zf, zf - sgn * t));
    const outer = wallOutline(Lb, P, doors.map((d) => [d[0], d[1], d[2]]), [[Lb, eave], [0, eave]]);
    wallX(wall, outer, wins.map(([a, b, y1, y2]) => rectPath(a, y1, b, y2)), sgn > 0 ? zf - 0.12 : zf, 0.12);
    for (const [a, b, y1, y2, m] of wins) windowX(a, b, y1, y2, zf, sgn, m ?? 1);
    for (const [a, b, h, kind] of doors) opening("x", a, b, h, kind || "door", zf, sgn);
    box("trim", 0, Lb, P, P + 0.05, Math.min(zf, zf + sgn * 0.03), Math.max(zf, zf + sgn * 0.03));
    for (const x of [0, Lb]) box("trim", x - 0.12, x + 0.12, P, eave, Math.min(zf, zf + sgn * 0.06), Math.max(zf, zf + sgn * 0.06));
  }
  // торцы: E0 — x = 0 (нормаль -x), E1 — x = Lb
  for (const [key, xf, sgn] of [["E0", -t / 2, -1], ["E1", Lb + t / 2, 1]]) {
    const sd = o[key] || {}, wins = sd.wins || [], doors = sd.doors || [];
    for (const [a, b] of complement(doors.map((d) => [d[0], d[1]]), -t / 2, W + t / 2)) box("blocks", Math.min(xf, xf - sgn * t), Math.max(xf, xf - sgn * t), 0, P, a, b);
    const outer = wallOutline(W + t, P, doors.map((d) => [d[0] + t / 2, d[1] + t / 2, d[2]]), [[W + t, eave], [W / 2 + t / 2, ridge], [0, eave]]).map(([u, y]) => [u - t / 2, y]);
    shapeWall(wall, outer, wins.map(([a, b, y1, y2]) => rectPath(a, y1, b, y2)), sgn > 0 ? xf - 0.12 : xf, 0.12);
    for (const [a, b, y1, y2, m] of wins) windowZ(a, b, y1, y2, xf, sgn, m ?? 1);
    for (const [a, b, h, kind] of doors) opening("z", a, b, h, kind || "door", xf, sgn);
    const tx = sgn > 0 ? xf : xf - 0.08;
    beam("trim", tx + 0.04, 0.08, -ov, eave - ov * k + 0.14, W / 2, ridge + 0.14, 0.22);
    beam("trim", tx + 0.04, 0.08, W / 2, ridge + 0.14, W + ov, eave - ov * k + 0.14, 0.22);
    box("trim", tx, tx + 0.08, P, P + 0.05, -t / 2, W + t / 2);
  }
  const x1 = -0.35, x2 = Lb + 0.35;
  slab(roofm, x1, x2, -ov, eave - ov * k, W / 2 + 0.02, ridge, 0.06);
  slab(roofm, x1, x2, W / 2 - 0.02, ridge, W + ov, eave - ov * k, 0.06);
  box("trim", x1, x2, ridge, ridge + 0.1, W / 2 - 0.2, W / 2 + 0.2);
  for (const z of [-ov, W + ov]) {
    box("trim", x1, x2, eave - ov * k - 0.14, eave - ov * k + 0.08, z - 0.04, z + 0.04);
    const g = new THREE.CylinderGeometry(0.08, 0.08, x2 - x1, 12, 1, false, 0, Math.PI);
    g.rotateZ(Math.PI / 2); g.rotateX(z < 0 ? Math.PI / 2 : -Math.PI / 2);
    g.translate(Lb / 2, eave - ov * k - 0.05, z + (z < 0 ? -0.1 : 0.1));
    put("gutter", g);
    for (const x of [0.35, Lb - 0.35]) {
      const d = new THREE.CylinderGeometry(0.05, 0.05, eave - 0.3, 10);
      d.translate(x, (eave - 0.3) / 2 + 0.25, z < 0 ? -0.3 : W + 0.3);
      put("gutter", d);
    }
  }
  box("conc", -1, Lb + 1, 0, 0.03, -1, W + 1);
}
// поставить группу: локальная ось x здания -> направление генплана
function place(scene, g, X, Y, alongY) {
  if (alongY) { g.rotation.y = Math.PI / 2; g.position.set(X, 0, -Y); }  // local x -> север, local z -> восток
  else g.position.set(X, 0, -Y);                                          // local x -> восток, local z -> юг
  scene.add(g);
  return g;
}

function silo(group, x, z) {
  const g = new THREE.Group();
  const add = (geo, y) => { const m = new THREE.Mesh(geo, M.galv); m.position.y = y; m.castShadow = m.receiveShadow = true; g.add(m); };
  add(new THREE.CylinderGeometry(1.3, 1.3, 4.6, 28), 5.3);
  add(new THREE.ConeGeometry(1.3, 1.2, 28), 8.2);
  add(new THREE.CylinderGeometry(1.3, 0.25, 1.6, 28), 2.2);
  for (const [dx, dz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) {
    const leg = new THREE.Mesh(new THREE.BoxGeometry(0.12, 3.0, 0.12), M.steel);
    leg.position.set(dx * 0.95, 1.5, dz * 0.95); leg.castShadow = true; g.add(leg);
  }
  for (let y = 3.6; y < 7.6; y += 0.6) {             // кольцевые рёбра
    const r = new THREE.Mesh(new THREE.TorusGeometry(1.31, 0.025, 4, 28).rotateX(Math.PI / 2), M.steel); r.position.y = y; g.add(r);
  }
  g.position.set(x, 0, z); group.add(g);
}

function buildComplex(scene) {
  // стилистика по референсу: бежевые стены, красная отделка, светлые ворота
  M.panel.color.set(0xe3d3ad); M.trim.color.set(0x8c2a1c); M.frame.color.set(0x6d2418);
  M.gate.color.set(0xe6e8ea); M.gate.map = texPanel;
  M.wall2.color.set(0xf1e4c4); M.roof2.color.set(0xb4553a);
  M.asph = new THREE.MeshStandardMaterial({ map: texGravel, color: 0x5c5f63, roughness: 0.9 });
  M.wood = new THREE.MeshStandardMaterial({ color: 0xc9a46c, roughness: 0.85 });
  M.dirt = new THREE.MeshStandardMaterial({ map: texGravel, color: 0x9c8466, roughness: 1 });
  M.white = new THREE.MeshStandardMaterial({ color: 0xf2f2f2, roughness: 0.6 });

  // --- овчарня (эталон) + тамбур + 2 силоса у торца x = 0
  buildLongWall(0); buildLongWall(1); buildEndWall(false); buildEndWall(true); buildRoof(); buildFrame();
  box("conc", -1.2, L + 1.2, 0, 0.03, -1.2, B + 1.2);
  const barn = flush(new THREE.Group());
  gable({ Lb: 6, W: 4.6, eave: 3.4, ridge: 3.9, N: {}, S: {}, E0: { doors: [[0.4, 4.2, 3.1, "sect"]] } });
  const vest = flush(new THREE.Group());
  vest.rotation.y = Math.PI; vest.position.set(0.25, 0, 9.8);   // local x -> -x (наружу от торца)
  barn.add(vest);
  silo(barn, -2.6, 2.2); silo(barn, -2.6, 12.8);
  for (const z of [2.2, 12.8]) {                                 // шнек силос -> тамбур
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 3.2, 10).rotateX(Math.PI / 2), M.galv);
    p.position.set(-2.6, 3.4, z < 7.5 ? z + 1.6 : z - 1.6); p.castShadow = true; barn.add(p);
  }
  // южный ряд: торец x = 0 у Y = 142, здание уходит на юг; северный: торец у Y = 174, на север
  BARN_X.forEach((X, i) => {
    const gs = barn.clone(); gs.rotation.y = -Math.PI / 2; gs.position.set(X + 15, 0, -BARN_S[1]); scene.add(gs);
    const gn = barn.clone(); gn.rotation.y = Math.PI / 2; gn.position.set(X, 0, -BARN_N[0]); scene.add(gn);
  });
  // выгулы вдоль восточных стен: деревянные жерди, оцинкованные калитки
  for (const X of BARN_X) for (const [y0] of [[BARN_S[0]], [BARN_N[0]]]) {
    const x1 = X + 16, x2 = X + 16 + PADDOCK, ya = y0 + 3, yb = y0 + 114;
    box("dirt", x1, x2, 0, 0.04, -yb, -ya);
    const post = (x, y) => box("wood", x - 0.07, x + 0.07, 0, 1.4, -y - 0.07, -y + 0.07);
    for (let y = ya; y <= yb + 0.01; y += 2.5) post(x2, y);
    for (let x = x1; x <= x2 + 0.01; x += 2.0) { post(x, ya); post(x, yb); }
    for (const h of [0.45, 0.8, 1.15]) {
      box("wood", x2 - 0.03, x2 + 0.03, h, h + 0.12, -yb, -ya);
      for (const y of [ya, yb]) box("wood", x1, x2 - 3.2, h, h + 0.12, -y - 0.03, -y + 0.03);
    }
    for (const y of [ya, yb]) {                                  // калитка 3 м
      box("galv", x2 - 3.1, x2 - 0.1, 1.15, 1.2, -y - 0.03, -y + 0.03);
      box("galv", x2 - 3.1, x2 - 0.1, 0.2, 0.25, -y - 0.03, -y + 0.03);
      for (let x = x2 - 3.1; x <= x2 - 0.05; x += 0.5) box("galv", x - 0.02, x + 0.02, 0.2, 1.2, -y - 0.03, -y + 0.03);
    }
  }
  flush(scene);

  // --- склад кормов 48 x 18 вдоль центральной дороги, ворота на север
  const sw = [[1.5, 5.5, 4.6, 5.4, 2], [12.5, 16.5, 4.6, 5.4, 2]];
  gable({ Lb: 48, W: 18, eave: 6.0, ridge: 7.2, strip: [4.6, 5.4],
    N: { doors: [[9, 13, 4.5, "sect"], [33, 37, 4.5, "sect"]] }, S: {},
    E0: { wins: sw, doors: [[7, 11, 4.5, "sect"]] }, E1: { wins: sw, doors: [[7, 11, 4.5, "sect"]] } });
  place(scene, flush(new THREE.Group()), 30, 142, false);

  // --- бытовой корпус 24 x 12, фасад по оси А — на юг, к дороге
  const wS = [[1.5, 4.5, 1.1, 2.4, 2], [10.5, 13.5, 1.1, 2.4, 2], [16.5, 19.5, 1.1, 2.4, 2], [20.5, 23.0, 1.1, 2.4, 1]];
  const wN = [[1.0, 3.0, 1.5, 2.4, 1], [5.3, 6.7, 1.7, 2.4, 0], [8.3, 9.7, 1.7, 2.4, 0], [11.3, 12.7, 1.7, 2.4, 0],
    [14.5, 17.0, 1.5, 2.4, 1], [18.8, 20.2, 1.7, 2.4, 0], [21.8, 23.2, 1.7, 2.4, 0]];
  gable({ Lb: 24, W: 12, eave: 3.3, ridge: 4.9, wall: "wall2", roof: "roof2",
    S: { wins: wS, doors: [[7.0, 8.2, 2.2]] }, N: { wins: wN },
    E0: { wins: [[1.5, 3.5, 1.1, 2.4, 1], [8.5, 10.5, 1.1, 2.4, 1]] }, E1: { doors: [[5.4, 6.6, 2.2]] } });
  box("trim", 6.6, 8.6, 2.45, 2.55, 12.1, 13.6);
  for (const x of [6.7, 8.5]) box("steel", x - 0.04, x + 0.04, 0, 2.45, 13.5, 13.58);
  box("conc", 6.4, 8.8, 0, 0.15, 12.1, 16);
  place(scene, flush(new THREE.Group()), 30, 184, false);

  // --- КПП 6 x 4 у въезда, шлагбаум, дезбарьер
  gable({ Lb: 6, W: 4, eave: 2.8, ridge: 3.4, wall: "wall2", roof: "roof2",
    S: { doors: [[3.8, 4.8, 2.1]], wins: [[1.0, 2.8, 1.1, 2.2, 1]] }, E0: { wins: [[0.8, 3.2, 1.1, 2.2, 1]] }, N: { wins: [[2, 4, 1.4, 2.2, 1]] } });
  place(scene, flush(new THREE.Group()), 5, 168, false);
  box("steel", 11.6, 11.9, 0, 1.0, -163.5, -163.2);
  box("white", 11.65, 11.85, 0.9, 0.98, -163.3, -154.4);
  for (let y = 155; y < 163; y += 1.0) box("trim", 11.64, 11.86, 0.899, 0.981, -y - 0.5, -y);
  box("conc", 13.6, 23.4, 0, 0.12, -162, -154);
  box("galv", 13.6, 13.8, 0.12, 0.5, -162, -154); box("galv", 23.2, 23.4, 0.12, 0.5, -162, -154);
  const dez = new THREE.Mesh(new THREE.PlaneGeometry(9.4, 7.8).rotateX(-Math.PI / 2),
    new THREE.MeshStandardMaterial({ color: 0x4e5f5a, roughness: 0.08, metalness: 0.2 }));
  dez.position.set(18.5, 0.1, -158); dez.receiveShadow = true; scene.add(dez);
  // разметка центральной дороги
  for (let x = 26; x < 212; x += 6) box("white", x, x + 3, 0.07, 0.075, -158.08, -157.92);
  // стоянка: несколько машин
  const car = (x, y, c) => {
    const m = new THREE.MeshStandardMaterial({ color: c, roughness: 0.35, metalness: 0.6 });
    const b1 = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.75, 4.4), m); b1.position.set(x, 0.65, -y);
    const b2 = new THREE.Mesh(new THREE.BoxGeometry(1.6, 0.6, 2.4), m); b2.position.set(x, 1.3, -y + 0.2);
    for (const b of [b1, b2]) { b.castShadow = true; scene.add(b); }
  };
  car(61, 167, 0xf0f0f0); car(64, 167, 0x2c3440); car(70, 167, 0x8a8f96);
  flush(scene);

  // --- рулонные тюки сена у восточного торца склада
  const bale = new THREE.CylinderGeometry(0.75, 0.75, 1.2, 20).rotateX(Math.PI / 2);
  const bm = new THREE.InstancedMesh(bale, M.straw, 60);
  let n = 0;
  for (let r = 0; r < 2; r++) for (let i = 0; i < 10; i++) bm.setMatrixAt(n++, new THREE.Matrix4().makeTranslation(81 + r * 0.0, 0.75 + r * 1.3, -(126 + i * 1.55)));
  for (let i = 0; i < 10; i++) bm.setMatrixAt(n++, new THREE.Matrix4().makeTranslation(82.4, 0.75, -(126 + i * 1.55)));
  bm.count = n; bm.castShadow = bm.receiveShadow = true; scene.add(bm);
  buildComplexSite(scene);
}

function buildComplexSite(scene) {
  const grass = new THREE.Mesh(new THREE.PlaneGeometry(8000, 8000), new THREE.MeshStandardMaterial({ map: texGrass, roughness: 1 }));
  grass.rotation.x = -Math.PI / 2; grass.position.set(117, -0.1, -159);
  worldUV(grass.geometry); grass.receiveShadow = true; scene.add(grass);
  const lawn = new THREE.MeshStandardMaterial({ map: texGrass, color: 0xd8e6b8, roughness: 1 });
  const geos = [], lawns = [];
  const pl = (x1, y1, x2, y2, y, arr) => {
    const g = new THREE.PlaneGeometry(x2 - x1, y2 - y1); g.rotateX(-Math.PI / 2); g.translate((x1 + x2) / 2, y, -(y1 + y2) / 2);
    worldUV(g); arr.push(g);
  };
  pl(0, 0, SITE[0], SITE[1], 0.0, lawns);
  ROADS.forEach(([x1, y1, x2, y2], i) => pl(x1, y1, x2, y2, 0.06 + i * 0.002, geos));
  pl(-60, 154, 0, 162, 0.06, geos);                           // подъездная дорога
  const rm = new THREE.Mesh(mergeGeometries(geos), M.asph); rm.receiveShadow = true; scene.add(rm);
  const lm = new THREE.Mesh(mergeGeometries(lawns), lawn); lm.receiveShadow = true; scene.add(lm);
  // бордюры центральной дороги
  for (const y of [ROAD_C[0], ROAD_C[1]]) box("conc", 0, 222, 0, 0.15, -y - 0.1, -y + 0.1);
  flush(scene);

  // ограждение: столбы + сетка, въезд с запада
  const link = canvasTex(64, 64, (g, w, h) => {
    g.clearRect(0, 0, w, h); g.strokeStyle = "rgba(160,168,176,1)"; g.lineWidth = 3;
    g.beginPath(); g.moveTo(0, 0); g.lineTo(w, h); g.moveTo(w, 0); g.lineTo(0, h); g.stroke();
  }, 0.12, 0.12);
  const fm = new THREE.MeshStandardMaterial({ map: link, transparent: true, alphaTest: 0.3, side: THREE.DoubleSide, metalness: 0.6, roughness: 0.4 });
  const [W, H] = SITE;
  const segs = [[[0, 154], [0, 0]], [[0, 0], [W, 0]], [[W, 0], [W, H]], [[W, H], [0, H]], [[0, H], [0, 162]]];
  const fg = [], posts = [];
  for (const [[ax, ay], [bx, by]] of segs) {
    const len = Math.hypot(bx - ax, by - ay);
    const g = new THREE.PlaneGeometry(len, 1.9);
    g.rotateY(-Math.atan2(-(by - ay), bx - ax));
    g.translate((ax + bx) / 2, 1.0, -(ay + by) / 2);
    const uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * len, uv.getY(i) * 1.9);
    fg.push(g);
    for (let d = 0; d <= len + 0.01; d += 3) posts.push([ax + (bx - ax) * d / len, ay + (by - ay) * d / len]);
  }
  scene.add(new THREE.Mesh(mergeGeometries(fg), fm));
  const pm = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.04, 0.04, 2.1, 8), M.galv, posts.length);
  posts.forEach(([x, y], i) => pm.setMatrixAt(i, new THREE.Matrix4().makeTranslation(x, 1.05, -y)));
  pm.castShadow = true; scene.add(pm);

  // деревья: ряд по периметру, аллея у въезда, лесополоса снаружи
  const r = rnd(71), trees = [];
  const line = (ax, ay, bx, by, step, off) => {
    const len = Math.hypot(bx - ax, by - ay);
    for (let d = step / 2; d < len; d += step) trees.push([ax + (bx - ax) * d / len + (r() - 0.5) * off, ay + (by - ay) * d / len + (r() - 0.5) * off]);
  };
  line(4, 4, W - 4, 4, 9, 0.6); line(W - 4, 4, W - 4, H - 4, 9, 0.6); line(W - 4, H - 4, 4, H - 4, 9, 0.6);
  line(4, H - 4, 4, 168, 9, 0.6); line(4, 148, 4, 8, 9, 0.6);
  line(86, 151, 92, 151, 9, 0); line(86, 165, 92, 165, 9, 0);
  for (const x of [26, 84, 90]) trees.push([x, 165]);
  for (let x = 6; x < 92; x += 10) if (x < 28 || x > 80) trees.push([x, 151]);
  for (const k of [0, 1, 2]) {
    line(-25 - k * 6, -20, -25 - k * 6, 140, 6, 2.5); line(-25 - k * 6, 176, -25 - k * 6, 340, 6, 2.5);
    line(260 + k * 6, -20, 260 + k * 6, 340, 6, 2.5); line(-25, 340 + k * 6, 260, 340 + k * 6, 6, 2.5);
  }
  const trunk = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.15, 0.25, 3, 6), new THREE.MeshStandardMaterial({ color: 0x5a4632, roughness: 1 }), trees.length);
  const cols = [0x3f5a26, 0x4c6a2c, 0x5a7232];
  const crowns = cols.map((c) => new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 2), new THREE.MeshStandardMaterial({ color: c, roughness: 1 }), trees.length * 3));
  const cnt = [0, 0, 0], m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3();
  trees.forEach(([x, y], i) => {
    const h = 4 + r() * 4, w = 2 + r() * 1.5, ci = (r() * 3) | 0;
    trunk.setMatrixAt(i, m4.makeTranslation(x, 1.5, -y));
    for (let j = 0; j < 3; j++) {
      const sx = w * (0.6 + r() * 0.3);
      sv.set(sx, h * (0.5 + r() * 0.2), sx);
      m4.compose(new THREE.Vector3(x + (r() - 0.5) * w * 0.8, 2.5 + h * (0.5 + j * 0.25), -y + (r() - 0.5) * w * 0.8), q, sv);
      crowns[ci].setMatrixAt(cnt[ci]++, m4);
    }
  });
  for (const [i, c] of crowns.entries()) { c.count = cnt[i]; c.castShadow = true; scene.add(c); }
  trunk.castShadow = true; scene.add(trunk);
}

export const VIEWS_COMPLEX = {
  c_aerial_sw: { pos: [-110, 125, 70], look: [125, 0, -165], fov: 42 },
  c_aerial_axis: { pos: [-95, 85, -158], look: [140, 0, -158], fov: 48 },
  c_top: { pos: [118, 390, 110], look: [118, 0, -150], fov: 45 },
  c_entrance: { pos: [-28, 1.7, -156.5], look: [60, 3.0, -160], fov: 55 },
  c_central: { pos: [106, 2.2, -158], look: [230, 3.0, -158], fov: 62 },
  c_paddock: { pos: [146, 1.7, -40], look: [128, 2.0, -85], fov: 58 },
  c_staff: { pos: [27, 1.7, -159.5], look: [44, 2.2, -178], fov: 55 },
  c_store: { pos: [72, 1.8, -160.5], look: [50, 3.0, -136], fov: 60 },
};
