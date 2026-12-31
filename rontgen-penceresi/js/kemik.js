// Kemik dosyasını açar, çizime hazırlar: normaller, el kemiklerini yuvarlama, parça bilgisi.

import { EL_KEMIKLERI } from './iskelet.js';

export function kemikleriAc(tampon) {
  const v = new DataView(tampon);
  const n = v.getUint32(0, true);
  const bilgi = JSON.parse(new TextDecoder().decode(new Uint8Array(tampon, 4, n)));
  const parca = {};
  for (const p of bilgi.parca) {
    const yer = 4 + n + p.yer;
    const q = new Uint16Array(tampon, yer, p.kose * 3);
    const kose = new Float32Array(p.kose * 3);
    for (let i = 0; i < kose.length; i++) kose[i] = p.alt[i % 3] + (q[i] / 65535) * (p.ust[i % 3] - p.alt[i % 3]);
    const s = p.kose < 65536 ? new Uint16Array(tampon, yer + p.kose * 6, p.ucgen * 3) : new Uint32Array(tampon.slice(yer + p.kose * 6, yer + p.kose * 6 + p.ucgen * 12));
    parca[p.ad] = { kose, ucgen: Uint32Array.from(s) };
  }
  return { ...bilgi, parca };
}

// Köşe normalleri, üçgenin o köşedeki açısıyla ağırlıklı
export function normaller({ kose, ucgen }) {
  const n = new Float32Array(kose.length);
  for (let i = 0; i < ucgen.length; i += 3) {
    const t = [ucgen[i] * 3, ucgen[i + 1] * 3, ucgen[i + 2] * 3];
    const e = [];
    for (let k = 0; k < 3; k++) {
      const a = t[k];
      const b = t[(k + 1) % 3];
      const x = kose[b] - kose[a];
      const y = kose[b + 1] - kose[a + 1];
      const z = kose[b + 2] - kose[a + 2];
      const L = Math.hypot(x, y, z) || 1;
      e.push([x / L, y / L, z / L]);
    }
    const nx = e[0][1] * e[1][2] - e[0][2] * e[1][1];
    const ny = e[0][2] * e[1][0] - e[0][0] * e[1][2];
    const nz = e[0][0] * e[1][1] - e[0][1] * e[1][0];
    const L = Math.hypot(nx, ny, nz);
    if (L < 1e-9) continue;
    for (let k = 0; k < 3; k++) {
      const p = e[(k + 2) % 3];
      const q = e[k];
      const aci = Math.acos(Math.min(1, Math.max(-1, -(p[0] * q[0] + p[1] * q[1] + p[2] * q[2])))) / L;
      n[t[k]] += nx * aci;
      n[t[k] + 1] += ny * aci;
      n[t[k] + 2] += nz * aci;
    }
  }
  for (let i = 0; i < n.length; i += 3) {
    const L = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1;
    n[i] /= L;
    n[i + 1] /= L;
    n[i + 2] /= L;
  }
  return n;
}

// Normalleri komşularıyla ortalar: camsı, sakin yüzey; ince pürüz çizgi çizgi parlamasın.
function normalYumusat(n, ucgen, tekrar) {
  for (let r = 0; r < tekrar; r++) {
    const o = Float32Array.from(n);
    for (let i = 0; i < ucgen.length; i += 3)
      for (let k = 0; k < 3; k++) {
        const a = ucgen[i + k] * 3;
        const b = ucgen[i + ((k + 1) % 3)] * 3;
        for (let c = 0; c < 3; c++) {
          o[a + c] += n[b + c] * 0.5;
          o[b + c] += n[a + c] * 0.5;
        }
      }
    for (let i = 0; i < o.length; i += 3) {
      const L = Math.hypot(o[i], o[i + 1], o[i + 2]) || 1;
      n[i] = o[i] / L;
      n[i + 1] = o[i + 1] / L;
      n[i + 2] = o[i + 2] / L;
    }
  }
  return n;
}

// Loop bölmesi: her üçgen dörde bölünür, yüzey yuvarlanır.
export function yuvarla({ kose, ucgen }) {
  const N = kose.length / 3;
  const kenar = new Map(); // "küçük*N+büyük" -> { no, karşı köşeler }
  const komsu = Array.from({ length: N }, () => new Set());
  const orta = (a, b, c) => {
    const k = a < b ? a * N + b : b * N + a;
    let e = kenar.get(k);
    if (!e) kenar.set(k, (e = { a, b, no: N + kenar.size, karsi: [] }));
    e.karsi.push(c);
    komsu[a].add(b);
    komsu[b].add(a);
    return e.no;
  };
  const yeniU = new Uint32Array(ucgen.length * 4);
  for (let i = 0, o = 0; i < ucgen.length; i += 3) {
    const [a, b, c] = [ucgen[i], ucgen[i + 1], ucgen[i + 2]];
    const ab = orta(a, b, c);
    const bc = orta(b, c, a);
    const ca = orta(c, a, b);
    for (const x of [a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca]) yeniU[o++] = x;
  }
  const y = new Float32Array((N + kenar.size) * 3);
  for (let i = 0; i < N; i++) {
    const n = komsu[i].size;
    const w = n === 3 ? 3 / 16 : 3 / (8 * Math.max(n, 1));
    for (let k = 0; k < 3; k++) {
      let t = 0;
      for (const j of komsu[i]) t += kose[j * 3 + k];
      y[i * 3 + k] = kose[i * 3 + k] * (1 - n * w) + t * w;
    }
  }
  for (const e of kenar.values()) {
    const tam = e.karsi.length === 2;
    for (let k = 0; k < 3; k++)
      y[e.no * 3 + k] = tam
        ? (kose[e.a * 3 + k] + kose[e.b * 3 + k]) * 0.375 + (kose[e.karsi[0] * 3 + k] + kose[e.karsi[1] * 3 + k]) * 0.125
        : (kose[e.a * 3 + k] + kose[e.b * 3 + k]) / 2;
  }
  return { kose: y, ucgen: yeniU };
}

function birlestir(liste) {
  let nk = 0;
  let nu = 0;
  for (const p of liste) {
    nk += p.kose.length;
    nu += p.ucgen.length;
  }
  const kose = new Float32Array(nk);
  const normal = new Int8Array(nk);
  const tur = new Uint8Array((nk / 3) * 4);
  const ucgen = new Uint32Array(nu);
  let k = 0;
  let u = 0;
  for (const p of liste) {
    const n = normalYumusat(normaller(p), p.ucgen, p.yumusak || 0);
    kose.set(p.kose, k);
    for (let i = 0; i < n.length; i++) normal[k + i] = Math.round(n[i] * 127);
    for (let i = 0; i < p.kose.length / 3; i++) tur.set(p.tur, (k / 3 + i) * 4);
    for (let i = 0; i < p.ucgen.length; i++) ucgen[u + i] = p.ucgen[i] + k / 3;
    k += p.kose.length;
    u += p.ucgen.length;
  }
  // WebGL köşe adımlarını 4 bayta hizalı ister; Int8 üçlüler sıkışık durur, sorun olmaz.
  return { kose, normal, tur, ucgen };
}

// Çizim motorunun beklediği iki ağ: kafa (çene, diş, boyun imleriyle) ve el (kemik numarasıyla)
export function cizimeHazirla(m) {
  const p = m.parca;
  const kafa = [
    { ...p.kafa, tur: [0, 0, 0, 0], yumusak: 3 },
    { ...p.ickafa, tur: [0, 0, 0, 185], yumusak: 3 },
    { ...p.ustdis, tur: [0, 255, 0, 0] },
    { ...yuvarla(yuvarla(p.cene)), tur: [255, 0, 0, 0], yumusak: 1 },
    { ...p.altdis, tur: [255, 255, 0, 0] },
    // Boyun: aşağı indikçe başın hareketinden ayrılır ve solar
    ...[1, 2, 3, 4, 5, 6, 7].map((i) => ({ ...p[`c${i}`], tur: [0, 0, Math.round((i / 7) * 255), Math.round((0.12 + (i - 1) * 0.09) * 255)], yumusak: 1 })),
  ];
  const el = EL_KEMIKLERI.map((k, i) => ({ ...yuvarla(p[k.ad]), tur: [i, 0, 0, 0] }));
  return { kafa: birlestir(kafa), el: birlestir(el), pivot: m.omur[0] };
}
