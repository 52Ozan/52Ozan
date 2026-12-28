// Araban seninle konuşuyor — 4 araba sorunu, 4 çözüm (cizgi-short kiti ile)
import * as THREE from "three";
import { INK, shade } from "./engine/cast.js";
import { ctex } from "./engine/paint.js";
import { rb, wheel, makeCar, makeCockpit, makeClamp, road, canvasTex } from "./car.js";
export const meta = { fps: 30, tail: 2.4, capStyle: { y: 0.765, size: 92 } };

const CX = 300, GX = -200, MX = 800; // köy yolu, tamirhane, yakın çekim standı
const KEMAL = { skin: "#f6dcc0", shirt: "#f2963d", pants: "#35506b", hair: "short", hairCol: "#4a2f20", seed: 12 };
let R = {}, Z = {}, SH = null;
const F = (px, w = 900) => `${w} ${px}px CizgiFont, Nunito, sans-serif`;

// çekim başlangıçları: [kelime no, ad, kare kayması]
const PLAN = [[0, "hook"], [3, "music"], [7, "key"], [12, "dead"], [16, "jump"], [19, "clamps"], [28, "temp"], [31, "pull"], [35, "wait"], [40, "cap"], [44, "geyser"],
  [47, "squeal"], [53, "pads"], [56, "disc"], [62, "bill"], [65, "drive100"], [67, "wobble"], [70, "balancer"], [78, "smooth"], [80, "list"], [88, "nostart"], [92, "stare"], [93, "fuel"], [95, "push", 9]];

export function build(E) {
  const { S, T } = E;
  const zone = (name, pos, rot, fn) => { const old = new Set(E.scene.children), r = fn(), g = new THREE.Group(); for (const c of [...E.scene.children]) if (!old.has(c)) g.add(c); g.position.set(...pos); g.rotation.y = rot; E.scene.add(g); Z[name] = g; return r; };
  // ---- kasaba sokağı (yol z boyunca) ----
  zone("town", [0, 0, -18], Math.PI / 2, () => { S.row(-34, 46, -11.2, { seed: 4 }); S.row(-34, 46, 11.2, { seed: 9, rot: Math.PI }); const sw = E.mat("#ffffff", { map: (() => { const t = T.stone("#d8ccb4").clone(); t.needsUpdate = true; t.repeat.set(40, 1); return t; })() }); for (const s of [-1, 1]) E.box(120, 0.18, 2.6, sw, [0, 0, s * 6.1]); });
  zone("town2", [0, 0, 0], 0, () => { E.ground(T.grass("#86b860"), 260, 0.2, [0, -0.03, 0]); road(E, 120, 9.6, -20); for (const z of [-22, -12, -3, 7]) { S.lamp(-5.4, z); S.tree(5.9, z + 4, { s: 0.75 }); } S.hills({ z: -85 }); S.clouds({ n: 6, y: 34, z: -110 }); for (let i = 0; i < 6; i++) E.box(0.7, 0.012, 3, "#fff6dc", [-3.6 + i * 1.44, 0.012, 5.4]); });
  // ---- köy yolu ----
  zone("country", [CX, 0, 0], 0, () => {
    E.ground(T.grass("#8cc063"), 420, 0.2, [0, -0.03, 0]); road(E, 380, 9.6, -20); for (const s of [-1, 1]) { const t = T.dirt("#d9bd8c").clone(); t.needsUpdate = true; t.repeat.set(1, 90); const m = E.plane(3, 380, E.mat("#ffffff", { map: t }), [s * 6.3, 0.004, -20], { rot: [-Math.PI / 2, 0, 0] }); m.castShadow = false; }
    S.hills({ z: -120, n: 9 }); S.hills({ z: -150, n: 6, seed: 11, col: "#6f9f6f" }); S.mountains({ z: -210 }); S.clouds({ n: 8, y: 36, z: -130 });
    for (let i = 0; i < 26; i++) { const z = 60 - i * 9; S.tree(-11 - ((i * 7) % 5), z, { s: 1 + ((i * 3) % 4) * 0.12, type: i % 4 === 1 ? "cypress" : "round" }); S.tree(11 + ((i * 5) % 6), z - 4, { s: 1 + ((i * 5) % 4) * 0.12, type: i % 5 === 2 ? "pine" : "round" }); for (const s of [-1, 1]) { E.box(0.14, 0.8, 0.14, "#ffffff", [s * 8.3, 0, z]); E.box(0.15, 0.16, 0.15, "#e0393e", [s * 8.3, 0.56, z]); } }
    R.gas = E.group(null, [0, 0, 0]); for (const q of [-0.7, 0.7]) E.cyl(0.06, 0.06, 2, "#8d97a6", [q, 0, 0], { parent: R.gas, seg: 8 }); rb(E, 2.5, 1.06, 0.1, 0.1, "#ffffff", [0, 1.9, 0], { parent: R.gas, b: 0.03 }); E.label(T.sign("BENZİNLİK", { bg: "#2f6fb5", fg: "#ffffff", border: "#ffffff", sub: "12 km →", subSize: 105, size: 165 }), 2.36, 0.93, [0, 2.43, 0.07], { parent: R.gas });
  });
  // ---- tamirhane ----
  zone("garage", [GX, 0, 0], 0, () => {
    S.room({ w: 13, d: 9, h: 5.2, wall: T.wallpaper("#7fb0b8", "#74a5ad"), floor: T.tiles("#d8d4c8", "#b9b4a6", 8), floorRep: 0.22, window: true, door: false });
    E.label(T.sign("OTO TAMİR", { bg: "#d8323a", fg: "#ffffff", border: "#ffffff" }), 3.4, 1.27, [-0.4, 4.1, -4.45]);
    E.box(3, 1.7, 0.08, "#c79a5b", [-3.6, 1.5, -4.42]); for (let i = 0; i < 5; i++) { E.box(0.09, 0.8, 0.05, ["#c23b3b", "#8d97a6", "#2f6fb5", "#8d97a6", "#e8a33c"][i], [-4.7 + i * 0.55, 1.95, -4.35]); E.box(0.24, 0.16, 0.06, "#8d97a6", [-4.7 + i * 0.55, 2.7, -4.35]); }
    for (const [x, n] of [[4.6, 4], [5.7, 3], [-5.6, 3]]) for (let k = 0; k < n; k++) { E.cyl(0.5, 0.5, 0.3, "#2a2c34", [x, k * 0.31, -3.6], { seg: 28 }); if (k === n - 1) E.cyl(0.28, 0.28, 0.02, "#6b7282", [x, n * 0.31, -3.6]); }
    S.hangLamp(-2.4, 5.2, -1.4, { col: "#e8a33c", i: 5 }); S.hangLamp(2.6, 5.2, -1.4, { col: "#e8a33c", i: 5 });
    rb(E, 1.7, 1.0, 0.7, 0.08, "#d8323a", [2.7, 0, -3.9]); for (let i = 0; i < 3; i++) E.box(1.4, 0.05, 0.04, "#e6e9ef", [2.7, 0.24 + i * 0.27, -3.53]);
    // balans makinesi
    const b = (R.bal = E.group(null, [0.25, 0, -1.0], 0.95)); rb(E, 1.0, 1.15, 0.9, 0.12, "#2f6fb5", [0.65, 0, 0], { parent: b }); rb(E, 1.1, 0.1, 1.0, 0.1, "#e6e9ef", [0.65, 1.15, 0], { parent: b, b: 0.03 }); E.box(0.1, 0.75, 0.1, "#59606e", [0.95, 1.2, -0.25], { parent: b });
    E.cyl(0.07, 0.07, 0.9, "#c9cfda", [0.05, 1.05, 0], { parent: b, center: true, rot: [0, 0, Math.PI / 2] });
    R.scr = canvasTex(640, 420); const sg = E.group(b, [0.95, 1.72, -0.2], -1.05); rb(E, 1.12, 0.76, 0.12, 0.08, "#2b2633", [0, 0, 0], { parent: sg, b: 0.03 }); const sm = E.plane(1.0, 0.64, new THREE.MeshBasicMaterial({ map: R.scr.t }), [0, 0.38, 0.07], { parent: sg, noink: true, noShadow: true }); sm.receiveShadow = false;
    R.bw = wheel(E, 0.72, 0.42, b, [-0.42, 1.05, 0]); R.heavy = E.box(0.44, 0.17, 0.2, new THREE.MeshToonMaterial({ color: "#ff4a3a", gradientMap: E.mat("#fff").gradientMap, emissive: new THREE.Color("#ff2a1a"), emissiveIntensity: 0.7 }), [0, 0.72, 0], { parent: R.bw.userData.spin, center: true });
    R.clip = E.group(R.bw.userData.spin); rb(E, 0.1, 0.12, 0.26, 0.03, "#ffd34d", [0.26, -0.5, 0], { parent: R.clip, center: true, b: 0.02 }); rb(E, 0.1, 0.12, 0.26, 0.03, "#ffd34d", [-0.26, -0.5, 0], { parent: R.clip, center: true, b: 0.02 });
    // fren diski standı
    const d = (R.disc = E.group(null, [0, 0, 0.2])); E.cyl(0.16, 0.24, 1.0, "#59606e", [0, 0, -0.25], { parent: d }); E.box(0.9, 0.08, 0.6, "#59606e", [0, 0, -0.25], { parent: d });
    R.spin = E.group(d, [0, 1.5, 0]); const dt = (bad) => ctex("disk" + bad, 1024, 1024, (g, r, w, h) => { g.fillStyle = bad ? "#b98a7a" : "#c3cad6"; g.fillRect(0, 0, w, h); for (let i = 0; i < 26; i++) { g.beginPath(); g.arc(w / 2, h / 2, 250 + i * 10, 0, 7); g.lineWidth = bad ? 2 + r() * 7 : 2; g.strokeStyle = bad ? (r() < 0.4 ? "#7a2a22" : "#8f5f52") : "#aab2c0"; g.stroke(); } for (let i = 0; i < 24; i++) { const a = (i / 24) * 6.283, q = i % 2 ? 330 : 430; g.beginPath(); g.arc(w / 2 + Math.cos(a) * q, h / 2 + Math.sin(a) * q, 15, 0, 7); g.fillStyle = "#4a5064"; g.fill(); } if (bad) { g.strokeStyle = "#3a0f0c"; g.lineWidth = 12; for (const a of [0.4, 2.3, 4.4]) { g.beginPath(); for (let k = 0; k < 7; k++) g.lineTo(w / 2 + Math.cos(a + (k % 2) * 0.07) * (260 + k * 36), h / 2 + Math.sin(a + (k % 2) * 0.07) * (260 + k * 36)); g.stroke(); } } });
    const rim = E.mat("#8d97a6"); R.dG = E.cyl(0.95, 0.95, 0.09, [rim, E.mat("#ffffff", { map: dt(false) }), rim], [0, 0, 0], { parent: R.spin, center: true, rot: [Math.PI / 2, 0, 0], seg: 56 }); R.dB = E.cyl(0.95, 0.95, 0.09, [rim, E.mat("#ffffff", { map: dt(true) }), rim], [0, 0, 0], { parent: R.spin, center: true, rot: [Math.PI / 2, 0, 0], seg: 56 });
    E.cyl(0.4, 0.44, 0.2, "#59606e", [0, 0, 0.08], { parent: R.spin, center: true, rot: [Math.PI / 2, 0, 0], seg: 36 }); for (let i = 0; i < 5; i++) { const a = (i / 5) * 6.283; E.cyl(0.05, 0.05, 0.14, "#e6e9ef", [Math.cos(a) * 0.26, Math.sin(a) * 0.26, 0.2], { parent: R.spin, center: true, rot: [Math.PI / 2, 0, 0], seg: 6 }); }
    const cal = E.group(d, [0.72, 1.5, 0.08]); rb(E, 0.36, 0.95, 0.36, 0.14, "#d8323a", [0.12, -0.475, 0], { parent: cal, b: 0.06 }); for (const y of [-0.24, 0.24]) E.cyl(0.09, 0.09, 0.06, "#e6e9ef", [0.12, y, 0.2], { parent: cal, center: true, rot: [Math.PI / 2, 0, 0], seg: 20 });
    R.pad = E.group(d, [0.72, 1.5, 0.5]); rb(E, 0.3, 0.78, 0.07, 0.06, "#59606e", [0, -0.39, 0.06], { parent: R.pad, b: 0.02 }); rb(E, 0.26, 0.7, 0.12, 0.05, "#3fbf6a", [0, -0.35, -0.04], { parent: R.pad, b: 0.02 });
    // fatura
    R.bill = E.group(null, [0, 0, 0]); const bt = ctex("fatura", 512, 1536, (g, r, w, h) => { g.fillStyle = "#fffdf4"; g.fillRect(0, 0, w, h); g.fillStyle = INK; g.textAlign = "center"; g.font = F(92); g.fillText("FATURA", w / 2, 120); g.fillRect(40, 150, w - 80, 8); g.textAlign = "left"; g.font = F(54, 800); ["Balata", "Disk", "Kaliper", "İşçilik", "Yine disk", "Çay", "Moral"].forEach((s, i) => { g.fillStyle = INK; g.fillText(s, 46, 250 + i * 118); g.fillStyle = "#d8323a"; g.textAlign = "right"; g.fillText("₺".repeat(1 + Math.min(4, i % 5)), w - 46, 250 + i * 118); g.textAlign = "left"; }); g.fillStyle = "#d8323a"; g.fillRect(40, 1090, w - 80, 8); g.textAlign = "center"; g.font = F(78); g.fillText("TOPLAM", w / 2, 1200); g.font = F(150); g.fillText("ÇOK!", w / 2, 1370); }, { clamp: true });
    R.billM = E.plane(0.95, 2.85, E.mat("#ffffff", { map: bt, side: THREE.DoubleSide }), [0, -1.425, 0], { parent: R.bill });
  });
  // ---- yakın çekim standı ----
  const rays = (a, b) => ctex("rays" + a, 1024, 1024, (g, r, w) => { g.fillStyle = a; g.fillRect(0, 0, w, w); g.fillStyle = b; for (let i = 0; i < 24; i++) { const q = (i / 24) * 6.283; g.beginPath(); g.moveTo(512, 512); g.lineTo(512 + 1100 * Math.cos(q), 512 + 1100 * Math.sin(q)); g.lineTo(512 + 1100 * Math.cos(q + 0.13), 512 + 1100 * Math.sin(q + 0.13)); g.fill(); } });
  zone("bat", [MX, 0, 0], 0, () => {
    E.plane(34, 34, E.flat("#ffffff", { map: rays("#5a7fc4", "#4f74ba"), fog: false }), [0.4, 1, -6], { noink: true, noShadow: true });
    rb(E, 9, 0.3, 4, 0.1, "#4a5064", [0.6, -0.3, -0.4]); rb(E, 2.1, 0.12, 1.3, 0.05, "#2b2633", [0, 0, 0]);
    rb(E, 1.9, 1.0, 1.1, 0.1, "#2f3a5c", [0, 0.12, 0]); rb(E, 1.96, 0.22, 1.16, 0.08, "#e8a33c", [0, 1.1, 0], { b: 0.04 });
    E.label(T.sign("AKÜ", { bg: "#ffffff", size: 260 }), 1.1, 0.42, [0, 0.6, 0.57]);
    for (const [x, c, s] of [[-0.6, "#e0393e", "+"], [0.6, "#2b2f3a", "−"]]) { E.cyl(0.17, 0.19, 0.08, c, [x, 1.32, 0]); E.cyl(0.1, 0.12, 0.26, "#c9cfda", [x, 1.38, 0]); E.label(T.sign(s, { bg: c, fg: "#ffffff", border: null, w: 256, h: 256, size: 240 }), 0.3, 0.3, [x, 1.0, 0.6]); }
    // çıplak metal: motor braketi
    const m = E.group(null, [2.15, 0, 0]), mt = E.mat("#aab4c4", { map: T.metal("#aab4c4") }); rb(E, 1.0, 0.7, 1.1, 0.08, mt, [0, 0, 0], { parent: m }); rb(E, 0.24, 0.62, 0.5, 0.05, "#c9d2e0", [0, 0.68, 0], { parent: m }); for (const x of [-0.34, 0.34]) E.cyl(0.1, 0.1, 0.08, "#e6e9ef", [x, 0.7, 0.3], { parent: m, seg: 6 });
    E.label(T.sign("ÇIPLAK METAL", { bg: "#3f8a4a", fg: "#ffffff", border: "#ffffff" }), 0.96, 0.36, [2.15, 0.36, 0.57]);
    R.red = makeClamp(E, "#e0393e", -1); R.blk = makeClamp(E, "#3a3d4a", 1);
  });
  zone("pads", [MX + 60, 0, 0], 0, () => {
    E.plane(34, 34, E.flat("#ffffff", { map: rays("#ffcf4a", "#ffb93f"), fog: false }), [0, 1, -6], { noink: true, noShadow: true }); rb(E, 9, 0.3, 3.4, 0.1, "#8a5a7a", [0, -0.3, -0.2]);
    for (const [x, t, n, c] of [[-0.72, 0.52, "YENİ", "#3f8a4a"], [0.72, 0.07, "SENİNKİ", "#d8323a"]]) { const g = E.group(null, [x, 0.62, 0], x < 0 ? 0.12 : 0.1); rb(E, 1.22, 0.62, 1.2, 0.08, "#6b4a72", [x, 0, 0]); rb(E, 0.13, 1.35, 0.95, 0.05, "#59606e", [-0.3, 0, 0], { parent: g, b: 0.03 }); rb(E, t, 1.15, 0.82, 0.06, "#b0744a", [-0.3 + 0.065 + t / 2, 0.1, 0], { parent: g, b: 0.02 }); E.label(T.sign(n, { bg: c, fg: "#ffffff", border: "#ffffff", h: 340, size: 190 }), 1.1, 0.37, [x, 0.3, 0.61]); }
  });
  // ---- arabalar + kokpit ----
  R.car = makeCar(E, "#e2483d", "99 AH 99"); R.car2 = makeCar(E, "#3f8fd6", "99 OH 99"); R.pit = makeCockpit(E, "#e2483d", KEMAL);
  // takviye kabloları (iki araba arası)
  R.cab = E.group(null, [0, 0, 0]); for (const [c, dz, dx, h] of [["#e0393e", 0, 0, 2.35], ["#2b2f3a", 0.22, 0.22, 2.1]]) { const q = new THREE.CatmullRomCurve3([[-0.95 + dx, 1.18, 1.3 + dz], [-0.7 + dx, 1.7, 1.45 + dz], [0.2 + dx, h, 1.5 + dz], [1.2 + dx, 1.8, 1.45 + dz], [1.8 + dx, 1.18, 1.3 + dz]].map((v) => new THREE.Vector3(...v))); E.add(new THREE.Mesh(new THREE.TubeGeometry(q, 48, 0.05, 8), E.mat(c)), R.cab); }
  // uyarı üçgeni
  R.tri = E.group(null, [CX, 0, 0]); { const s = new THREE.Shape(); s.moveTo(-0.5, 0); s.lineTo(0.5, 0); s.lineTo(0, 0.86); const h = new THREE.Path(); h.moveTo(-0.27, 0.14); h.lineTo(0, 0.6); h.lineTo(0.27, 0.14); s.holes.push(h); E.add(new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 0.06, bevelEnabled: false }), E.mat("#e8323a", { emissive: "#c01818", glow: 0.5 })), R.tri); }
  R.crate = S.crate(0, 0, 0.75, 0.3);
  // gayzer
  R.gey = E.group(null); R.geyC = E.cyl(0.18, 0.13, 1, E.flat("#e4f5ff"), [0, 0, 0], { parent: R.gey, seg: 14 }); R.drops = []; for (let i = 0; i < 26; i++) R.drops.push(E.sphere(0.13 + (i % 4) * 0.045, E.flat(i % 3 ? "#aee0ff" : "#ffffff"), [0, 0, 0], { parent: R.gey, seg: 12 }));
  // özel sprite havuzu
  R.sp = {}; const mk = (n, w, h) => { const c = canvasTex(w, h); const m = new THREE.Mesh(new THREE.PlaneGeometry(w / Math.max(w, h), h / Math.max(w, h)), new THREE.MeshBasicMaterial({ map: c.t, alphaTest: 0.4, side: THREE.DoubleSide, fog: false })); m.userData.card = true; m.visible = false; E.scene.add(m); R.sp[n] = { m, c }; };
  for (let i = 0; i < 6; i++) mk("note" + i, 256, 256); mk("bat", 512, 320); mk("clock", 640, 640); for (let i = 0; i < 3; i++) mk("bub" + i, 640, 420);
  // ---- karakterler ----
  E.actor("kemal", KEMAL);
  E.actor("usta", { skin: "#e9c3a0", shirt: "#2f5fa8", pants: "#274d88", hat: "cap", hatCol: "#d8323a", moustache: "#2a1d16", buttons: "#e8c45a", build: "stout", seed: 31 });
  E.actor("teyze", { skin: "#f6dcc0", shirt: "#b04a7a", dress: "#7b5ac9", hair: "bun", hairCol: "#9a9aa6", glasses: true, seed: 41 });
  E.actor("dede", { skin: "#e9c3a0", shirt: "#5d7a3a", jacket: "#5a4a3a", hat: "fedora", hatCol: "#4a4038", moustache: "#c9c9cf", seed: 51 });
  E.actor("cocuk", { skin: "#c98f66", shirt: "#3fb0a8", hair: "spiky", hairCol: "#2a1d16", build: "kid", seed: 61 });
}

// ---------------- 2D çizimler ----------------
const DRAW = {
  note: (g, W, H, o) => { g.lineJoin = "round"; const p = () => { g.beginPath(); g.ellipse(80, 200, 40, 30, -0.35, 0, 7); g.rect(106, 50, 16, 146); if (o.d) { g.ellipse(190, 180, 40, 30, -0.35, 0, 7); g.rect(216, 34, 16, 144); } if (o.d) { g.moveTo(106, 50); g.lineTo(232, 30); g.lineTo(232, 68); g.lineTo(106, 88); } else { g.moveTo(120, 50); g.quadraticCurveTo(190, 80, 170, 150); g.quadraticCurveTo(170, 105, 120, 96); } }; p(); g.strokeStyle = INK; g.lineWidth = 20; g.stroke(); p(); g.fillStyle = o.c; g.fill(); },
  bat: (g, W, H, o) => { g.lineJoin = "round"; g.strokeStyle = INK; g.lineWidth = 18; g.fillStyle = "#fff"; g.beginPath(); g.roundRect(30, 60, 400, 200, 26); g.roundRect(430, 120, 48, 80, 10); g.fill(); g.stroke(); g.fillStyle = o.on ? "#e0393e" : "#f3b5b0"; g.beginPath(); g.roundRect(56, 86, 46, 148, 8); g.fill(); g.font = F(120); g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#e0393e"; g.fillText("%0", 262, 166); },
  clock: (g, W, H, o) => { const c = 320; g.beginPath(); g.arc(c, c, 285, 0, 7); g.fillStyle = "#fffdf4"; g.fill(); g.lineWidth = 34; g.strokeStyle = "#e8a33c"; g.stroke(); g.lineWidth = 10; g.strokeStyle = INK; g.beginPath(); g.arc(c, c, 302, 0, 7); g.stroke(); const a = -Math.PI / 2 + o.k * Math.PI; g.beginPath(); g.moveTo(c, c); g.arc(c, c, 235, -Math.PI / 2, a); g.closePath(); g.fillStyle = "#ffcf4a"; g.fill(); for (let i = 0; i < 12; i++) { const q = (i / 12) * 6.283; g.lineWidth = i % 3 ? 10 : 18; g.beginPath(); g.moveTo(c + Math.cos(q) * 215, c + Math.sin(q) * 215); g.lineTo(c + Math.cos(q) * 250, c + Math.sin(q) * 250); g.stroke(); } g.lineCap = "round"; g.lineWidth = 22; g.beginPath(); g.moveTo(c, c); g.lineTo(c + Math.cos(a) * 200, c + Math.sin(a) * 200); g.stroke(); g.fillStyle = INK; g.beginPath(); g.arc(c, c, 24, 0, 7); g.fill(); g.font = F(150); g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(Math.round(o.k * 30), c - 112, c - 12); g.font = F(62); g.fillText("dk", c - 112, c + 82); },
  bub: (g, W, H, o) => { const n = 16; g.beginPath(); for (let i = 0; i < n * 2; i++) { const a = (i / (n * 2)) * 6.283 + 0.1, k = i % 2 ? 0.76 : 1; g.lineTo(W / 2 + Math.cos(a) * (W / 2 - 14) * k, H / 2 + Math.sin(a) * (H / 2 - 14) * k); } g.closePath(); g.fillStyle = o.bg || "#fff"; g.fill(); g.lineWidth = 14; g.lineJoin = "round"; g.strokeStyle = INK; g.stroke(); let px = 130; g.font = F(px); while (g.measureText(o.s).width > W * 0.64) g.font = F((px -= 4)); g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = o.fg || INK; g.fillText(o.s, W / 2, H / 2 + 6); },
};
const rr = (g, x, y, w, h, r, fill, st, lw) => { g.beginPath(); g.roundRect(x, y, w, h, r); if (fill) { g.fillStyle = fill; g.fill(); } if (st) { g.lineWidth = lw; g.strokeStyle = st; g.stroke(); } };
const tick = (g, x, y, s) => { g.lineCap = g.lineJoin = "round"; g.lineWidth = s * 0.26; g.strokeStyle = "#fff"; g.beginPath(); g.moveTo(x - s * 0.42, y + s * 0.02); g.lineTo(x - s * 0.1, y + s * 0.36); g.lineTo(x + s * 0.46, y - s * 0.34); g.stroke(); };
const fit = (g, s, px, max, w = 900) => { g.font = F(px, w); while (g.measureText(s).width > max) g.font = F(--px, w); };
/** üstte sorun kartı, çözüm gelince altına yeşil kart */
const banner = (n, title, sol, a, b) => (g, w, h, s) => {
  g.save(); g.scale(w / 1080, w / 1080); const y = 236 - (1 - a) * 420; g.textBaseline = "middle"; g.textAlign = "left";
  rr(g, 120, y, 840, 132, 40, "#1d1622", "#ffffff", 7); g.beginPath(); g.arc(192, y + 66, 46, 0, 7); g.fillStyle = "#ffcf4a"; g.fill(); g.fillStyle = INK; g.font = F(68); g.textAlign = "center"; g.fillText(n, 192, y + 71); g.textAlign = "left"; g.fillStyle = "#fff"; fit(g, title, 66, 670); g.fillText(title, 262, y + 70);
  if (b > 0) { g.save(); g.translate(540, y + 208); g.scale(b, b); rr(g, -390, -54, 780, 108, 36, "#2f9e55", "#ffffff", 7); tick(g, -330, 0, 58); g.fillStyle = "#fff"; fit(g, sol, 56, 620); g.fillText(sol, -276, 4); g.restore(); }
  g.restore();
};

export function frame(f, E) {
  const X = E.X, W = (n) => Math.round(E.words[Math.min(n, E.words.length - 1)].s * 30); // E.W motorda genişlikle çakışıyor
  if (!SH || SH.n !== E.words.length || SH.l !== E.words.at(-1).e) { SH = PLAN.map(([w, name, d = -2]) => ({ name, f0: w ? W(w) + d : 0 })); SH.forEach((s, i) => (s.f1 = SH[i + 1] ? SH[i + 1].f0 : 1e5)); SH.n = E.words.length; SH.l = E.words.at(-1).e; }
  const end = Math.ceil((E.words.at(-1).e + meta.tail) * 30); let i = 0; while (i < SH.length - 1 && f >= SH[i + 1].f0) i++;
  const { name, f0 } = SH[i], f1 = Math.min(SH[i].f1, end), t = f - f0, n = f1 - f0, p = t / Math.max(1, n - 1);
  const A = [], FX = [], st = (seed, o = {}) => ({ blink: E.blink(f, seed), ...E.idle(f, seed), ...o });
  const pop = (a, d = 8) => X.back(X.span(f, a, a + d)), after = (a) => f >= a, jit = (k, s = 0) => k * Math.sin(f * 2.3 + s);
  const { car, car2, pit } = R; let cam, light = "day", dof = { focus: 6, amount: 0 }, flash = 0, overlay = null, focusPt = null;
  const ck = (a, b) => (cam = E.camAt(f, [{ f: f0, ...a }, { f: f1, ...b }], { ease: (v) => X.smooth(v) * 0.35 + v * 0.65, creep: 0.05 }));
  const shk = (a, amp, dur) => { const s = E.shake(f, a, amp, dur); cam.pos = cam.pos.map((v, k) => v + s[k]); };
  // varsayılanlar
  for (const k in Z) Z[k].visible = false; const show = (...z) => z.forEach((k) => (Z[k].visible = true));
  car.g.visible = car2.g.visible = pit.g.visible = R.cab.visible = R.tri.visible = R.crate.visible = R.gey.visible = R.disc.visible = R.bal.visible = R.bill.visible = R.gas.visible = false; for (const k in R.sp) R.sp[k].m.visible = false; R.red.g.visible = R.blk.g.visible = false;
  const spr = (nm, kind, pos, size, o, rot = 0) => { if (size <= 0.01) return; const q = R.sp[nm], k = JSON.stringify(o); if (q.k !== k) { q.k = k; q.c.g.clearRect(0, 0, q.c.w, q.c.h); q.c.g.save(); DRAW[kind](q.c.g, q.c.w, q.c.h, o); q.c.g.restore(); q.c.t.needsUpdate = true; } q.m.visible = true; q.m.position.set(...pos); q.m.scale.setScalar(size); q.m.userData.face = rot; };
  const steam = (x, y, z, k = 1, m = 3) => { for (let j = 0; j < m; j++) { const u = (t / 26 + j / m) % 1; FX.push({ kind: "puff", pos: [x + Math.sin(j * 2 + u * 3) * 0.25, y + u * 1.5 * k, z], size: (0.45 + u * 0.75) * k * (1 - X.span(u, 0.82, 1)), t: 0.04 + u * 0.22 }); } };
  const drive = (s, o = {}) => A.push({ id: "kemal", pos: car.seat(), blob: false, st: st(2, s), ...o });
  const P1 = (b) => banner(1, "Tık tık sesi", "Takviye kablosu", pop(W(7) - 2, 10), b), P2 = (b) => banner(2, "Hararet", "Dur, en az 30 dk bekle", pop(W(28) - 2, 10), b), P3 = (b) => banner(3, "Fren gıcırtısı", "Balatayı değiştir", pop(W(47) - 2, 10), b), P4 = (b) => banner(4, "Direksiyon titremesi", "Balans ayarı", pop(W(65) - 2, 10), b);
  const bl = E.blink(f, 3) > 0.5;

  switch (name) {
    case "hook": {
      show("town", "town2"); car.pose({ pos: [0, 0, 0], sy: 0.02 * Math.sin(f / 3), roll: 0.012 * Math.sin(f / 4), face: { eyes: "sad", mouth: "wave", talk: E.talk(f, 0, W(3) - 4), look: 0.15 * Math.sin(f / 14), sweat: true } });
      drive({ face: "smug", arms: [[22, 74], [22, 74]], look: 0.9 });
      ck({ pos: [0.9, 1.6, 8.6], look: [0.05, 1.35, 0.8], fov: 46 }, { pos: [0.25, 1.45, 7.6], look: [0, 1.38, 0.8], fov: 46 }); dof = { focus: [0, 1.2, 1.9], amount: 7 };
      spr("bub0", "bub", [-0.78, 2.3, 1.5], 0.92 * (f < 4 ? 0.8 + f * 0.05 : 1), { s: "TIK TIK!", bg: "#ffe066" }, 0.14 + jit(0.03)); spr("bub1", "bub", [0.84, 2.52, 1.2], 0.92 * pop(W(1) - 2), { s: "GICIR!", bg: "#ff8a7a" }, -0.13 + jit(0.03, 1)); spr("bub2", "bub", [-0.12, 2.98, 0.9], 0.92 * pop(W(2) - 2), { s: "FOSSS!", bg: "#a8dcff" }, jit(0.03, 2));
      overlay = (g, w) => { g.save(); g.scale(w / 1080, w / 1080); g.textAlign = "center"; g.textBaseline = "middle"; rr(g, 130, 250, 820, 128, 40, "#1d1622", "#ffcf4a", 8); g.fillStyle = "#fff"; fit(g, "4 ARIZA · 4 ÇÖZÜM", 74, 740); g.fillText("4 ARIZA · 4 ÇÖZÜM", 540, 318); g.restore(); };
      break;
    }
    case "music": {
      show("town", "town2"); const b = Math.abs(Math.sin(f / 5)); car.pose({ pos: [0, 0, 0], sy: 0.05 * b, roll: 0.02 * Math.sin(f / 5), face: { eyes: "half", mouth: "flat", look: 0.5, lookY: -0.8 } });
      drive({ face: "laugh", arms: f % 20 < 10 ? [[100, 40], [120, 30]] : [[120, 30], [100, 40]], bob: -16 * b, headTilt: 9 * Math.sin(f / 5) });
      ck({ pos: [2.7, 2.5, 6.9], look: [0.3, 1.35, 0.6], fov: 44 }, { pos: [1.9, 2.3, 5.9], look: [0.3, 1.45, 0.5], fov: 44 }); dof = { focus: [0.4, 1.6, 0], amount: 8 };
      for (let j = 0; j < 6; j++) { const u = (t / 38 + j / 6) % 1, sd = j % 2 ? 1 : -1; spr("note" + j, "note", [0.35 + sd * (0.45 + u * 0.6), 1.75 + u * 1.5, 0.3 - j * 0.08], 0.5 * Math.min(1, u * 5) * (1 - X.span(u, 0.8, 1)), { c: ["#ffcf4a", "#ff7a9a", "#7ad0ff"][j % 3], d: j % 2 }, 0.25 * Math.sin(f / 6 + j)); }
      break;
    }
    case "key": {
      show("town", "town2"); pit.g.visible = true; pit.g.position.set(-1.8, 0, 3); pit.hands.visible = false; const ks = [W(9), W(10), W(11)]; let tw = 0, on = 0; ks.forEach((k, j) => { const u = f - k + 2; if (u >= 0 && u < 9) { tw = X.easeOut(u / 4) * (1 - X.span(u, 5, 9)); on = 1; } spr("bub" + j, "bub", [-1.8 + [0.38, 1.16, 1.2][j], [1.74, 1.68, 1.0][j], 3.4], 0.52 * pop(k - 2, 6), { s: "TIK!", bg: ["#ffe066", "#ffb84a", "#ff8a7a"][j] }, [0.2, -0.18, 0.05][j] + jit(0.03, j)); });
      pit.key.rotation.z = -0.95 * tw - 0.15; pit.st.rotation.z = 0; pit.dash({ temp: 0, fuel: 0.02 + 0.5 * tw, speed: 0, lampB: true, dim: on ? 0.55 + 0.45 * ((f >> 1) % 2) : 0.6 }); pit.mirror({ face: on ? "nervous" : "neutral", look: 0.5 });
      ck({ pos: [-0.95, 2.05, 6.1], look: [-1.15, 1.32, 3.1], fov: 46 }, { pos: [-0.9, 1.85, 5.5], look: [-1.02, 1.3, 3.1], fov: 46 }); dof = { focus: [-0.82, 1.2, 3.3], amount: 6 }; if (on) shk(f - 1, 0.012, 6); overlay = P1(0); focusPt = [-1.8, 1, 3];
      break;
    }
    case "dead": {
      show("town", "town2"); car.pose({ pos: [-0.35, 0, 0], hood: 1.05 * X.back(X.span(t, 2, 14)), face: { eyes: "dead", mouth: "wave" } });
      A.push({ id: "kemal", pos: [1.45, 0, 2.0], st: st(2, { face: after(W(15)) ? "shock" : "think", arms: after(W(15)) ? "up" : "think", look: -0.8 }) });
      spr("bat", "bat", [0.05, 2.72, 1.5], 1.25 * pop(W(14) - 2), { on: f % 16 < 9 }, 0.05 * Math.sin(f / 7)); steam(-0.5, 1.5, 1.4, 0.45, 2);
      ck({ pos: [-0.7, 2.5, 10.6], look: [0.32, 1.3, 0.8], fov: 46 }, { pos: [0.3, 2.35, 9.6], look: [0.35, 1.35, 0.8], fov: 46 }); dof = { focus: [0, 1.4, 1.6], amount: 7 }; overlay = P1(0); break;
    }
    case "jump": {
      show("town", "town2"); car.pose({ pos: [-1.45, 0, 0], hood: 1.05, face: { eyes: "dead", mouth: "wave" } }); const c2 = X.easeOut(X.span(t, -6, 14));
      car2.pose({ pos: [1.45, 0, -5 * (1 - c2)], spin: -9 * (1 - c2), hood: 1.05 * X.back(X.span(t, 8, 20)), face: { eyes: "happy", mouth: "laugh", blink: bl } });
      const k = pop(W(17) - 2, 9); R.cab.visible = k > 0.02; R.cab.scale.set(1, 1, 1); R.cab.position.y = (1 - k) * 2.5; A.push({ id: "kemal", pos: [0, 0, 2.6], scale: 0.9, st: st(2, { face: "determined", arms: "cheer", bob: 0 }) }); if (after(W(17))) FX.push({ kind: "stars", pos: [0, 2.9, 2.2], size: 0.9, t: t / 40 });
      ck({ pos: [0.7, 3.4, 14.2], look: [0, 1.2, 0.8], fov: 46 }, { pos: [0.1, 3.1, 13.2], look: [0, 1.3, 0.8], fov: 46 }); dof = { focus: [0, 1.4, 1.6], amount: 5 }; overlay = P1(pop(W(16))); focusPt = [0, 0, 1]; break;
    }
    case "clamps": {
      show("bat"); const a = W(20), b = W(24), c = W(26), d = W(27); R.red.g.visible = R.blk.g.visible = true;
      const rk = X.easeOut(X.span(f, a - 12, a)); R.red.g.position.set(-0.6 - 0.5 * (1 - rk), 1.62 + 1.5 * (1 - rk), 0); R.red.open(1 - X.span(f, a - 2, a + 2));
      const bp = X.keyed(f, [[W(21) - 4, [1.5, 3.4, 0.3]], [b - 2, [0.6, 1.98, 0]], [b + 12, [0.6, 2.05, 0]], [d, [2.15, 1.28, 0]]]); R.blk.g.position.set(bp[0], bp[1] + (f > b + 12 && f < d ? 0.55 * Math.sin(Math.PI * X.span(f, b + 12, d)) : 0), bp[2]); R.blk.open(1 - X.span(f, d - 2, d + 3));
      if (f >= a) FX.push({ kind: "check", pos: [MX - 1.0, 2.0, 0.5], size: 0.55 * pop(a) }); if (f >= a && f < a + 18) FX.push({ kind: "sparkle", pos: [MX - 0.6, 1.75, 0.4], size: 0.9, t: (f - a) / 30 });
      if (f >= b - 1 && f < c + 2) FX.push({ kind: "cross", pos: [MX + 0.6, 1.72, 0.55], size: 0.72 * pop(b - 1) }); if (f >= d) FX.push({ kind: "check", pos: [MX + 1.42, 1.5, 0.6], size: 0.7 * pop(d) }, { kind: "sparkle", pos: [MX + 2.15, 1.5, 0.5], size: 1.1, t: (f - d) / 30 });
      const cx = X.keyed(f, [[f0, -0.2], [W(21) - 6, -0.1], [b - 6, 0.45], [b + 10, 0.55], [d - 3, 1.6], [f1, 1.7]]); cam = { pos: [MX + cx + 0.2, 2.1, 5.4 - 0.4 * p], look: [MX + cx, 1.02, 0], fov: 46 }; if (f >= a) shk(a, 0.03, 7); if (f >= d) shk(d, 0.05, 8); dof = { focus: [MX + cx, 1.4, 0.3], amount: 5 }; light = "interior"; overlay = P1(1); focusPt = [MX + 0.8, 0, 0]; break;
    }
    case "temp": {
      show("country"); const z = 40 - t * 0.5; pit.g.visible = true; pit.g.position.set(CX - 2.3, 0, z); const k = X.keyed(f, [[f0, 0.45], [W(29), 0.6], [W(30) + 8, 0.97]]), hot = k > 0.8;
      pit.st.rotation.z = 0.05 * Math.sin(f / 6); pit.dash({ temp: k + (hot ? 0.012 * Math.sin(f) : 0), fuel: 0.6, speed: 82, lampT: hot && f % 10 < 6 }); pit.mirror({ face: hot ? "scared" : "happy", look: -0.6, sweat: hot });
      const g0 = CX - 2.3; cam = E.camAt(f, [{ f: f0, pos: [g0 + 0.05, 2.35, z + 2.9], look: [g0, 1.95, z], fov: 48 }, { f: W(30) + 4, pos: [g0 - 0.34, 1.75, z + 1.75], look: [g0 - 0.44, 1.46, z], fov: 44 }], { creep: 0 }); if (hot) shk(W(30) + 2, 0.02, 14);
      if (after(W(29))) steam(g0 + 0.5, 1.5, z - 2.6, 1.3, 3); dof = { focus: [g0 - 0.4, 1.6, z + 0.2], amount: 5 }; overlay = P2(0); focusPt = [g0, 1, z]; break;
    }
    case "pull": {
      show("country"); const k = X.easeOut(X.span(t, 0, W(33) - f0)), off = after(W(33)), z = -13 * (1 - k); const x = CX + X.lerp(-2.3, -5.9, X.smooth(X.span(k, 0.1, 0.9)));
      car.pose({ pos: [x, 0, z], rot: -0.35 * Math.sin(Math.PI * X.span(k, 0.1, 0.95)), spin: z / 0.42, hz: f % 14 < 7, sx: off ? 0 : jit(0.02), sy: off ? 0 : Math.abs(jit(0.03)), face: off ? { eyes: "half", mouth: "wave", blush: true, sweat: true } : { eyes: "shock", mouth: "O", blush: true, sweat: true } });
      drive({ face: "scared", arms: [[22, 74], [22, 74]], sweat: true }); steam(x, 1.5, z + 1.5, 1.35, 5); ck({ pos: [CX - 3.0, 2.3, 10.4], look: [CX - 4.2, 1.2, -2], fov: 46 }, { pos: [CX - 4.8, 2.0, 9.0], look: [CX - 5.8, 1.35, 0], fov: 46 }); dof = { focus: [x, 1.3, z + 1.8], amount: 5 }; overlay = P2(pop(W(31))); focusPt = [x, 0, z]; break;
    }
    case "wait": {
      show("country"); const x = CX - 6.2; car.pose({ pos: [x, 0, -0.6], rot: 0, hz: f % 14 < 7, face: { eyes: after(W(39)) ? "sleep" : "half", mouth: "flat", blush: t < n * 0.5, look: 0.6 } }); steam(x, 1.5, 1.0, 0.8 * (1 - 0.6 * p), 2);
      R.crate.visible = true; R.crate.position.set(CX - 4.35, 0.335, 1.3); A.push({ id: "kemal", pos: [CX - 4.35, 0.33, 1.72], st: st(2, { legs: "sit", face: "smug", arms: [[10, 4], [24, 118]], prop: { kind: "cup", hand: "r", col: "#d8542f" }, look: -0.3 }) }); R.tri.visible = true; R.tri.position.set(CX - 5.75, 0, 3.6);
      spr("clock", "clock", [CX - 5.6, 2.95, 0.2], 1.5 * pop(f0 + 1), { k: Math.round(X.smooth(X.span(f, W(35), W(39))) * 30) / 30 }, 0); ck({ pos: [CX - 4.5, 2.1, 11.4], look: [CX - 5.35, 1.5, 0], fov: 46 }, { pos: [CX - 4.9, 2.0, 10.6], look: [CX - 5.35, 1.55, 0], fov: 46 }); light = ["day", "golden", X.smooth(p) * 0.9]; dof = { focus: [CX - 4.6, 1.3, 1.6], amount: 5 }; overlay = P2(1); focusPt = [CX - 5, 0, 1]; break;
    }
    case "cap": case "geyser": {
      show("country"); const g = name === "geyser", a = W(44) - 2, x = CX - 6.0, u = f - a; car.pose({ pos: [x, 0, 0], hood: 1.1, hot: 1, hz: f % 14 < 7, sy: g ? Math.abs(jit(0.04)) : 0, face: g ? { eyes: "squeeze", mouth: "O", blush: true } : { eyes: "shock", mouth: "grit", wob: Math.sin(f / 2), look: -0.7, lookY: -0.6, sweat: true, blush: true } });
      if (!g) { const s = after(W(40) + 6) ? 1 : 0; A.push({ id: "kemal", pos: [x - 1.62, 0, 1.75], st: st(2, { face: s ? "nervous" : "neutral", arms: [[10, 4], [X.keyed(f, [[f0, 40], [W(43), 78]]), 22]], look: 0.9, lean: -0.4, sweat: s }) }); FX.push({ kind: "cross", pos: [x + 0.55, 2.75, 1.9], size: 1.05 * pop(W(40)) * (1 + 0.05 * Math.sin(f / 2)) }); steam(x - 0.35, 1.3, 1.6, 0.6, 3); }
      else { R.gey.visible = true; const h = 3.1 * X.easeOut(u / 8) * (1 + 0.06 * Math.sin(f * 1.7)); R.gey.position.set(x - 0.35, 1.2, 1.58); R.geyC.scale.set(1.3 + 0.2 * Math.sin(f * 2), Math.max(0.01, h), 1.3 + 0.2 * Math.cos(f * 2)); R.geyC.position.y = h / 2; R.drops.forEach((d, j) => { const q = ((u + j * 3.7) % 26) / 26, an = j * 2.4, v = 0.7 + (j % 5) * 0.28, live = u > (j * 3.7) % 26 * 0.15; d.visible = live; d.position.set(Math.cos(an) * v * q * 1.9, h * 0.95 + 1.6 * q - 5.2 * q * q, Math.sin(an) * v * q * 1.2); });
        FX.push({ kind: "puff", pos: [x - 0.35, 1.2 + h, 1.7], size: 2.1 + 0.2 * Math.sin(f), t: 0.25 + 0.1 * Math.sin(f / 2) }); steam(x - 0.35, 2.2, 1.9, 1.5, 4); const fl = X.easeOut(u / 14); A.push({ id: "kemal", pos: [x - 1.62 + 0.12 * fl, 0.95 * Math.sin(Math.PI * Math.min(1, u / 16)), 1.95 + 0.9 * fl], roll: -0.26 * fl, st: st(2, { face: "shock", arms: "up", blink: 0 }) }); if (u < 8) flash = 0.5 * (1 - u / 8); }
      ck({ pos: [x + 0.4, 2.9, g ? 11.6 : 10.0], look: [x - 0.42, g ? 1.75 : 1.4, 1], fov: 46 }, { pos: [x, 2.75, g ? 12.2 : 9.2], look: [x - 0.42, g ? 1.9 : 1.42, 1], fov: 46 }); if (g) shk(a, 0.14, 26); dof = { focus: [x, 1.3, 2], amount: 5 }; light = "golden"; if (!g) light = ["golden", "dramatic", X.span(f, W(40), W(40) + 6) * 0.45]; overlay = P2(1); focusPt = [x, 0, 1]; break;
    }
    case "squeal": {
      show("town", "town2"); const sp = X.span(t, 0, W(50) - f0 + 6), z = -9 * (1 - X.easeOut(sp)), mv = sp < 1; car.pose({ pos: [0, 0, z], spin: z / 0.42, pitch: mv ? 0.03 : -0.01, sx: mv ? jit(0.015) : 0, face: { eyes: "squeeze", mouth: "grit", wob: Math.sin(f / 1.5) } }); drive({ face: "nervous", arms: [[22, 74], [22, 74]] });
      const ears = [[100, 92], [100, 92]], e2 = after(W(48)); A.push({ id: "dede", pos: [-1.72, 0, 2.7], st: st(5, { face: e2 ? "angry" : "neutral", arms: e2 ? ears : "hang", look: 0.7 }) }, { id: "cocuk", pos: [1.62, 0, 3.6], st: st(6, { face: e2 ? "scared" : "happy", arms: e2 ? ears : "hang", look: -0.7 }) }, { id: "teyze", pos: [2.05, 0, 1.6], st: st(7, { face: e2 ? "shock" : "neutral", arms: e2 ? ears : "hang", look: -0.7 }) });
      spr("bub0", "bub", [-0.95, 2.6, z + 1.9], 1.15 * pop(W(48) - 1), { s: "GICIIIR!", bg: "#ff8a7a" }, 0.15 + jit(0.05)); spr("bub1", "bub", [0.95, 3.05, z + 1.3], 1.0 * pop(W(50) - 1), { s: "CIYYYK!", bg: "#ffe066" }, -0.12 + jit(0.05, 2)); if (mv) for (const s of [-1, 1]) FX.push({ kind: "dust", pos: [s * 1.2, 0.35, z + 1.5], size: 0.9, t: (t / 12) % 1 });
      ck({ pos: [0.5, 2.1, 13.2], look: [0.05, 1.25, 0], fov: 46 }, { pos: [0.1, 1.95, 12.2], look: [0.05, 1.3, 0.5], fov: 46 }); if (e2) shk(W(48), 0.03, 30); dof = { focus: [0, 1.3, 2.4], amount: 5 }; overlay = P3(0); focusPt = [0, 0, 1]; break;
    }
    case "pads": {
      show("pads"); const x = MX + 60, k = pop(W(54) - 2), blink = f % 12 < 8; ck({ pos: [x + 0.1, 2.0, 7.0], look: [x, 1.0, 0], fov: 44 }, { pos: [x + 0.28, 1.9, 6.3], look: [x + 0.06, 1.05, 0], fov: 44 }); light = "interior"; dof = { focus: 6.4, amount: 1 };
      if (after(W(54) - 2)) FX.push({ kind: "exclaim", pos: [x + 1.0, 1.55, 0.4], size: 0.9 * k * (blink ? 1 : 0.88) }); FX.push({ kind: "check", pos: [x - 0.72, 2.3, 0.4], size: 0.55 * pop(f0 + 4) }); overlay = P3(0); focusPt = [x, 0, 0]; break;
    }
    case "disc": {
      show("garage"); R.disc.visible = true; const a = W(57), b = W(60) - 2, bad = after(b); R.dG.visible = !bad; R.dB.visible = bad; R.spin.rotation.z = -f * (bad ? 0.05 : 0.11); const k = X.easeOut(X.span(f, a - 6, a + 6)); R.pad.visible = !bad && f < a + 16; R.pad.position.set(0.72, 1.5, 0.3 + 1.0 * (1 - k)); R.pad.scale.setScalar(bad ? 0.01 : 1);
      A.push({ id: "usta", pos: [GX - 1.05, 0, -0.7], st: st(8, { face: bad ? "shock" : "determined", arms: bad ? "facepalm" : "point", look: 0.8 }) }); if (f >= a + 4 && !bad) FX.push({ kind: "check", pos: [GX + 0.78, 0.8, 0.7], size: 0.62 * pop(a + 4) }); if (bad) { FX.push({ kind: "burst", pos: [GX + 0.62, 2.1, 0.75], size: 1.0 * pop(b, 6), opt: { text: "KRRT!", col: "#ff8a7a", size: 92 } }); for (let j = 0; j < 3; j++) FX.push({ kind: "sparkle", pos: [GX + 0.72 - j * 0.12, 0.95 - j * 0.14, 0.6], size: 0.6, t: f / 20 + j }); }
      ck({ pos: [GX + 0.5, 1.95, 7.0], look: [GX - 0.12, 1.35, 0], fov: 44 }, { pos: [GX + 0.2, 1.8, 6.2], look: [GX - 0.1, 1.38, 0], fov: 44 }); if (bad) shk(b, 0.07, 12); light = bad ? ["interior", "dramatic", 0.5] : "interior"; dof = { focus: [GX, 1.5, 0.3], amount: 5 }; overlay = P3(pop(W(56))); focusPt = [GX, 0, 0]; break;
    }
    case "bill": {
      show("garage"); const k = X.easeOut(X.span(f, f0 + 2, W(64) + 6)); A.push({ id: "usta", pos: [GX - 0.82, 0, -0.6], st: st(8, { face: "smug", arms: [[10, 4], [104, 26]], look: 0.8 }) }, { id: "kemal", pos: [GX + 1.12, 0, -0.2], st: st(2, { face: after(W(64) - 2) ? "shock" : "nervous", arms: after(W(64) - 2) ? "up" : "chin", look: -0.8, sweat: true }) });
      R.bill.visible = true; R.bill.position.set(0.12, 2.27, 0.1); R.billM.scale.y = Math.max(0.05, k); R.billM.position.y = -1.2 * k; R.billM.scale.x = 0.84; R.bill.scale.setScalar(0.84); R.bill.rotation.z = 0.03 * Math.sin(f / 5); if (after(W(63))) FX.push({ kind: "money", pos: [GX + 1.0, 2.9, 0.4], size: 1.5, t: (f - W(63)) / 40 });
      ck({ pos: [GX + 0.2, 1.8, 7.8], look: [GX + 0.12, 1.24, 0], fov: 44 }, { pos: [GX + 0.15, 1.7, 7.1], look: [GX + 0.14, 1.22, 0], fov: 44 }); light = "interior"; dof = { focus: [GX, 1.5, 0], amount: 5 }; overlay = P3(1); focusPt = [GX, 0, 0]; break;
    }
    case "drive100": case "smooth": {
      show("country"); const sm = name === "smooth", z = -70 + (sm ? 40 : 0) + t * 0.85, x = CX - 2.3; car.pose({ pos: [x, 0, z], spin: z / 0.42, sx: sm ? 0 : jit(0.045), sy: sm ? 0.012 * Math.sin(f / 3) : Math.abs(jit(0.05, 1)), roll: sm ? 0 : jit(0.03, 2), face: sm ? { eyes: "happy", mouth: "laugh", blink: bl } : { eyes: "shock", mouth: "grit", wob: Math.sin(f * 1.9) } });
      drive(sm ? { face: "grin", arms: [[22, 74], [22, 74]] } : { face: "scared", arms: [[22 + jit(8), 74], [22 - jit(8), 74]], headTilt: jit(7), sweat: true });
      const c = sm ? [{ pos: [x + 1.6, 1.7, z + 8.8], look: [x, 1.25, z], fov: 46 }, { pos: [x + 0.6, 1.6, z + 8.2], look: [x, 1.3, z], fov: 46 }] : [{ pos: [x - 0.7, 1.5, z + 8.8], look: [x, 1.28, z], fov: 46 }, { pos: [x - 0.2, 1.4, z + 8.0], look: [x, 1.3, z], fov: 46 }]; cam = E.camAt(f, [{ f: f0, ...c[0] }, { f: f1, ...c[1] }], { creep: 0.03 }); if (!sm) shk(f - 1, 0.03, 6); dof = { focus: [x, 1.3, z + 2], amount: 6 }; overlay = P4(sm ? 1 : 0); focusPt = [x, 0, z]; break;
    }
    case "wobble": {
      show("country"); const z = 50 - t * 0.85, x = CX - 2.3; pit.g.visible = true; pit.g.position.set(x, 0, z); pit.hands.visible = true; pit.st.rotation.z = 0.17 * Math.sin(f * 1.9); pit.dash({ temp: 0.45, fuel: 0.5, speed: 100 + 1.5 * Math.sin(f) }); pit.mirror({ face: "scared", headTilt: jit(9), sweat: true, look: 0.4 * Math.sin(f) });
      const c = (d, h) => ({ pos: [x + 0.05, h, z + d], look: [x, 1.5, z], fov: 50 }); cam = E.camAt(f, [{ f: f0, ...c(3.6, 2.35) }, { f: f1, ...c(3.0, 2.2) }], { creep: 0 }); shk(f - 1, 0.035, 6); spr("bub0", "bub", [x - 0.36, 0.9, z + 1.0], 0.52 * pop(W(68) - 2), { s: "ZANGIR", bg: "#ffe066" }, 0.18 + jit(0.06)); spr("bub1", "bub", [x + 0.38, 0.76, z + 1.05], 0.52 * pop(W(69) - 1), { s: "ZUNGUR", bg: "#ff8a7a" }, -0.16 + jit(0.06, 2)); dof = { focus: [x, 1.2, z + 0.5], amount: 5 }; overlay = P4(0); focusPt = [x, 1, z]; break;
    }
    case "balancer": {
      show("garage"); R.bal.visible = true; const c = W(76), d = W(77), fixed = X.smooth(X.span(f, c, d + 4)), wob = 1 - fixed; R.bw.userData.spin.rotation.x = f * 0.33; R.bw.rotation.z = 0.13 * wob * Math.sin(f * 0.9); R.bw.rotation.y = 0.1 * wob * Math.cos(f * 0.9); R.bw.position.y = 1.05 + 0.05 * wob * Math.sin(f * 1.3); R.heavy.visible = after(W(73) - 2) && fixed < 0.5; R.clip.visible = after(c);
      const gr = Math.round(45 * wob), key = "s" + gr; if (R.scr.key !== key) { R.scr.key = key; const g = R.scr.g; g.fillStyle = gr ? "#3a1418" : "#12351f"; g.fillRect(0, 0, 640, 420); g.textAlign = "center"; g.textBaseline = "middle"; g.font = F(210); g.fillStyle = gr ? "#ff6a5a" : "#6fe08a"; g.fillText(gr + " g", 320, 180); g.font = F(66, 800); g.fillText(gr ? "DENGESİZ" : "DENGEDE", 320, 345); R.scr.t.needsUpdate = true; }
      A.push({ id: "usta", pos: [GX - 0.98, 0, -2.0], st: st(8, { face: fixed > 0.5 ? "grin" : after(W(75)) ? "determined" : "think", arms: fixed > 0.5 ? "cheer" : after(W(75)) ? "point" : "chin", look: 0.7 }) }); if (f >= c && f < c + 16) FX.push({ kind: "sparkle", pos: [GX + 0.1, 1.1, -0.1], size: 1.4, t: (f - c) / 25 }); if (after(d)) FX.push({ kind: "check", pos: [GX - 0.35, 2.2, -0.2], size: 0.8 * pop(d) }); if (after(W(73) - 2) && fixed < 0.4) FX.push({ kind: "exclaim", pos: [GX - 0.42, 2.2, -0.2], size: 0.8 * pop(W(73) - 2) });
      ck({ pos: [GX - 0.5, 2.0, 5.9], look: [GX + 0.1, 1.3, -1.3], fov: 46 }, { pos: [GX - 0.1, 1.85, 5.1], look: [GX + 0.12, 1.32, -1.3], fov: 46 }); light = "interior"; dof = { focus: [GX + 0.4, 1.4, -1.1], amount: 5 }; overlay = P4(pop(W(75))); focusPt = [GX, 0, -1]; break;
    }
    case "list": {
      show("town", "town2"); const ks = [80, 82, 84, 86].map(W), c = ks.filter((k) => f >= k + 6).length, hop = ks.reduce((a, k) => a + Math.max(0, Math.sin(Math.PI * X.span(f, k + 5, k + 13))), 0); car.pose({ pos: [-0.35, 0.22 * hop, 0], rot: 0.12 * Math.sin(f / 20), face: { eyes: c > 2 ? "happy" : "open", mouth: c > 1 ? "laugh" : "smile", blink: bl } });
      A.push({ id: "kemal", pos: [1.45, 0, 2.0], st: st(2, { face: c > 2 ? "laugh" : "grin", arms: c > 3 ? "cheer" : [[10, 4], [35, 120]], look: -0.4, bob: -20 * hop }) }); FX.push({ kind: "sparkle", pos: [-0.9, 2.0, 2.2], size: 1.1, t: f / 30 }, { kind: "sparkle", pos: [0.4, 1.0, 2.4], size: 0.9, t: f / 30 + 0.5 });
      ck({ pos: [-0.6, 1.9, 10.6], look: [0.32, 1.7, 0.8], fov: 46 }, { pos: [0.5, 1.8, 9.8], look: [0.34, 1.65, 0.8], fov: 46 }); dof = { focus: [0, 1.2, 1.9], amount: 7 }; light = ["day", "golden", 0.35];
      overlay = (g, w) => { g.save(); g.scale(w / 1080, w / 1080); g.textBaseline = "middle"; ["AKÜ", "MOTOR", "FREN", "LASTİK"].forEach((s, j) => { const a = pop(ks[j] - 2), b = pop(W(81 + 2 * j) - 2); if (a <= 0) return; g.save(); g.translate(324 + (j % 2) * 432, 312 + (j >> 1) * 158); g.scale(a, a); rr(g, -200, -64, 400, 128, 38, b > 0 ? "#2f9e55" : "#1d1622", "#ffffff", 7); g.fillStyle = "#fff"; g.textAlign = "left"; fit(g, s, 62, 235); g.fillText(s, -88, 4); g.lineWidth = 6; rr(g, -174, -34, 68, 68, 14, "rgba(255,255,255,.18)", "#fff", 6); if (b > 0) { g.translate(-140, 0); g.scale(b, b); tick(g, 0, 0, 62); } g.restore(); }); g.restore(); }; break;
    }
    case "nostart": {
      show("town", "town2"); const k = after(W(91)), pu = Math.sin(f * 1.6) > 0.2 && t < n * 0.6; car.pose({ pos: [0, 0, 0], sx: pu ? jit(0.03) : 0, sy: pu ? Math.abs(jit(0.03)) : 0, face: { eyes: "half", mouth: "side", look: k ? 0.8 : 0, lookY: k ? -0.5 : 0 } });
      drive({ face: k ? "angry" : "nervous", arms: k ? "up" : [[22, 74], [22 + jit(12), 74]], headTilt: k ? jit(6) : 0 }); if (k) FX.push({ kind: "anger", pos: [0.98, 2.5, 0], size: 0.55 * pop(W(91)) }); FX.push({ kind: "question", pos: [-0.75, 2.45, 0.6], size: 0.95 * pop(W(89)), rot: 0.1 * Math.sin(f / 5) });
      ck({ pos: [-1.5, 1.9, 8.4], look: [0.05, 1.35, 0.6], fov: 46 }, { pos: [-0.8, 1.8, 7.6], look: [0.05, 1.38, 0.6], fov: 46 }); dof = { focus: [0.2, 1.4, 1], amount: 7 }; light = ["day", "golden", 0.35]; break;
    }
    case "stare": {
      show("town", "town2"); car.pose({ face: { eyes: "half", mouth: "flat", look: 1, lookY: -0.7, blink: t > 12 && t < 16 } }); drive({ face: "think", arms: [[22, 74], [28, 148]], look: -0.5 }); ck({ pos: [0.5, 1.8, 7.6], look: [0.08, 1.35, 0.8], fov: 44 }, { pos: [0.42, 1.7, 6.7], look: [0.1, 1.38, 0.8], fov: 44 }); dof = { focus: [0.2, 1.4, 1.5], amount: 7 }; light = ["golden", "dramatic", 0.3]; break;
    }
    case "fuel": {
      show("town", "town2"); pit.g.visible = true; pit.g.position.set(-1.8, 0, 3); pit.hands.visible = false; pit.st.rotation.z = 0; pit.key.rotation.z = -0.9; pit.dash({ temp: 0.4, fuel: 0.0 + 0.006 * Math.sin(f / 3), speed: 0, lampF: f % 12 < 8 }); pit.mirror({ face: "shock", look: -0.5 });
      ck({ pos: [-1.27, 1.75, 4.95], look: [-1.32, 1.38, 3.1], fov: 40 }, { pos: [-1.27, 1.68, 4.5], look: [-1.3, 1.4, 3.1], fov: 40 }); shk(f0, 0.05, 9); dof = { focus: 1.3, amount: 3 }; focusPt = [-1.8, 1, 3]; light = ["day", "golden", 0.35]; break;
    }
    case "push": {
      show("country"); const rot = 1.02, k = t * 0.02, x = CX - 2.7 + Math.sin(rot) * k, z = -1.2 + Math.cos(rot) * k, dx = Math.sin(rot), dz = Math.cos(rot); car.pose({ pos: [x, 0, z], rot, spin: k / 0.42, sy: 0.012 * Math.sin(f / 4), face: { eyes: "half", mouth: "side", look: 0.55, blink: t > 24 && t < 29 } });
      const bx = x - dx * 2.95, bz = z - dz * 2.95 + 0.75; A.push({ id: "kemal", pos: [bx, 0, bz], roll: 0.24, st: st(2, { legs: "walk", phase: t / 24, face: "sad", arms: [[74, 6], [80, 8]], sweat: true, look: 0.7 }) }); for (let j = 0; j < 2; j++) { const u = (t / 18 + j / 2) % 1; FX.push({ kind: "sweat", pos: [bx - 0.35 - 0.5 * u, 2.15 + 0.5 * Math.sin(u * 3), bz + 0.2], size: 0.26 * (1 - u * 0.5), rot: 0.5 }); }
      R.gas.visible = true; R.gas.position.set(-2.2, 0, -7.5); ck({ pos: [CX - 1.6, 1.6, 12.2], look: [CX - 3.05, 1.2, -1.2], fov: 46 }, { pos: [CX - 0.9, 1.7, 13.0], look: [CX - 2.35, 1.3, -1.2], fov: 46 }); light = "golden"; dof = { focus: [x, 1.2, z + 1.2], amount: 4 }; focusPt = [x, 0, 0]; break;
    }
  }
  const update = () => { for (const k in R.sp) { const m = R.sp[k].m; if (m.visible) { m.lookAt(E.camera.position); m.rotateZ(m.userData.face || 0); } } };
  return { cam, light, dof, actors: A, fx: FX, flash, overlay, focusPt, update };
}
