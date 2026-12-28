// Yüzü olan araba, kokpit, tekerlek ve özel sahne parçaları
import * as THREE from "three";
import { drawChar, INK, shade } from "./engine/cast.js";
import { ctex } from "./engine/paint.js";

const F = (px, w = 900) => `${w} ${px}px CizgiFont, Nunito, sans-serif`;
export const canvasTex = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return { c, g: c.getContext("2d"), t, w, h, key: "" }; };
/** köşesi yuvarlatılmış kutu (y = taban) */
export function rb(E, w, h, d, r, mat, pos = [0, 0, 0], o = {}) {
  const b = Math.min(o.b ?? 0.05, d / 2 - 0.001, h / 2 - 0.001), s = new THREE.Shape(), x = w / 2 - b, y = h / 2 - b, q = Math.min(r, x, y);
  s.moveTo(-x + q, -y); s.lineTo(x - q, -y); s.quadraticCurveTo(x, -y, x, -y + q); s.lineTo(x, y - q); s.quadraticCurveTo(x, y, x - q, y); s.lineTo(-x + q, y); s.quadraticCurveTo(-x, y, -x, y - q); s.lineTo(-x, -y + q); s.quadraticCurveTo(-x, -y, -x + q, -y);
  const geo = new THREE.ExtrudeGeometry(s, { depth: d - 2 * b, bevelEnabled: true, bevelThickness: b, bevelSize: b, bevelSegments: 3, curveSegments: 6 }); geo.translate(0, 0, -(d - 2 * b) / 2);
  const m = new THREE.Mesh(geo, typeof mat === "string" ? E.mat(mat) : mat); m.position.set(pos[0], pos[1] + (o.center ? 0 : h / 2), pos[2]); if (o.rot) m.rotation.set(...o.rot);
  return E.add(m, o.parent);
}
/** tekerlek: x ekseninde döner (g.userData.spin.rotation.x) */
export function wheel(E, r, w, parent, pos = [0, 0, 0]) {
  const g = E.group(parent, pos), s = E.group(g), ax = [0, 0, Math.PI / 2];
  E.cyl(r, r, w, "#2a2c34", [0, 0, 0], { parent: s, center: true, rot: ax, seg: 32 });
  E.cyl(r * 0.64, r * 0.64, w + 0.03 * r / 0.42, "#d5dae3", [0, 0, 0], { parent: s, center: true, rot: ax, seg: 28 });
  for (let i = 0; i < 5; i++) { const a = (i / 5) * Math.PI * 2; E.cyl(r * 0.14, r * 0.14, w + 0.05 * r / 0.42, "#5b616e", [0, Math.cos(a) * r * 0.4, Math.sin(a) * r * 0.4], { parent: s, center: true, rot: ax, seg: 14 }); }
  E.cyl(r * 0.16, r * 0.16, w + 0.09 * r / 0.42, "#f2c23a", [0, 0, 0], { parent: s, center: true, rot: ax, seg: 16 });
  g.userData.spin = s; return g;
}

function drawFace(F0, s, col) {
  const g = F0.g, W = F0.w, H = F0.h; g.clearRect(0, 0, W, H); g.lineJoin = g.lineCap = "round";
  const ex = [W * 0.22, W * 0.78], ey = 218, R = 158;
  const e = s.eyes || "open", lk = s.look || 0, ly = s.lookY || 0;
  ex.forEach((x, i) => {
    const sd = i ? 1 : -1;
    g.save(); g.beginPath(); g.arc(x, ey, R, 0, 7); g.fillStyle = e === "dead" || e === "sleep" ? "#cfd3dc" : "#ffffff"; g.fill();
    g.save(); g.clip();
    if (e === "dead") { g.strokeStyle = INK; g.lineWidth = 26; g.beginPath(); g.moveTo(x - 62, ey - 62); g.lineTo(x + 62, ey + 62); g.moveTo(x + 62, ey - 62); g.lineTo(x - 62, ey + 62); g.stroke(); }
    else if (e === "sleep") { g.fillStyle = shade(col, 0.88); g.fillRect(x - R, ey - R, 2 * R, R * 1.25); g.strokeStyle = INK; g.lineWidth = 16; g.beginPath(); g.moveTo(x - R, ey + R * 0.25); g.lineTo(x + R, ey + R * 0.25); g.stroke(); }
    else if (e === "squeeze") { g.fillStyle = shade(col, 0.94); g.fillRect(x - R, ey - R, 2 * R, 2 * R); g.strokeStyle = INK; g.lineWidth = 24; g.beginPath(); g.moveTo(x - sd * -70, ey - 60); g.lineTo(x - sd * 60, ey); g.lineTo(x - sd * -70, ey + 60); g.stroke(); }
    else {
      const pr = e === "shock" ? 34 : e === "sad" ? 88 : 74, px = x + lk * 62, py = ey + ly * 56 + (e === "sad" ? 8 : 0);
      g.fillStyle = INK; g.beginPath(); g.arc(px, py, pr, 0, 7); g.fill();
      if (e !== "shock") { g.fillStyle = "#fff"; g.beginPath(); g.arc(px - pr * 0.32, py - pr * 0.36, pr * 0.32, 0, 7); g.fill(); g.beginPath(); g.arc(px + pr * 0.32, py + pr * 0.34, pr * 0.15, 0, 7); g.fill(); }
      const lid = s.blink ? 1 : e === "half" ? 0.5 : e === "happy" ? 0.2 : 0, slant = e === "sad" ? 0.42 : e === "angry" ? -0.42 : 0;
      if (lid || slant) {
        const y = ey - R + 2 * R * (lid || (e === "sad" ? 0.2 : 0.3)), dy = slant * R * 0.9 * sd;
        g.fillStyle = shade(col, 0.88); g.beginPath(); g.moveTo(x - R - 5, ey - R - 5); g.lineTo(x + R + 5, ey - R - 5); g.lineTo(x + R + 5, y + dy); g.lineTo(x - R - 5, y - dy); g.fill();
        g.strokeStyle = INK; g.lineWidth = 15; g.beginPath(); g.moveTo(x - R, y - dy); g.lineTo(x + R, y + dy); g.stroke();
      }
      if (e === "happy") { g.fillStyle = shade(col, 0.88); g.beginPath(); g.ellipse(x, ey + R * 1.12, R * 1.1, R * 0.6, 0, 0, 7); g.fill(); g.strokeStyle = INK; g.lineWidth = 12; g.stroke(); }
    }
    g.restore(); g.beginPath(); g.arc(x, ey, R, 0, 7); g.strokeStyle = INK; g.lineWidth = 17; g.stroke(); g.restore();
  });
  if (s.blush) { g.fillStyle = "rgba(255,120,110,.75)"; for (const x of ex) { g.beginPath(); g.ellipse(x + (x < W / 2 ? 95 : -95), 420, 48, 24, 0, 0, 7); g.fill(); } }
  // ağız
  const mx = W / 2, my = 430, m = s.mouth || "smile", tk = s.talk || 0; g.strokeStyle = INK; g.lineWidth = 16;
  const teeth = (w, h, wob = 0) => { g.beginPath(); const n = 12; for (let i = 0; i <= n; i++) g.lineTo(mx - w + (2 * w * i) / n, my - h + (i % 2 ? wob : -wob)); for (let i = n; i >= 0; i--) g.lineTo(mx - w + (2 * w * i) / n, my + h + (i % 2 ? wob : -wob)); g.closePath(); g.fillStyle = "#fff"; g.fill(); g.stroke(); g.lineWidth = 7; g.beginPath(); for (let i = 1; i < 7; i++) { const x = mx - w + (2 * w * i) / 7; g.moveTo(x, my - h); g.lineTo(x, my + h); } g.moveTo(mx - w, my); g.lineTo(mx + w, my); g.stroke(); };
  if (tk > 0.12) { g.beginPath(); g.ellipse(mx, my + 4, 92 + 24 * tk, 16 + 46 * tk, 0, 0, 7); g.fillStyle = "#5b1d2a"; g.fill(); g.save(); g.clip(); g.fillStyle = "#e86f7a"; g.beginPath(); g.ellipse(mx, my + 52 * tk + 10, 60, 26, 0, 0, 7); g.fill(); g.restore(); g.stroke(); }
  else if (m === "smile") { g.beginPath(); g.ellipse(mx, my - 34, 130, 62, 0, 0.25, Math.PI - 0.25); g.stroke(); }
  else if (m === "laugh") { g.beginPath(); g.moveTo(mx - 135, my - 42); g.quadraticCurveTo(mx, my + 120, mx + 135, my - 42); g.closePath(); g.fillStyle = "#5b1d2a"; g.fill(); g.save(); g.clip(); g.fillStyle = "#fff"; g.fillRect(mx - 140, my - 50, 280, 30); g.restore(); g.stroke(); }
  else if (m === "frown") { g.beginPath(); g.ellipse(mx, my + 52, 115, 62, 0, Math.PI + 0.3, -0.3); g.stroke(); }
  else if (m === "grit") teeth(140, 32, 3 + (s.wob || 0) * 9);
  else if (m === "flat") { g.beginPath(); g.moveTo(mx - 105, my); g.lineTo(mx + 105, my); g.stroke(); }
  else if (m === "side") { g.beginPath(); g.moveTo(mx - 90, my + 8); g.quadraticCurveTo(mx + 30, my + 14, mx + 110, my - 14); g.stroke(); }
  else if (m === "O") { g.beginPath(); g.ellipse(mx, my + 2, 62, 56, 0, 0, 7); g.fillStyle = "#5b1d2a"; g.fill(); g.stroke(); }
  else if (m === "wave") { g.beginPath(); for (let i = 0; i <= 30; i++) g.lineTo(mx - 120 + i * 8, my + 15 * Math.sin(i * 0.85 + (s.wob || 0) * 6)); g.stroke(); }
  if (s.sweat) { for (const [x, y] of [[W * 0.5, 150], [W * 0.43, 250]]) { g.fillStyle = "#8fd0ff"; g.lineWidth = 9; g.beginPath(); g.moveTo(x, y - 48); g.quadraticCurveTo(x + 40, y + 12, x, y + 26); g.quadraticCurveTo(x - 40, y + 12, x, y - 48); g.fill(); g.stroke(); } }
  F0.t.needsUpdate = true;
}

/** Araba: önü +z. Dönüş: { g, hood, wheels, face(st), hazard(on), cap, ... } */
export function makeCar(E, col, plate) {
  const g = E.group(null), body = E.group(g), P = { parent: body }, dark = shade(col, 0.8), M = E.mat(col);
  rb(E, 2.0, 0.8, 2.75, 0.2, M, [0, 0.4, -0.605], P); rb(E, 2.0, 0.45, 1.3, 0.12, M, [0, 0.4, 1.3], P);
  for (const s of [-1, 1]) rb(E, 0.26, 0.42, 1.25, 0.1, M, [s * 0.87, 0.78, 1.28], P);
  rb(E, 2.0, 0.78, 0.3, 0.2, M, [0, 0.42, 1.83], { ...P, b: 0.09 });
  // motor bölmesi
  E.box(1.5, 0.04, 1.05, "#3a3f4a", [0, 0.86, 1.2], P);
  E.box(0.62, 0.24, 0.6, E.mat("#8d97a6", { map: E.T.metal("#8d97a6") }), [-0.12, 0.88, 1.1], P); E.box(0.5, 0.08, 0.16, "#c23b3b", [-0.12, 1.1, 1.1], P);
  E.box(0.4, 0.24, 0.34, "#2b3550", [0.48, 0.88, 1.3], P); E.cyl(0.045, 0.045, 0.08, "#e0393e", [0.38, 1.12, 1.3], P); E.cyl(0.045, 0.045, 0.08, "#2f6fe0", [0.58, 1.12, 1.3], P);
  E.box(1.3, 0.26, 0.12, "#59606e", [0, 0.88, 1.58], P); const cap = E.cyl(0.12, 0.13, 0.09, new THREE.MeshToonMaterial({ color: "#e8c45a", gradientMap: E.mat("#fff").gradientMap }), [-0.35, 1.14, 1.58], P);
  const hood = E.group(body, [0, 1.18, 0.7]); rb(E, 1.8, 0.08, 1.06, 0.12, M, [0, -0.02, 0.53], { parent: hood, b: 0.03 }); rb(E, 0.5, 0.05, 0.8, 0.1, "#ffffff", [0, 0.035, 0.52], { parent: hood, b: 0.02 });
  // iç + koltuk + cam
  E.box(1.66, 0.05, 1.7, "#4a3a34", [0, 1.18, -0.28], P);
  for (const s of [-1, 1]) rb(E, 0.68, 0.62, 0.22, 0.16, "#f3e2c0", [s * 0.45, 1.05, -0.86], { ...P, b: 0.08 });
  rb(E, 1.86, 0.24, 0.42, 0.12, "#e9d3a4", [0, 1.17, -1.5], { ...P, b: 0.09 });
  const ws = E.group(body, [0, 1.17, 0.6]); ws.rotation.x = -0.3;
  for (const s of [-1, 1]) E.box(0.07, 0.72, 0.07, "#e6e9ef", [s * 0.86, 0, 0], { parent: ws }); E.box(1.79, 0.07, 0.07, "#e6e9ef", [0, 0.68, 0], { parent: ws });
  const glass = E.plane(1.66, 0.68, new THREE.MeshBasicMaterial({ color: "#cfeaff", transparent: true, opacity: 0.22, depthWrite: false }), [0, 0.35, 0], { parent: ws, noink: true, noShadow: true }); glass.receiveShadow = false;
  const sw = new THREE.Mesh(new THREE.TorusGeometry(0.25, 0.035, 10, 28), E.mat("#2b2633")); sw.position.set(0.45, 1.45, 0.28); sw.rotation.x = -0.35; E.add(sw, body);
  for (const s of [-1, 1]) { E.box(0.02, 0.5, 0.02, INK, [s * 1.0, 0.58, 0.52], P); E.box(0.05, 0.05, 0.26, "#e6e9ef", [s * 1.01, 0.98, -0.15], P); rb(E, 0.2, 0.16, 0.12, 0.05, M, [s * 1.12, 1.24, 0.5], P); }
  // tampon + plaka + sinyaller
  rb(E, 2.14, 0.2, 0.22, 0.09, "#e6e9ef", [0, 0.34, 2.0], { ...P, b: 0.07 }); rb(E, 2.1, 0.2, 0.2, 0.09, "#e6e9ef", [0, 0.36, -2.02], { ...P, b: 0.07 });
  E.label(E.T.sign(plate, { bg: "#ffffff", size: 210 }), 0.6, 0.19, [0, 0.44, 2.125], { parent: body });
  const hz = new THREE.MeshToonMaterial({ color: "#f59a2b", gradientMap: E.mat("#fff").gradientMap, emissive: new THREE.Color("#ff8a00"), emissiveIntensity: 0 });
  for (const s of [-1, 1]) { rb(E, 0.12, 0.14, 0.12, 0.04, hz, [s * 0.96, 0.62, 1.95], P); rb(E, 0.12, 0.2, 0.08, 0.04, "#d8323a", [s * 0.82, 0.78, -2.0], P); }
  E.cyl(0.06, 0.06, 0.3, "#8d97a6", [-0.6, 0.36, -2.15], { ...P, center: true, rot: [Math.PI / 2, 0, 0] });
  // göz yuvaları + yüz
  for (const s of [-1, 1]) E.cyl(0.33, 0.33, 0.24, M, [s * 0.56, 1.094, 1.86], { ...P, center: true, rot: [Math.PI / 2, 0, 0], seg: 28 });
  const fc = canvasTex(1024, 563); const fm = new THREE.MeshBasicMaterial({ map: fc.t, alphaTest: 0.5, transparent: false });
  const fp = E.plane(2.0, 1.1, fm, [0, 0.97, 1.995], { parent: body, noink: true, noShadow: true }); fp.receiveShadow = false;
  // tekerler + çamurluk
  const wheels = [];
  for (const [x, z] of [[-0.98, 1.22], [0.98, 1.22], [-0.98, -1.2], [0.98, -1.2]]) {
    const w = wheel(E, 0.42, 0.34, g, [x, 0.42, z]); wheels.push(w);
    const sh = new THREE.Shape(); sh.absarc(0, 0, 0.55, 0, Math.PI, false); sh.absarc(0, 0, 0.45, Math.PI, 0, true); const geo = new THREE.ExtrudeGeometry(sh, { depth: 0.3, bevelEnabled: false, curveSegments: 18 }); geo.rotateY(Math.PI / 2);
    const m = new THREE.Mesh(geo, E.mat(dark)); m.position.set(x < 0 ? x - 0.15 : x - 0.15, 0.46, z); E.add(m, body);
  }
  const C = { g, body, hood, wheels, cap, sw, col,
    face(s) { const k = JSON.stringify(s, (a, v) => (typeof v === "number" ? Math.round(v * 12) / 12 : v)); if (k !== fc.key) { fc.key = k; drawFace(fc, s, col); } },
    hazard(on) { hz.emissiveIntensity = on ? 1.3 : 0; },
    hot(k) { cap.material.color.set("#e8c45a").lerp(new THREE.Color("#ff3b2a"), k); },
    pose(o = {}) { g.visible = true; g.position.set(...(o.pos || [0, 0, 0])); g.rotation.y = o.rot || 0; hood.rotation.x = -(o.hood || 0); body.position.set(o.sx || 0, o.sy || 0, 0); body.rotation.set(o.pitch || 0, 0, o.roll || 0); for (const w of wheels) w.userData.spin.rotation.x = o.spin || 0; C.hazard(!!o.hz); C.hot(o.hot || 0); C.face(o.face || {}); },
    /** sürücü kartının dünya konumu */
    seat() { return [g.position.x + 0.45 * Math.cos(g.rotation.y) - 0.42 * Math.sin(g.rotation.y) + body.position.x, 0.27 + body.position.y, g.position.z - 0.45 * Math.sin(g.rotation.y) - 0.42 * Math.cos(g.rotation.y)]; } };
  C.pose({}); return C;
}

// ---------------- gösterge paneli ----------------
function drawCluster(D, s) {
  const g = D.g, W = D.w, H = D.h, dim = s.dim ?? 1; g.fillStyle = "#1a1c26"; g.fillRect(0, 0, W, H); g.lineCap = "round"; g.textAlign = "center"; g.textBaseline = "middle";
  const A0 = 2.45, A1 = Math.PI * 2 + 0.69, ang = (v) => A0 + (A1 - A0) * v;
  const dial = (x, y, r, v, zone, half) => { const ang = half ? (q) => Math.PI * (0.97 + 1.06 * q) : (q) => A0 + (A1 - A0) * q, needleCol = null;
    g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = "#262a38"; g.fill(); g.lineWidth = 12; g.strokeStyle = "#c9cfda"; g.stroke();
    if (zone) { g.lineCap = "butt"; g.beginPath(); g.arc(x, y, r * 0.8, ang(zone[0]), ang(zone[1])); g.lineWidth = r * 0.13; g.strokeStyle = zone[2]; g.stroke(); g.lineCap = "round"; }
    for (let i = 0; i <= 8; i++) { const a = ang(i / 8), k = i % 4 ? 0.8 : 0.74; g.beginPath(); g.moveTo(x + Math.cos(a) * r * k, y + Math.sin(a) * r * k); g.lineTo(x + Math.cos(a) * r * 0.9, y + Math.sin(a) * r * 0.9); g.lineWidth = i % 4 ? 5 : 9; g.strokeStyle = "#fff"; g.stroke(); }
    return () => { const a = ang(v); g.beginPath(); g.moveTo(x - Math.cos(a) * r * 0.16, y - Math.sin(a) * r * 0.16); g.lineTo(x + Math.cos(a) * r * 0.72, y + Math.sin(a) * r * 0.72); g.lineWidth = r * 0.075; g.strokeStyle = needleCol || "#ff5a3c"; g.stroke(); g.beginPath(); g.arc(x, y, r * 0.12, 0, 7); g.fillStyle = "#e6e9ef"; g.fill(); };
  };
  const T = (t, x, y, px, c = "#fff") => { g.font = F(px); g.fillStyle = c; g.fillText(t, x, y); };
  // hararet
  let n = dial(230, 280, 190, s.temp ?? 0.4, [0.76, 1, "#e0393e"], 1); T("C", 112, 340, 62, "#8fd0ff"); T("H", 350, 340, 62, "#ff6a5a"); T("HARARET", 230, 398, 44, "#ffffff"); n();
  g.save(); g.translate(230, 196); const tc = s.lampT ? "#ff3b2a" : "#7b8296"; g.strokeStyle = tc; g.fillStyle = tc; g.lineWidth = 13; g.beginPath(); g.moveTo(0, -38); g.lineTo(0, 18); g.stroke(); g.beginPath(); g.arc(0, 24, 16, 0, 7); g.fill(); g.lineWidth = 7; for (const y of [-28, -10]) { g.beginPath(); g.moveTo(12, y); g.lineTo(28, y); g.stroke(); } g.restore();
  // hız
  n = dial(700, 285, 245, (s.speed || 0) / 200, null); for (let i = 0; i <= 4; i++) { const a = ang(i / 4); T(String(i * 50), 700 + Math.cos(a) * 142, 285 + Math.sin(a) * 142, 42); } n(); T(String(Math.round(s.speed || 0)), 700, 405, 78, "#ffd34d"); T("km/sa", 700, 465, 32, "#aeb6c6");
  // yakıt
  n = dial(1170, 280, 190, s.fuel ?? 0.6, [0, 0.18, "#e0393e"], 1); T("BOŞ", 1062, 334, 50, "#ff6a5a"); T("DOLU", 1276, 334, 44, "#9be08a"); T("BENZİN", 1170, 398, 48, "#ffffff"); n();
  g.save(); g.translate(1170, 194); const fc = s.lampF ? "#ffb52a" : "#7b8296"; g.fillStyle = fc; g.strokeStyle = fc; g.beginPath(); g.roundRect(-26, -34, 36, 66, 5); g.fill(); g.fillStyle = "#262a38"; g.fillRect(-18, -25, 20, 18); g.lineWidth = 7; g.beginPath(); g.moveTo(12, 0); g.lineTo(24, 4); g.lineTo(24, 24); g.moveTo(24, 4); g.lineTo(26, -20); g.lineTo(14, -32); g.stroke(); g.restore();
  // akü lambası
  if (s.lampB !== undefined) { g.save(); g.translate(700, 180); const c = s.lampB ? "#ff3b2a" : "#4a5064"; g.fillStyle = c; g.beginPath(); g.roundRect(-46, -24, 92, 56, 7); g.fill(); g.fillRect(-34, -36, 20, 14); g.fillRect(14, -36, 20, 14); g.fillStyle = "#1a1c26"; g.font = F(46); g.fillText("−", -22, 4); g.fillText("+", 22, 4); g.restore(); }
  if (dim < 1) { g.fillStyle = `rgba(8,9,16,${1 - dim})`; g.fillRect(0, 0, W, H); }
  D.t.needsUpdate = true;
}

/** kokpit: kamera -z yönüne bakar; direksiyon (0,1.05,.5) */
export function makeCockpit(E, col, driver) {
  const g = E.group(null), P = { parent: g };
  rb(E, 5, 0.8, 0.7, 0.2, "#4b3b52", [0, 0.62, -0.25], { ...P, b: 0.12 }); rb(E, 5, 0.1, 0.3, 0.05, "#e9d3a4", [0, 1.0, 0.1], { ...P, b: 0.04 });
  rb(E, 1.72, 0.76, 0.3, 0.26, "#2b2633", [0, 1.06, 0.02], { ...P, b: 0.08 });
  const D = canvasTex(1400, 560); const dm = E.plane(1.5, 0.6, new THREE.MeshBasicMaterial({ map: D.t }), [0, 1.45, 0.185], { ...P, noink: true, noShadow: true }); dm.receiveShadow = false;
  rb(E, 3.6, 0.35, 3.2, 0.2, col, [0, 0.95, -2.4], { ...P, b: 0.14 }); rb(E, 0.7, 0.06, 2.8, 0.05, "#ffffff", [0, 1.28, -2.4], { ...P, b: 0.02 });
  for (const s of [-1, 1]) E.box(0.14, 2.4, 0.14, "#e6e9ef", [s * 1.75, 1.2, -0.5], { ...P, rot: [-0.25, 0, s * 0.06] });
  E.box(3.8, 0.12, 0.12, "#e6e9ef", [0, 3.3, -0.85], P);
  // direksiyon + eller
  const sw = E.group(g, [0, 0.98, 0.62]); sw.rotation.x = -0.32; const st = E.group(sw);
  E.add(new THREE.Mesh(new THREE.TorusGeometry(0.48, 0.055, 14, 48), E.mat("#2f2838")), st); E.cyl(0.15, 0.15, 0.08, "#3c3348", [0, 0, 0], { parent: st, center: true, rot: [Math.PI / 2, 0, 0] });
  for (const a of [0, Math.PI, -Math.PI / 2]) { const b = E.box(0.4, 0.075, 0.05, "#3c3348", [Math.cos(a) * 0.27, Math.sin(a) * 0.27, 0], { parent: st, center: true }); b.rotation.z = a; }
  const hands = E.group(st);
  for (const s of [-1, 1]) { E.sphere(0.1, driver.skin, [s * 0.46, 0.14, 0.07], { parent: hands }); const c = new THREE.CatmullRomCurve3([new THREE.Vector3(s * 0.47, 0.1, 0.09), new THREE.Vector3(s * 0.66, -0.22, 0.24), new THREE.Vector3(s * 0.74, -0.8, 0.5)]); E.add(new THREE.Mesh(new THREE.TubeGeometry(c, 16, 0.075, 10), E.mat(driver.shirt)), hands); }
  // kontak + anahtar
  const kg = E.group(g, [0.98, 1.16, 0.2]); E.cyl(0.17, 0.17, 0.08, "#c9cfda", [0, 0, 0], { parent: kg, center: true, rot: [Math.PI / 2, 0, 0], seg: 28 }); E.cyl(0.11, 0.11, 0.12, "#6b7282", [0, 0, 0], { parent: kg, center: true, rot: [Math.PI / 2, 0, 0], seg: 24 });
  const key = E.group(kg, [0, 0, 0.06]); E.box(0.03, 0.09, 0.14, "#f2c23a", [0, 0, 0.07], { parent: key, center: true }); rb(E, 0.07, 0.3, 0.19, 0.03, "#2b2633", [0, 0, 0.22], { parent: key, center: true, b: 0.025 });
  E.sphere(0.06, "#e0393e", [0, -0.24, 0.22], { parent: key }); E.cyl(0.01, 0.01, 0.1, "#c9cfda", [0, -0.21, 0.22], { parent: key });
  // dikiz aynası (sürücünün yüzü)
  const mr = canvasTex(720, 300); rb(E, 1.02, 0.5, 0.1, 0.16, "#2b2633", [0.1, 1.98, -0.35], { ...P, b: 0.04 }); const mm = E.plane(0.9, 0.375, new THREE.MeshBasicMaterial({ map: mr.t }), [0.1, 2.23, -0.285], { ...P, noink: true, noShadow: true }); mm.receiveShadow = false;
  return { g, st, hands, key, kg,
    dash(s) { const k = JSON.stringify(s, (a, v) => (typeof v === "number" ? Math.round(v * 300) / 300 : v)); if (k !== D.key) { D.key = k; drawCluster(D, s); } },
    mirror(st0, bg = "#bfe0ff") { const k = bg + JSON.stringify(st0, (a, v) => (typeof v === "number" ? Math.round(v * 40) / 40 : v)); if (k === mr.key) return; mr.key = k; const c = mr.g; c.fillStyle = bg; c.fillRect(0, 0, 720, 300); c.fillStyle = "#f3e2c0"; c.beginPath(); c.roundRect(190, 60, 340, 300, 60); c.fill(); c.save(); c.translate(360 - 300 * 0.92, 150 - 312 * 0.92); c.scale(0.92, 0.92); drawChar(c, driver, st0); c.restore(); mr.t.needsUpdate = true; },
  };
}
/** pense (kıskaç) + kablo: ucu (0,0,0), kablo yukarı sağa uzanır */
export function makeClamp(E, col, dir = 1) {
  const g = E.group(null), a = [], cu = "#d98a4a";
  for (const s of [-1, 1]) { const j = E.group(g, [0, 0.34, 0]); rb(E, 0.09, 0.42, 0.2, 0.04, cu, [s * 0.05, -0.38, 0], { parent: j, b: 0.02 }); rb(E, 0.13, 0.56, 0.24, 0.06, col, [s * 0.1, -0.06, 0], { parent: j, b: 0.03, rot: [0, 0, -s * 0.2] }); a.push([j, s]); }
  E.cyl(0.05, 0.05, 0.3, "#c9cfda", [0, 0.34, 0], { parent: g, center: true, rot: [Math.PI / 2, 0, 0] });
  const c = new THREE.CatmullRomCurve3([[0.12 * dir, 0.75, 0], [0.4 * dir, 1.25, -0.1], [1.2 * dir, 1.5, -0.4], [2.2 * dir, 1.1, -0.7], [3.6 * dir, 1.6, -1]].map((p) => new THREE.Vector3(...p)));
  E.add(new THREE.Mesh(new THREE.TubeGeometry(c, 40, 0.065, 10), E.mat(col)), g);
  return { g, open(k) { for (const [j, s] of a) j.rotation.z = s * 0.28 * k; } };
}
export const asphalt = () => ctex("asfalt", 512, 512, (g, r, w, h) => { g.fillStyle = "#6d7080"; g.fillRect(0, 0, w, h); for (let i = 0; i < 500; i++) { g.fillStyle = r() < 0.5 ? "#646776" : "#777a8b"; g.fillRect(r() * w, r() * h, 3 + r() * 5, 3 + r() * 5); } g.fillStyle = "#fff6dc"; g.fillRect(w / 2 - 9, 0, 18, h * 0.55); g.fillRect(14, 0, 12, h); g.fillRect(w - 26, 0, 12, h); });
/** z boyunca asfalt yol */
export function road(E, len, width, z = 0) { const t = asphalt().clone(); t.needsUpdate = true; t.repeat.set(1, len / 7); const m = E.plane(width, len, E.mat("#ffffff", { map: t }), [0, 0.012, z], { rot: [-Math.PI / 2, 0, 0] }); m.castShadow = false; return m; }
