// Vektör, dördey (quaternion) ve matris yardımcıları. Matrisler sütun öncelikli.

export const kis = (x, a = 0, b = 1) => (x < a ? a : x > b ? b : x);
export const kar = (a, b, t) => a + (b - a) * t;
export const yum = (x, a = 0, b = 1) => {
  x = kis((x - a) / (b - a));
  return x * x * (3 - 2 * x);
};
// Kare hızından bağımsız yaklaşma: süre sabiti ts (sn)
export const yaklas = (dt, ts) => 1 - Math.exp(-dt / Math.max(ts, 1e-4));

export const ekle = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k];
export const cik = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const olc = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
export const ic = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const capraz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const boy = (a) => Math.hypot(a[0], a[1], a[2]);
export const bir = (a) => olc(a, 1 / (boy(a) || 1));
export const vkar = (a, b, t) => [kar(a[0], b[0], t), kar(a[1], b[1], t), kar(a[2], b[2], t)];

// dördey: [x, y, z, w]
export const qBir = [0, 0, 0, 1];
export const qCarp = (a, b) => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
export const qTers = (q) => [-q[0], -q[1], -q[2], q[3]];
export const qDuz = (q) => {
  const n = Math.hypot(q[0], q[1], q[2], q[3]) || 1;
  return [q[0] / n, q[1] / n, q[2] / n, q[3] / n];
};
export const qEksen = (e, a) => {
  const s = Math.sin(a / 2);
  const u = bir(e);
  return [u[0] * s, u[1] * s, u[2] * s, Math.cos(a / 2)];
};
export const qDon = (q, v) => {
  const u = [q[0], q[1], q[2]];
  const t = olc(capraz(u, v), 2);
  return ekle(ekle(v, t, q[3]), capraz(u, t));
};
export const qAci = (a, b) => 2 * Math.acos(Math.min(1, Math.abs(a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3])));
export const qKar = (a, b, t) => {
  let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  const s = c < 0 ? -1 : 1;
  c *= s;
  let x = 1 - t;
  let y = t;
  if (c < 0.9995) {
    const o = Math.acos(c);
    const n = Math.sin(o);
    x = Math.sin((1 - t) * o) / n;
    y = Math.sin(t * o) / n;
  }
  return qDuz([a[0] * x + b[0] * y * s, a[1] * x + b[1] * y * s, a[2] * x + b[2] * y * s, a[3] * x + b[3] * y * s]);
};
// Eksen sütunları (x, y, z) -> dördey
export const qEksenler = (x, y, z) => {
  const iz = x[0] + y[1] + z[2];
  let q;
  if (iz > 0) {
    const s = Math.sqrt(iz + 1) * 2;
    q = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4];
  } else if (x[0] > y[1] && x[0] > z[2]) {
    const s = Math.sqrt(1 + x[0] - y[1] - z[2]) * 2;
    q = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s];
  } else if (y[1] > z[2]) {
    const s = Math.sqrt(1 + y[1] - x[0] - z[2]) * 2;
    q = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s];
  } else {
    const s = Math.sqrt(1 + z[2] - x[0] - y[1]) * 2;
    q = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s];
  }
  return qDuz(q);
};

// 4x4 dönüşümü konum + dönme + ölçeğe ayır
export const ayir = (m) => {
  const x = [m[0], m[1], m[2]];
  const y = [m[4], m[5], m[6]];
  const z = [m[8], m[9], m[10]];
  const s = Math.cbrt(Math.abs(ic(x, capraz(y, z)))) || 1;
  return { p: [m[12], m[13], m[14]], q: qEksenler(bir(x), bir(y), bir(z)), s };
};

// Kafa duruşu: p konum, q dönme, s eş ölçek, o eksen ölçeği (m merkezine göre)
export class Durus {
  constructor(p = [0, 0, -60], q = qBir, s = 1, o = [1, 1, 1], m = [0, 2.6, 2.6]) {
    Object.assign(this, { p, q, s, o, m });
  }
  kopya() {
    return new Durus([...this.p], [...this.q], this.s, [...this.o], this.m);
  }
  // kafa uzayı -> kamera uzayı
  uygula(h) {
    const { m, o, s } = this;
    return ekle(qDon(this.q, [(m[0] + (h[0] - m[0]) * o[0]) * s, (m[1] + (h[1] - m[1]) * o[1]) * s, (m[2] + (h[2] - m[2]) * o[2]) * s]), this.p);
  }
  yon(h) {
    return qDon(this.q, [h[0] * this.o[0] * this.s, h[1] * this.o[1] * this.s, h[2] * this.o[2] * this.s]);
  }
  // kamera uzayı -> kafa uzayı
  geri(c) {
    const { m, o, s } = this;
    const r = qDon(qTers(this.q), cik(c, this.p));
    return [m[0] + (r[0] / s - m[0]) / o[0], m[1] + (r[1] / s - m[1]) / o[1], m[2] + (r[2] / s - m[2]) / o[2]];
  }
  // kamera uzayındaki düzlem {n, d} (n·x = d) -> kafa uzayı, birim normalli
  duzlemGeri(n, d) {
    const a = this.yon([1, 0, 0]);
    const b = this.yon([0, 1, 0]);
    const c = this.yon([0, 0, 1]);
    const t = this.uygula([0, 0, 0]);
    const y = [ic(a, n), ic(b, n), ic(c, n)];
    const l = boy(y);
    return { n: olc(y, 1 / l), d: (d - ic(n, t)) / l };
  }
  matris() {
    const a = this.yon([1, 0, 0]);
    const b = this.yon([0, 1, 0]);
    const c = this.yon([0, 0, 1]);
    const t = this.uygula([0, 0, 0]);
    return new Float32Array([...a, 0, ...b, 0, ...c, 0, ...t, 1]);
  }
  // normaller için ters devrik (3x3)
  normalMatris() {
    const k = (i) => {
      const e = [0, 0, 0];
      e[i] = 1 / this.o[i];
      return qDon(this.q, e);
    };
    return new Float32Array([...k(0), ...k(1), ...k(2)]);
  }
  orta() {
    return this.uygula([0, 2.4, -3.2]);
  }
  // Kafatasının ortası c noktasına gelecek duruş
  static ortadan(c, q, s, o) {
    const d = new Durus([0, 0, 0], q, s, o);
    d.p = cik(c, d.orta());
    return d;
  }
}

// MediaPipe'ın yüz geometrisi dikeyde 63 derecelik sanal bir kamera varsayar; aynısını kullanıyoruz.
export const ODAK = 1 / Math.tan((63 * Math.PI) / 360);

// Görüntünün ekrana yerleşimi ve izdüşüm
export class Kamera {
  constructor() {
    this.ayna = true;
    this.kur(1280, 720, 1280, 720);
  }
  kur(W, H, vw, vh) {
    Object.assign(this, { W, H, vw, vh });
    this.oran = vw / vh;
    const e = W / H;
    // kapla: görüntü ekranı doldurur, taşan kenar kırpılır
    this.kx = e < this.oran ? this.oran / e : 1;
    this.ky = e < this.oran ? 1 : e / this.oran;
    this.fx = (ODAK / this.oran) * this.kx;
    this.fy = ODAK * this.ky;
    this.s = Math.max(W / vw, H / vh);
    this.ox = (W - vw * this.s) / 2;
    this.oy = (H - vh * this.s) / 2;
  }
  get yon() {
    return this.ayna ? -1 : 1;
  }
  // kamera uzayı (cm) -> ekran (css pikseli) + derinlik
  yansit(c) {
    const w = Math.max(-c[2], 0.5);
    return { x: (0.5 + (this.yon * this.fx * c[0]) / w / 2) * this.W, y: (0.5 - (this.fy * c[1]) / w / 2) * this.H, w };
  }
  // ekran + derinlik -> kamera uzayı
  ac(x, y, w) {
    return [(((x / this.W) * 2 - 1) * w) / this.fx / this.yon, ((1 - (y / this.H) * 2) * w) / this.fy, -w];
  }
  // w derinliğinde 1 cm kaç piksel
  cmPx(w) {
    return (this.fy * this.H) / 2 / w;
  }
  matris() {
    const n = 1;
    const f = 400;
    return new Float32Array([this.yon * this.fx, 0, 0, 0, 0, this.fy, 0, 0, 0, 0, -(f + n) / (f - n), -1, 0, 0, (-2 * f * n) / (f - n), 0]);
  }
}
