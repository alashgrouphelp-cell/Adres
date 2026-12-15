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
export async function init(width, height) {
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
  scene.fog = new THREE.Fog(0xcfdeea, 250, 2200);
  const sun = new THREE.Vector3().setFromSphericalCoords(1, THREE.MathUtils.degToRad(48), THREE.MathUtils.degToRad(-125));

  const dl = new THREE.DirectionalLight(0xfff1dc, 3.2);
  dl.position.copy(sun).multiplyScalar(150).add(new THREE.Vector3(58, 0, 7.5));
  dl.target.position.set(58, 0, 7.5);
  dl.castShadow = true;
  dl.shadow.mapSize.set(8192, 8192);
  const sc = dl.shadow.camera; sc.left = -80; sc.right = 80; sc.top = 80; sc.bottom = -80; sc.near = 1; sc.far = 400;
  dl.shadow.bias = -0.0004; dl.shadow.normalBias = 0.03;
  scene.add(dl, dl.target);
  const hemi = new THREE.HemisphereLight(0xcfe3ff, 0x6c6a4f, 0.6);
  scene.add(hemi);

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
  const v = VIEWS[name];
  const { renderer, scene } = ctx;
  const size = renderer.getSize(new THREE.Vector2());
  const cam = new THREE.PerspectiveCamera(v.fov, size.x / size.y, 0.1, 5000);
  cam.position.set(...v.pos); cam.lookAt(...v.look);
  ctx.lamps.forEach((l) => (l.intensity = v.inside ? 45 : 0));
  ctx.hemi.intensity = v.inside ? 0.8 : 0.6;
  renderer.toneMappingExposure = v.inside ? 0.95 : 0.9;
  renderer.render(scene, cam);
  return renderer.domElement.toDataURL("image/png");
}
