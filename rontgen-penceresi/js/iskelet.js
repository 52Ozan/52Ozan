// Kemikleri yüze ve ele oturtan hesaplar. Yalnız sayılarla çalışır; çizim bilmez.

import { BirEuro } from './suzgec.js';

const RAD = Math.PI / 180;
const sinirla = (x, a, b) => Math.min(b, Math.max(a, x));
const gecis = (a, b, x) => {
  const t = sinirla((x - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};

// ------------------------------------------------------------------ küçük matematik
// 3x3 matrisler satır satır dizilidir: [r0c0, r0c1, r0c2, r1c0, ...]

export const cikar = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const nokta = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const capraz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const boy = (a) => Math.hypot(a[0], a[1], a[2]);
export const birim = (a) => {
  const n = boy(a) || 1;
  return [a[0] / n, a[1] / n, a[2] / n];
};
export const uygula = (m, v) => [m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]];
export const tersUygula = (m, v) => [m[0] * v[0] + m[3] * v[1] + m[6] * v[2], m[1] * v[0] + m[4] * v[1] + m[7] * v[2], m[2] * v[0] + m[5] * v[1] + m[8] * v[2]];
export function carp(a, b) {
  const o = new Array(9);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) o[i * 3 + j] = a[i * 3] * b[j] + a[i * 3 + 1] * b[3 + j] + a[i * 3 + 2] * b[6 + j];
  return o;
}
const BIRIM = [1, 0, 0, 0, 1, 0, 0, 0, 1];

// a yönünü b yönüne götüren en kısa dönüş
export function kisaDonus(a, b) {
  const v = capraz(a, b);
  const c = nokta(a, b);
  if (c < -0.9999) {
    // tam ters: herhangi bir dik eksende yarım tur
    const e = birim(Math.abs(a[0]) < 0.8 ? capraz(a, [1, 0, 0]) : capraz(a, [0, 1, 0]));
    return [2 * e[0] * e[0] - 1, 2 * e[0] * e[1], 2 * e[0] * e[2], 2 * e[0] * e[1], 2 * e[1] * e[1] - 1, 2 * e[1] * e[2], 2 * e[0] * e[2], 2 * e[1] * e[2], 2 * e[2] * e[2] - 1];
  }
  const k = 1 / (1 + c);
  const [x, y, z] = v;
  return [c + k * x * x, k * x * y - z, k * x * z + y, k * x * y + z, c + k * y * y, k * y * z - x, k * x * z - y, k * y * z + x, c + k * z * z];
}

// Üç eksenden dik çerçeve: ilk eksen aynen kalır
function dikle(r) {
  const x = birim([r[0], r[3], r[6]]);
  let y = [r[1], r[4], r[7]];
  const k = nokta(x, y);
  y = birim([y[0] - k * x[0], y[1] - k * x[1], y[2] - k * x[2]]);
  const z = capraz(x, y);
  return [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]];
}

// ------------------------------------------------------------------ kafa

// Kitaplık her kamerayı dikeyde 63° görür sayar. Bilgisayar ve telefon kameraları köşeden köşeye
// 75° dolayındadır; aradaki fark düzeltilmezse kafa eğik ve uzak çizilir.
export const KITAPLIK_ODAK = 1 / Math.tan(31.5 * RAD);
export function kameraOdagi(vw, vh, kosegen = 75) {
  return Math.hypot(vw, vh) / vh / Math.tan((kosegen / 2) * RAD);
}

// Modelin kendi derisinde ölçülen yerler (cm) — kemikle deri arasındaki pay buradan gelir.
const DERI = {
  y: [
    { y: -8.82, z: 3.62, n: [152] }, // çene ucu
    { y: -3.95, z: 5, n: [13, 14, 61, 291] }, // ağız
    { y: -2.02, z: 6.27, n: [2] }, // burun altı
    { y: 2.24, z: 3.83, n: [133, 362] }, // iç göz köşeleri
    { y: 4.74, z: 5.33, n: [9] }, // kaş arası
    { y: 7.7, z: 5.28, n: [10] }, // alın üstü
  ],
  en: {
    136: [365, 4.945],
    172: [397, 5.755],
    58: [288, 6.18],
    132: [361, 6.625],
    93: [323, 6.965],
    234: [454, 7.125],
    127: [356, 7.19],
    54: [284, 5.93],
  },
  enler: [
    [136, 172],
    [58, 132],
    [132, 93],
    [234, 127],
    [127, 54],
    [54, 54],
  ],
};
// Kitaplığın ölçü yüzünde aynı noktalar (cm)
const OLCU = {
  152: [0, -9.4, 4.26], 13: [0, -3.99, 5.22], 14: [0, -4.54, 5.4], 61: [-2.46, -4.34, 4.28], 291: [2.46, -4.34, 4.28], 2: [0, -2.09, 6.06], 133: [-1.86, 2.59, 3.76], 362: [1.86, 2.59, 3.76], 9: [0, 4.89, 5.39], 10: [0, 8.26, 4.48],
  136: [-5.09, -7.18, 0.71], 365: [5.09, -7.18, 0.71], 172: [-5.94, -6.22, -0.63], 397: [5.94, -6.22, -0.63], 58: [-6.72, -4.79, -1.75], 288: [6.72, -4.79, -1.75], 132: [-7.27, -2.89, -2.25], 361: [7.27, -2.89, -2.25],
  93: [-7.54, -1.05, -2.43], 323: [7.54, -1.05, -2.43], 234: [-7.66, 0.67, -2.44], 454: [7.66, 0.67, -2.44], 127: [-7.74, 2.36, -2.01], 356: [7.74, 2.36, -2.01], 54: [-6.28, 6.62, 1.43], 284: [6.28, 6.62, 1.43],
};
const CENE_EN_COK = 0.56; // radyan: ağzın sonuna dek açılması
// Gerçek çene yalnız dönmez, açıldıkça eklem öne ve aşağı da kayar (cm/radyan).
const CENE_KAYMA = [-1.6, 2.2];
export function ceneYeri(eksen, f, [y, z]) {
  const a = y - eksen[0];
  const b = z - eksen[1];
  return [eksen[0] + CENE_KAYMA[0] * f + a * Math.cos(f) - b * Math.sin(f), eksen[1] + CENE_KAYMA[1] * f + a * Math.sin(f) + b * Math.cos(f)];
}
export const ceneSayilari = (f) => [Math.cos(f), Math.sin(f), CENE_KAYMA[0] * f, CENE_KAYMA[1] * f];

// Kişiye göre kaydırma: model yüksekliği -> { yükseklik farkı, en çarpanı }
function ilkOturt() {
  return DERI.y.map((d, i) => {
    const y = d.n.reduce((t, k) => t + OLCU[k][1], 0) / d.n.length;
    const en = DERI.enler[i].reduce((t, k) => t + OLCU[DERI.en[k][0]][0] / DERI.en[k][1], 0) / 2;
    return { y: d.y, fark: y - d.y, en };
  });
}

export function oturtma(oturt, y) {
  let i = 0;
  while (i < oturt.length - 2 && y > oturt[i + 1].y) i++;
  const a = oturt[i];
  const b = oturt[i + 1];
  const t = sinirla((y - a.y) / (b.y - a.y), 0, 1);
  return { y: y + a.fark + (b.fark - a.fark) * t, en: a.en + (b.en - a.en) * t };
}

export class Kafa {
  constructor(ceneEkseni) {
    this.eksen0 = ceneEkseni;
    this.sifirla();
  }

  sifirla() {
    this.oturt = ilkOturt();
    this.olcum = 0;
    this.suz = null;
    this.var = false;
    this.cene = 0;
    this.son = -9;
  }

  // matris: kitaplığın sütun sütun 4x4 dizisi; n: 478 nokta (0..1); an: saniye
  guncelle(matris, n, vw, vh, an) {
    const m = matris;
    const olcek = Math.cbrt(Math.abs(nokta([m[0], m[1], m[2]], capraz([m[4], m[5], m[6]], [m[8], m[9], m[10]])))) || 1;
    let R = dikle([m[0], m[4], m[8], m[1], m[5], m[9], m[2], m[6], m[10]].map((x) => x / olcek));
    let t = [m[12], m[13], m[14]].map((x) => x / olcek);

    // Gerçek kamera açısına taşı: görüntüdeki boy ve yer aynı kalır, uzaklık ve eğim düzelir.
    const odak = kameraOdagi(vw, vh);
    const t1 = [t[0], t[1], (t[2] * odak) / KITAPLIK_ODAK];
    R = carp(kisaDonus(birim(t), birim(t1)), R);
    t = t1;

    // Titreme süzgeci: dönüş eksenleri ve yer
    const dt = Math.max(an - this.son, 1 / 240);
    if (!this.suz || dt > 0.4) this.suz = Array.from({ length: 9 }, (_, i) => new BirEuro(i < 6 ? 2.2 : 2.6, i < 6 ? 9 : 0.5));
    const ham = [R[0], R[3], R[6], R[1], R[4], R[7], ...t];
    const s = ham.map((x, i) => this.suz[i].suz(x, dt));
    R = dikle([s[0], s[3], 0, s[1], s[4], 0, s[2], s[5], 0]);
    t = [s[6], s[7], s[8]];

    this.R = R;
    this.t = t;
    this.odak = odak;
    this.oran = vw / vh;
    this.an = this.son = an;
    this.var = true;
    // Açılar: dönüş (sağa sola), eğim (yukarı artı), yatış (omza)
    this.donus = Math.atan2(R[2], R[8]) / RAD;
    this.egim = Math.asin(sinirla(R[5], -1, 1)) / RAD;
    this.yatis = Math.atan2(R[3], R[4]) / RAD;
    this.uzaklik = Math.max(0, boy(t) - 7); // burnun ucuna

    const agiz = Math.hypot((n[13].x - n[14].x) * vw, (n[13].y - n[14].y) * vh) / Math.max(1, Math.hypot((n[10].x - n[2].x) * vw, (n[10].y - n[2].y) * vh));
    this._kisiyeOturt(n, agiz, dt);
    this._ceneyiAc(n, agiz, dt);
  }

  // Kafa çerçevesindeki noktayı görüntü oranına (0..1) izdüşürür
  izdusur(p) {
    const q = uygula(this.R, p);
    const z = -(q[2] + this.t[2]);
    return { x: 0.5 + (0.5 * this.odak * (q[0] + this.t[0])) / z / this.oran, y: 0.5 - (0.5 * this.odak * (q[1] + this.t[1])) / z };
  }

  // Görüntüdeki noktayı, ölçü yüzündeki derinliğinde kafa çerçevesine geri taşır
  _geri(n, k) {
    const c = OLCU[k];
    const z = -(uygula(this.R, c)[2] + this.t[2]);
    const X = ((n[k].x - 0.5) * 2 * this.oran * z) / this.odak - this.t[0];
    const Y = ((0.5 - n[k].y) * 2 * z) / this.odak - this.t[1];
    return tersUygula(this.R, [X, Y, -z - this.t[2]]);
  }

  // Karşıya bakarken yüzün oranlarını ölçer, kafatasını yavaşça ona uydurur.
  _kisiyeOturt(n, agiz, dt) {
    if (Math.abs(this.donus) > 14 || Math.abs(this.egim) > 16) return;
    const kapali = agiz < 0.05;
    this.olcum += dt;
    const a = 1 - Math.exp(-dt / Math.min(2.5, 0.25 + this.olcum));
    this.oturt.forEach((o, i) => {
      if (!kapali && i < 2) return;
      const d = DERI.y[i];
      const y = d.n.reduce((s, k) => s + this._geri(n, k)[1], 0) / d.n.length;
      const en = DERI.enler[i].reduce((s, k) => s + Math.abs(this._geri(n, DERI.en[k][0])[0] - this._geri(n, k)[0]) / 2 / DERI.en[k][1], 0) / 2;
      o.fark += (sinirla(y - d.y, -1.8, 1.8) - o.fark) * a;
      o.en += (sinirla(en, 0.84, 1.2) - o.en) * a;
    });
  }

  get ceneEkseni() {
    return [oturtma(this.oturt, this.eksen0[0]).y, this.eksen0[1]];
  }

  // Alt çenenin açısı iki yerden okunur: çene ucu (kemiğin deriye oturması için) ve alt dudak
  // (geniş açıda çene ucu geriye kaçtığından daha kararlı). İkisinin ortası alınır.
  _ceneyiAc(n, agiz, dt) {
    const eksen = this.ceneEkseni;
    const uc = [oturtma(this.oturt, DERI.y[0].y).y, DERI.y[0].z];
    const ust = this.izdusur([0, OLCU[13][1], OLCU[13][2]]);
    const dudak = { x: n[14].x - n[13].x + ust.x, y: n[14].y - n[13].y + ust.y };
    const a = this._aciBul(eksen, uc, n[152]);
    const b = this._aciBul(eksen, [OLCU[13][1], OLCU[13][2]], dudak);
    const hedef = Math.min(CENE_EN_COK, Math.max(0, (a + b) / 2 - 0.012)) * gecis(0.03, 0.11, agiz);
    this.cene += (hedef - this.cene) * (1 - Math.exp(-dt / 0.03));
  }

  // Çeneyle dönen noktanın (kapalıyken p0) görüntüdeki g yerine en çok yaklaştığı açı
  _aciBul(eksen, p0, g) {
    const yer = (f) => this.izdusur([0, ...ceneYeri(eksen, f, p0)]);
    const k = yer(0);
    const q = yer(0.3);
    const ex = (q.x - k.x) * this.oran;
    const ey = q.y - k.y;
    const boyu = (p) => (p.x - k.x) * this.oran * ex + (p.y - k.y) * ey;
    const h = boyu(g);
    let a = 0;
    let b = 0.6;
    for (let i = 0; i < 12; i++) {
      const f = (a + b) / 2;
      if (boyu(yer(f)) < h) a = f;
      else b = f;
    }
    return a;
  }

  get ceneYuzde() {
    return Math.round(sinirla(this.cene / 0.45, 0, 1) * 100);
  }
}

// ------------------------------------------------------------------ el

// Her kemik: [ad, başladığı eklem, bittiği eklem, bağlı olduğu kemik]
const PARMAKLAR = [0, 1, 2, 3, 4];
export const EL_KEMIKLERI = [
  ...['scaphoid', 'lunate', 'triquetral', 'pisiform', 'trapezium', 'trapezoid', 'capitate', 'hamate'].map((ad) => ({ ad, tur: 'bilek' })),
  ...PARMAKLAR.flatMap((i) => {
    const o = 1 + 4 * i;
    return [
      { ad: `m${i}`, tur: 'tarak', i, a: -1 - i, b: i ? o : 2, ana: null },
      { ad: `p${i}`, a: i ? o : 2, b: i ? o + 1 : 3, ana: `m${i}` },
      ...(i ? [{ ad: `o${i}`, a: o + 1, b: o + 2, ana: `p${i}` }] : []),
      { ad: `d${i}`, a: i ? o + 2 : 3, b: i ? o + 3 : 4, ana: i ? `o${i}` : 'p0' },
    ];
  }),
];
const SIRA = Object.fromEntries(EL_KEMIKLERI.map((k, i) => [k.ad, i]));

export class ElIskeleti {
  // eklem: 21 noktanın, kok: 5 tarak kemiği dibinin duruştaki yeri (cm, avuç eksenlerinde, sol el)
  constructor(eklem, kok) {
    this.eklem = eklem;
    this.kok = kok;
    this.K = new Float32Array(EL_KEMIKLERI.length * 12);
  }

  // n: 21 nokta { x, y, z } ekran pikseli (y aşağı, z ekranın içine artı). ayna: kemikler sağ el gibi çizilsin.
  // K: kemik başına 3 satırlık 3x4 matris; duruş noktasını ekran pikseline (y aşağı, z izleyene artı) götürür.
  hesapla(n, ayna) {
    const f = ayna ? -1 : 1;
    const g = n.map((p) => [p.x, -p.y, -(p.z || 0)]); // sağ, yukarı, izleyene doğru
    const E = this.eklem.map((p) => [p[0] * f, p[1], p[2]]);
    const cift = [[0, 5], [0, 9], [0, 13], [0, 17], [5, 17]];
    let s = 0;
    for (const [a, b] of cift) s += boy(cikar(g[a], g[b])) / boy(cikar(E[a], E[b])) / cift.length;
    this.olcek = s;

    // Avuç çerçevesi: duruştaki avuçla şimdiki avuç arasındaki dönüş
    const cerceve = (q) => {
      const y = birim(cikar(q[9], q[0]));
      const x0 = cikar(q[5], q[17]);
      const k = nokta(x0, y);
      const x = birim([x0[0] - k * y[0], x0[1] - k * y[1], x0[2] - k * y[2]]);
      const z = capraz(x, y);
      return [x[0], y[0], z[0], x[1], y[1], z[1], x[2], y[2], z[2]];
    };
    const A = cerceve(g);
    const A0 = cerceve(E);
    const avuc = carp(A, [A0[0], A0[3], A0[6], A0[1], A0[4], A0[7], A0[2], A0[5], A0[8]]);
    this.avuc = A;

    // Avuç, bilek ile üç parmak kökünün ortasına oturur; eğrilik eklemlerde kalır.
    const yerlestir = (p) => {
      const q = uygula(avuc, cikar(p, E[0]));
      return [g[0][0] + q[0] * s, g[0][1] + q[1] * s, g[0][2] + q[2] * s];
    };
    const donus = {};
    for (let i = 0; i < EL_KEMIKLERI.length; i++) {
      const k = EL_KEMIKLERI[i];
      let R = avuc;
      let P0 = E[0];
      let P = g[0];
      let e = null;
      let uz = 1;
      if (k.tur !== 'bilek') {
        const K0 = k.a < 0 ? [this.kok[k.i][0] * f, this.kok[k.i][1], this.kok[k.i][2]] : E[k.a];
        P = k.a < 0 ? yerlestir(K0) : g[k.a];
        P0 = K0;
        const v0 = cikar(E[k.b], K0);
        const v = cikar(g[k.b], P);
        e = birim(v0);
        const ust = k.ana ? donus[k.ana] : avuc;
        R = carp(kisaDonus(uygula(ust, e), birim(v)), ust);
        uz = sinirla(boy(v) / (s * boy(v0)), 0.45, 1.5);
        donus[k.ad] = R;
      }
      // M = s · R · (I + (uz-1) e eᵀ) · ayna
      const o = i * 12;
      for (let r = 0; r < 3; r++) {
        const isaret = r === 1 ? -1 : 1; // ekranda y aşağı
        const satir = [R[r * 3], R[r * 3 + 1], R[r * 3 + 2]];
        if (e) {
          const q = nokta(satir, e) * (uz - 1);
          for (let c = 0; c < 3; c++) satir[c] += q * e[c];
        }
        const yer = P[r] - s * nokta(satir, P0);
        this.K[o + r * 4] = isaret * s * satir[0] * f;
        this.K[o + r * 4 + 1] = isaret * s * satir[1];
        this.K[o + r * 4 + 2] = isaret * s * satir[2];
        this.K[o + r * 4 + 3] = isaret * yer;
      }
    }
    return this.K;
  }

  // Duruştaki noktanın ekrandaki yeri (denemeler için)
  noktaYeri(ad, p) {
    const o = SIRA[ad] * 12;
    const K = this.K;
    return [0, 1, 2].map((r) => K[o + r * 4] * p[0] + K[o + r * 4 + 1] * p[1] + K[o + r * 4 + 2] * p[2] + K[o + r * 4 + 3]);
  }
}

export { BIRIM, sinirla, gecis };
