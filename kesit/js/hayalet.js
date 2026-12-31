// Hayalet kullanıcı: tanıtımda gerçek bir insan yerine çizilen yüz, omuz ve röntgen eller.
// Hareketleri uzayda (cm) canlandırır ve takibin verdiği biçimde el + yüz üretir;
// böylece gösteri, kamerayla çalışan etkileşimin aynısını kullanır.

import { ELDE } from './etkilesim.js';
import { elDuzlemi, elDuzlugu } from './takip.js';
import { Durus, bir, capraz, cik, ekle, ic, kar, kis, olc, qBir, qCarp, qDon, qEksen, qEksenler, qKar, vkar, yum } from './mat.js';

// ------------------------------------------------------------------ el modeli

// Sağ-sol ayrımı x işaretiyle: başparmak +x yanında. Avuç +z'ye bakar, parmaklar +y.
const KOK = [
  [0, 0, 0],
  [2.5, 1.7, 0.7],
  [2.75, 8.5, 0.1],
  [0.75, 8.8, 0],
  [-1.2, 8.3, 0],
  [-2.95, 7.3, 0.1],
];
const BOYLAR = [
  [3.6, 2.9, 2.5],
  [4.5, 2.6, 2.2],
  [5.0, 3.0, 2.4],
  [4.6, 2.9, 2.3],
  [3.6, 2.2, 2.0],
];
const ACILIM = [0, 0.13, 0.02, -0.1, -0.24];
// Pozlar: her parmak için kök, orta, uç bükümü (rad); başparmak hedefi ayrı
const POZ = {
  acik: { b: [[0.1, 0.12, 0.08], [0.06, 0.1, 0.06], [0.08, 0.12, 0.07], [0.12, 0.14, 0.1]], ac: 1.15, bas: [6.6, 7.4, 1.2] },
  rahat: { b: [[0.42, 0.55, 0.3], [0.5, 0.62, 0.34], [0.56, 0.68, 0.36], [0.6, 0.7, 0.4]], ac: 0.8, bas: [5.2, 7.2, 3.4] },
  dinlen: { b: [[0.72, 0.98, 0.55], [0.82, 1.06, 0.6], [0.9, 1.1, 0.62], [0.92, 1.1, 0.62]], ac: 0.6, bas: [4.6, 7.4, 3.6] },
  tut: { b: [[0.78, 1.02, 0.5], [0.52, 0.72, 0.4], [0.44, 0.62, 0.36], [0.36, 0.55, 0.3]], ac: 0.9, bas: null },
  kavra: { b: [[0.46, 0.62, 0.36], [0.5, 0.66, 0.38], [0.52, 0.66, 0.4], [0.5, 0.62, 0.4]], ac: 1.25, bas: [6.3, 6.4, 4.4] },
};

function elKur(agirlik) {
  const b = [0, 1, 2, 3].map((i) => [0, 1, 2].map((j) => Object.entries(agirlik).reduce((a, [ad, w]) => a + POZ[ad].b[i][j] * w, 0)));
  const ac = Object.entries(agirlik).reduce((a, [ad, w]) => a + POZ[ad].ac * w, 0);
  const n = [KOK[0], KOK[1], null, null, null];
  for (let f = 0; f < 4; f++) {
    let p = KOK[f + 2];
    n.push(p);
    let a = 0;
    const yan = ACILIM[f + 1] * ac;
    for (let j = 0; j < 3; j++) {
      a += b[f][j];
      const l = BOYLAR[f + 1][j];
      const c = Math.cos(a) * l;
      p = [p[0] + Math.sin(yan) * c, p[1] + Math.cos(yan) * c, p[2] + Math.sin(a) * l];
      n.push(p);
    }
  }
  // başparmak: ucu hedefe değsin, boğumlar boyunu korusun
  const isaretUcu = ekle(n[8], [0.35, -0.25, 0.15]);
  let h = [0, 0, 0];
  for (const [ad, w] of Object.entries(agirlik)) h = ekle(h, POZ[ad].bas || isaretUcu, w);
  const L = BOYLAR[0];
  let z = [KOK[1], [4.7, 4.4, 1.6], [5.8, 6.6, 2.2], h];
  for (let i = 0; i < 10; i++) {
    z[3] = h;
    for (let j = 2; j >= 0; j--) z[j] = ekle(z[j + 1], bir(cik(z[j], z[j + 1])), L[j]);
    z[0] = KOK[1];
    for (let j = 1; j < 4; j++) z[j] = ekle(z[j - 1], bir(cik(z[j], z[j - 1])), L[j - 1]);
  }
  n[2] = z[1];
  n[3] = z[2];
  n[4] = z[3];
  return n;
}
const avucOrta = (n) => [0, 1, 2].map((e) => (n[0][e] + n[5][e] + n[9][e] + n[13][e] + n[17][e]) / 5);

// ------------------------------------------------------------------ canlandırma

export const SURE = 45;
const E = (y = 0, x = 0, z = 0) => qCarp(qEksen([0, 1, 0], y), qCarp(qEksen([1, 0, 0], x), qEksen([0, 0, 1], z)));

export class Hayalet {
  constructor(tuval, yuzAgi) {
    this.tuval = tuval;
    this.c = tuval.getContext('2d');
    this.ten = document.createElement('canvas');
    this.tc = this.ten.getContext('2d');
    this.P = [];
    for (let i = 0; i < yuzAgi.P.length; i += 3) this.P.push(yuzAgi.P.slice(i, i + 3));
    this.F = [];
    for (let i = 0; i < yuzAgi.F.length; i += 3) this.F.push(yuzAgi.F.slice(i, i + 3));
    const k = new Map();
    for (const [a, b, c] of this.F)
      for (const [x, y] of [[a, b], [b, c], [c, a]]) {
        const s = x < y ? `${x},${y}` : `${y},${x}`;
        k.set(s, (k.get(s) || 0) + 1);
      }
    this.kenar = [...k].map(([s, n]) => [...s.split(',').map(Number), n]);
    this.t = 0;
  }

  // kam: çizim kamerası; yer: {x, y, z} kafanın uzaydaki yeri; etk: gösterinin etkileşimi
  kur(kam, yer, etk) {
    Object.assign(this, { kam, yer, etk });
    const o = Math.min(1, 1100 / Math.max(kam.W, kam.H));
    this.o = o;
    for (const t of [this.tuval, this.ten]) {
      t.width = Math.round(kam.W * o);
      t.height = Math.round(kam.H * o);
    }
  }

  yuzDurusu(t) {
    const { yer } = this;
    const s = (a, b, f) => Math.sin(t * a + b) * f;
    return new Durus([yer.x + s(0.61, 0, 0.35), yer.y + s(0.83, 1, 0.22), yer.z + s(0.47, 2, 0.5)], E((yer.don ?? 0) + s(0.52, 0.4, 0.13) + s(1.1, 2, 0.03), s(0.71, 1.3, 0.045), s(0.43, 0, 0.03)));
  }

  // Ekrandaki bir noktayı z derinliğinde uzaya taşır
  _u(x, y, z) {
    return this.kam.ac(x, y, -z);
  }

  // Anahtar kareler: { t, poz, q, tutam | avuc | elde | kutu + itme | tara }. elde: avuçtaki kafatasının ortası
  // Hedefler denetimlerin gerçek yerinden hesaplanır; ekran boyu değişse de el doğru yere gider.
  _anahtarlar() {
    const { yer, etk } = this;
    const { ui } = etk;
    const zE = yer.z + 9; // eller kafanın biraz önünde
    const K = (x, y, z = 0) => [yer.x + x, yer.y + y, yer.z + z];
    // Eldeki kafatası ekranın sol yanında dursun; dar ekranda taşmasın
    const T = (x, y, z) => [this._u(yer.tasi * this.kam.W, 0, yer.z + z)[0] + x, yer.y + y, yer.z + z];
    const surgu = (s) => this._u(ui.yol.x, kar(ui.yol.y0, ui.yol.y1, s), zE);
    const kapat = this._u(ui.kapat.x + ui.kapat.w / 2, ui.kapat.y + ui.kapat.h / 2, zE);
    const palet = this._u(ui.palet.x + ui.palet.w / 2, ui.palet.y + ui.palet.h / 2, zE);
    const dinSag = K(20, -27, 4);
    const dinSol = K(-19, -28, 4);
    const uzak = (p, k = 3) => ekle(p, [0.6 * k, -0.7 * k, 0.5 * k]);
    const eg = E(-0.35, -0.25, 0.42);
    const sag = [
      { t: 0, poz: 'dinlen', q: E(-0.5, -0.5, 0.5), avuc: dinSag },
      { t: 1.4, poz: 'dinlen', q: E(-0.5, -0.5, 0.5), avuc: dinSag },
      { t: 2.5, poz: 'rahat', q: E(-0.3, -0.2, 0.3), tutam: K(7, 6, 10) },
      { t: 2.75, poz: 'tut', q: E(-0.3, -0.2, 0.3), tutam: K(7, 6, 10) },
      { t: 4.1, poz: 'tut', q: E(-0.35, -0.1, 0.35), tutam: K(12.6, 16.5, 9) },
      { t: 4.5, poz: 'tut', q: E(-0.35, -0.1, 0.35), tutam: K(12.6, 16.5, 9) },
      { t: 4.7, poz: 'rahat', q: E(-0.35, -0.1, 0.35), tutam: K(13.4, 16, 9.5) },
      { t: 5.7, poz: 'rahat', q: eg, tutam: uzak(surgu(0), 1.2) },
      { t: 6.0, poz: 'rahat', q: eg, tutam: surgu(0) },
      { t: 6.2, poz: 'tut', q: eg, tutam: surgu(0) },
      { t: 6.5, poz: 'tut', q: eg, tutam: surgu(0) },
      { t: 8.4, poz: 'tut', q: eg, tutam: surgu(0.3) },
      { t: 9.4, poz: 'tut', q: eg, tutam: surgu(0.34) },
      { t: 12.2, poz: 'tut', q: eg, tutam: surgu(0.72) },
      { t: 13.8, poz: 'tut', q: eg, tutam: surgu(0.44) },
      { t: 14.1, poz: 'tut', q: eg, tutam: surgu(0.44) },
      { t: 14.35, poz: 'rahat', q: eg, tutam: uzak(surgu(0.44), 0.8) },
      { t: 15.1, poz: 'rahat', q: eg, tutam: uzak(palet, 0.6) },
      { t: 15.35, poz: 'tut', q: eg, tutam: palet },
      { t: 15.55, poz: 'rahat', q: eg, tutam: uzak(palet, 0.8) },
      { t: 17.0, poz: 'rahat', q: eg, tutam: uzak(palet, 0.8) },
      { t: 17.2, poz: 'tut', q: eg, tutam: palet },
      { t: 17.4, poz: 'rahat', q: eg, tutam: uzak(palet, 0.8) },
      { t: 18.7, poz: 'rahat', q: eg, tutam: uzak(palet, 0.8) },
      { t: 18.9, poz: 'tut', q: eg, tutam: palet },
      { t: 19.1, poz: 'rahat', q: eg, tutam: uzak(palet, 1.2) },
      { t: 20.3, poz: 'rahat', q: eg, tutam: uzak(kapat, 0.8) },
      { t: 20.55, poz: 'tut', q: eg, tutam: kapat },
      { t: 20.75, poz: 'rahat', q: eg, tutam: uzak(kapat, 1.4) },
      { t: 22.0, poz: 'dinlen', q: E(-0.5, -0.4, 0.5), avuc: K(17, -22, 5) },
      { t: 26.2, poz: 'dinlen', q: E(-0.5, -0.4, 0.5), avuc: K(17, -21, 5) },
      // açık el: tarama düzlemi
      { t: 27.2, poz: 'acik', tara: -8, avuc: K(12, 1, 5) },
      { t: 28.7, poz: 'acik', tara: 0.5, avuc: K(10, 0.5, 4.5) },
      { t: 30.1, poz: 'acik', tara: 5.5, avuc: K(9.5, 1.5, 4) },
      { t: 31.4, poz: 'acik', tara: -2.5, avuc: K(11, 0, 4.5) },
      { t: 32.2, poz: 'rahat', q: E(-0.35, -0.1, 0.35), tutam: K(12, 3, 9) },
      // havada tut: kutu
      { t: 32.5, poz: 'tut', q: E(-0.35, -0.1, 0.35), tutam: K(12, 3, 9) },
      { t: 32.75, poz: 'rahat', q: E(-0.35, -0.1, 0.35), tutam: K(13, 2.6, 10) },
      { t: 33.6, poz: 'rahat', q: E(-0.35, -0.1, 0.35), kutu: 0 },
      { t: 33.9, poz: 'tut', q: E(-0.35, -0.1, 0.35), kutu: 0 },
      { t: 36.2, poz: 'tut', q: E(-0.3, -0.1, 0.35), kutu: 0, itme: 10 },
      { t: 37.2, poz: 'tut', q: E(-0.3, -0.1, 0.35), kutu: 0, itme: 6.4 },
      { t: 37.45, poz: 'rahat', q: E(-0.3, -0.1, 0.35), kutu: 0, itme: 5.6 },
      { t: 38.6, poz: 'rahat', q: eg, tutam: uzak(kapat, 0.8) },
      { t: 38.85, poz: 'tut', q: eg, tutam: kapat },
      { t: 39.05, poz: 'rahat', q: eg, tutam: uzak(kapat, 1.6) },
      { t: 40.6, poz: 'dinlen', q: E(-0.5, -0.5, 0.5), avuc: dinSag },
      { t: SURE, poz: 'dinlen', q: E(-0.5, -0.5, 0.5), avuc: dinSag },
    ];
    const cene = E(0.45, 0.35, -0.25);
    const sol = [
      { t: 0, poz: 'dinlen', q: E(0.5, -0.5, -0.5), avuc: dinSol },
      { t: 1.4, poz: 'dinlen', q: E(0.5, -0.5, -0.5), avuc: dinSol },
      { t: 2.45, poz: 'rahat', q: E(0.3, -0.1, -0.3), tutam: K(-6.5, -3, 10) },
      { t: 2.7, poz: 'tut', q: E(0.3, -0.1, -0.3), tutam: K(-6.5, -3, 10) },
      { t: 4.1, poz: 'tut', q: E(0.3, -0.2, -0.35), tutam: K(-12.8, -16, 9) },
      { t: 4.5, poz: 'tut', q: E(0.3, -0.2, -0.35), tutam: K(-12.8, -16, 9) },
      { t: 4.75, poz: 'rahat', q: E(0.3, -0.2, -0.35), tutam: K(-13.6, -17, 9.5) },
      { t: 6.0, poz: 'dinlen', q: E(0.5, -0.5, -0.5), avuc: dinSol },
      { t: 21.4, poz: 'dinlen', q: E(0.5, -0.5, -0.5), avuc: dinSol },
      { t: 22.5, poz: 'kavra', q: cene, tutam: K(-5.4, -6.2, 9) },
      { t: 22.8, poz: 'tut', q: cene, tutam: K(-4.2, -6.4, 8) },
      { t: 23.1, poz: 'tut', q: cene, tutam: K(-4.2, -6.4, 8) },
      { t: 24.5, poz: 'kavra', q: E(0.7, 0.1, -0.2), elde: T(0, 0.5, -1) },
      { t: 25.8, poz: 'kavra', q: E(1.12, 0.06, -0.16), elde: T(0, 0.8, -1) },
      { t: 27.0, poz: 'kavra', q: E(0.5, 0.05, -0.18), elde: T(0.6, 0.4, -1) },
      { t: 29.4, poz: 'kavra', q: E(0.6, 0, -0.16), elde: T(0.2, 0.6, -1) },
      { t: 31.6, poz: 'kavra', q: E(0.55, 0.04, -0.18), elde: T(0.2, 0.6, -1) },
      { t: 33.4, poz: 'kavra', q: E(0.86, 0.02, -0.14), elde: T(0, 0.8, -2) },
      { t: 37.4, poz: 'kavra', q: E(0.74, 0.02, -0.14), elde: T(0, 0.6, -2) },
      { t: 39.3, poz: 'kavra', q: E(0.6, 0.05, -0.18), elde: T(1.5, 0.8, -2) },
      { t: 40.7, poz: 'kavra', q: E(1.1, 0.08, -0.2), elde: K(-0.8, 2.6, -2.4) },
      { t: 41.4, poz: 'kavra', q: E(1.1, 0.08, -0.2), elde: K(-0.8, 2.6, -2.4) },
      { t: 41.8, poz: 'acik', q: E(1.0, 0, -0.3), avuc: K(-14.5, -1.5, 0) },
      { t: 43.0, poz: 'dinlen', q: E(0.5, -0.5, -0.5), avuc: dinSol },
      { t: SURE, poz: 'dinlen', q: E(0.5, -0.5, -0.5), avuc: dinSol },
    ];
    return { sag, sol };
  }

  // Kutunun yüzünü tutmak için kutunun o anki yerine bakılır
  _kutuHedef(i, itme = 0) {
    const { etk } = this;
    if (!this.kutuBas || etk.t < this.kutuBas.t || !etk.kutu.acik) {
      const n = [0, 0, 1];
      const m = etk.kose(i).reduce((a, v) => ekle(a, v, 0.25), [0, 0, 0]);
      const k = [[0.62, 0.35], [0, 0]][0];
      const p = etk.durus.uygula(ekle(m, [5.4 * k[0], 12 * k[1], 0.4]));
      const y = bir(etk.durus.yon(n));
      this.kutuSon = { p, y };
      if (etk.kutu.tutan === null) this.kutuTut = null;
    }
    if (etk.kutu.tutan !== null && !this.kutuTut) this.kutuTut = this.kutuSon;
    const s = this.kutuTut || this.kutuSon;
    return ekle(s.p, s.y, -itme);
  }

  // Açık elin duruşu: avucun düzlemi kafatasının ortasından d kadar uzakta kessin
  _taraDurus(d, avuc) {
    const f = cik(this.etk.durus.orta(), avuc);
    const l = Math.hypot(...f) || 1;
    const y = olc(f, 1 / l);
    const z0 = [0, 0.16, 1];
    const n0 = bir(ekle(z0, y, -ic(z0, y)));
    const s = kis(d / l, -0.9, 0.9);
    const n = bir(ekle(olc(n0, Math.sqrt(1 - s * s)), y, s));
    const yukari = bir(ekle([0.12, 1, 0], n, -ic([0.12, 1, 0], n)));
    return qEksenler(capraz(yukari, n), yukari, n);
  }

  _el(ad, t) {
    const l = this.anahtar[ad];
    let i = 0;
    while (i < l.length - 2 && l[i + 1].t <= t) i++;
    const a = l[i];
    const b = l[i + 1];
    const u = yum((t - a.t) / (b.t - a.t));
    const yan = ad === 'sag' ? -1 : 1; // sağ ekrandaki elin başparmağı içe bakar
    const coz = (k) => {
      const n = elKur({ [k.poz]: 1 }).map((p) => [p[0] * yan, p[1], p[2]]);
      if (k.avuc) return k.avuc;
      if (k.elde) return ekle(ekle(k.elde, qDon(k.q, [0, 0, 1]), -9.4 * ELDE), qDon(k.q, [0, 1, 0]), -2 * ELDE);
      const h = k.kutu !== undefined ? this._kutuHedef(k.kutu, k.itme) : k.tutam;
      const uc = olc(ekle(n[4], n[8]), 0.5);
      return cik(h, qDon(k.q, cik(uc, avucOrta(n))));
    };
    const agirlik = a.poz === b.poz ? { [a.poz]: 1 } : { [a.poz]: 1 - u, [b.poz]: u };
    const yerel = elKur(agirlik).map((p) => [p[0] * yan, p[1], p[2]]);
    const don = (k) => k.q || this._taraDurus(k.tara, k.avuc);
    const q = qKar(don(a), don(b), u);
    const avuc = vkar(coz(a), coz(b), u);
    const s = (f, o) => Math.sin(t * f + o + (yan > 0 ? 1.7 : 0)) * 0.12;
    const m = avucOrta(yerel);
    const T = [avuc[0] + s(1.3, 0), avuc[1] + s(1.7, 1), avuc[2] + s(1.1, 2)];
    return yerel.map((p) => ekle(qDon(q, cik(p, m)), T));
  }

  // t anındaki eller ve yüz: takip.js çıktısının aynısı
  adim(t) {
    this.t = t;
    this.anahtar = this._anahtarlar();
    const { kam } = this;
    this.yuz = this.yuzDurusu(t);
    this.eller = ['sag', 'sol'].map((ad, i) => {
      const w = this._el(ad, t);
      const e = w.map((p) => kam.yansit(p));
      const tutam = olc(ekle(w[4], w[8]), 0.5);
      const s = kam.yansit(tutam);
      const boy = Math.hypot(...cik(w[9], w[0]));
      const ac = Math.hypot(...cik(w[4], w[8])) / boy;
      const kok = [0, 1, 2].map((x) => (w[5][x] + w[9][x] + w[13][x] + w[17][x]) / 4);
      const y = bir(cik(kok, w[0]));
      const n = bir(capraz(cik(w[5], w[17]), y));
      const kap = [5, 9, 13, 17].map((k) => Math.hypot(...cik(w[k], w[k + 3])) < 0.5 * (Math.hypot(...cik(w[k], w[k + 1])) + Math.hypot(...cik(w[k + 1], w[k + 2])) + Math.hypot(...cik(w[k + 2], w[k + 3]))));
      this[`_t${i}`] = ac < (this[`_t${i}`] ? 0.3 : 0.2);
      return {
        id: 101 + i,
        w,
        nokta: e,
        boy: boy * kam.cmPx(s.w),
        tut: { var: this[`_t${i}`], x: s.x, y: s.y },
        aciklik: ac,
        kapali: [false, ...kap],
        duzluk: elDuzlugu(w.map((p) => ({ x: p[0], y: p[1], z: p[2] }))),
        uzam: { avuc: avucOrta(w), tutam, q: qEksenler(capraz(y, n), y, n), yan: ad === 'sag' ? -5 : 5, duzlem: elDuzlemi(w, n) },
        guven: 1,
      };
    });
    return { eller: this.eller, yuz: this.yuz };
  }

  // ---------------------------------------------------------------- çizim

  ciz(g = 1) {
    const { c, kam, o } = this;
    const W = this.tuval.width;
    const H = this.tuval.height;
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.globalAlpha = 1;
    c.globalCompositeOperation = 'source-over';
    const m = kam.yansit(this.yuz.uygula([0, 0, 0]));
    const zemin = c.createRadialGradient(m.x * o, m.y * o, 0, m.x * o, m.y * o, Math.max(W, H) * 0.75);
    zemin.addColorStop(0, '#2b303d');
    zemin.addColorStop(0.45, '#171a23');
    zemin.addColorStop(1, '#0b0c12');
    c.fillStyle = zemin;
    c.fillRect(0, 0, W, H);
    c.setTransform(o, 0, 0, o, 0, 0);
    this._govde(g);
    this._yuzCiz(g);
    for (const e of [...this.eller].sort((a, b) => a.uzam.avuc[2] - b.uzam.avuc[2])) this._elCiz(e, g);
    return this.tuval;
  }

  // Omuz ve boyun: koyu bir gölge, kenarında ince ışık
  _govde(g) {
    const { c, kam, yer } = this;
    const p = (x, y, z = -9) => {
      const q = kam.yansit([yer.x + x, yer.y + y, yer.z + z]);
      return [q.x, q.y];
    };
    c.beginPath();
    c.moveTo(...p(-4.4, -3));
    c.bezierCurveTo(...p(-5.8, -11), ...p(-6, -14.8), ...p(-10, -17));
    c.bezierCurveTo(...p(-16, -19.5), ...p(-22, -20), ...p(-24.5, -28));
    c.bezierCurveTo(...p(-27, -40), ...p(-28, -60), ...p(-29, -90));
    c.lineTo(...p(29, -90));
    c.bezierCurveTo(...p(28, -60), ...p(27, -40), ...p(24.5, -28));
    c.bezierCurveTo(...p(22, -20), ...p(16, -19.5), ...p(10, -17));
    c.bezierCurveTo(...p(6, -14.8), ...p(5.8, -11), ...p(4.4, -3));
    c.closePath();
    const [, y0] = p(0, -8);
    const [, y1] = p(0, -48);
    const r = c.createLinearGradient(0, y0, 0, y1);
    r.addColorStop(0, `rgba(58,64,82,${g})`);
    r.addColorStop(0.35, `rgba(30,34,46,${g})`);
    r.addColorStop(1, `rgba(16,18,26,${g})`);
    c.fillStyle = r;
    c.fill();
    c.lineWidth = 1.6;
    c.strokeStyle = `rgba(170,186,222,${0.34 * g})`;
    c.stroke();
  }

  // Standart yüz ağı: kime ait olmadığı belli, biçimi okunur
  _yuzCiz(g) {
    const { c, kam, yuz } = this;
    const v = this.P.map((p) => yuz.uygula(p));
    const e = v.map((p) => kam.yansit(p));
    const cm = kam.cmPx(-yuz.p[2]);
    // kafanın arkası
    const ka = (x, y, z) => kam.yansit(yuz.uygula([x, y, z]));
    c.beginPath();
    const n = 40;
    for (let i = 0; i <= n; i++) {
      const a = (i / n) * Math.PI * 2;
      const q = ka(Math.sin(a) * 8.1, 3.4 + Math.cos(a) * (Math.cos(a) > 0 ? 11.4 : 12.4), -2.5);
      i ? c.lineTo(q.x, q.y) : c.moveTo(q.x, q.y);
    }
    const al = ka(0, 5, 4);
    const yr = c.createRadialGradient(al.x, al.y, cm * 2, al.x, al.y, cm * 11);
    yr.addColorStop(0, `rgba(112,123,156,${g})`);
    yr.addColorStop(0.55, `rgba(84,93,122,${g})`);
    yr.addColorStop(1, `rgba(44,49,66,${g})`);
    c.fillStyle = yr;
    c.fill();
    c.lineWidth = 1.4;
    c.strokeStyle = `rgba(170,186,222,${0.3 * g})`;
    c.stroke();
    const isik = bir([-0.45, 0.6, 0.65]);
    for (const [i, j, k] of this.F) {
      const a = e[i], b = e[j], d = e[k];
      const alan = (b.x - a.x) * (d.y - a.y) - (b.y - a.y) * (d.x - a.x);
      const N = bir(capraz(cik(v[j], v[i]), cik(v[k], v[i])));
      const bak = -ic(N, bir(v[i]));
      if (bak <= 0 || !alan) continue;
      const s = kis(ic(N, isik)) * 0.75 + 0.12 + 0.35 * (1 - bak) ** 2;
      c.beginPath();
      c.moveTo(a.x, a.y);
      c.lineTo(b.x, b.y);
      c.lineTo(d.x, d.y);
      c.closePath();
      const r = `rgba(${Math.round(52 + 92 * s)},${Math.round(58 + 98 * s)},${Math.round(76 + 116 * s)},${g})`;
      c.fillStyle = r;
      c.strokeStyle = r;
      c.lineWidth = 0.7;
      c.fill();
      c.stroke();
    }
    c.beginPath();
    for (const [a, b, s] of this.kenar) {
      if (s < 2) continue;
      c.moveTo(e[a].x, e[a].y);
      c.lineTo(e[b].x, e[b].y);
    }
    c.lineWidth = Math.max(0.5, cm * 0.03);
    c.strokeStyle = `rgba(214,226,255,${0.13 * g})`;
    c.stroke();
  }

  // Röntgen el: soluk ten, içinde parlak kemikler
  _elCiz(el, g) {
    const { c, tc, kam, o, yer } = this;
    const w = el.w;
    const sag = el.id === 101;
    const dirsek = [yer.x + (sag ? 27 : -27), Math.min(yer.y - 33, w[0][1] - 14), yer.z - 2];
    const yon = bir(cik(dirsek, w[0]));
    const e = el.nokta;
    const cm = (p) => kam.cmPx(-p[2]);
    const s2 = (p) => kam.yansit(p);
    // ten: ayrı tuvalde dolu çizilir, tek seferde soluk basılır
    tc.setTransform(1, 0, 0, 1, 0, 0);
    tc.clearRect(0, 0, this.ten.width, this.ten.height);
    tc.setTransform(o, 0, 0, o, 0, 0);
    tc.lineCap = tc.lineJoin = 'round';
    const cizgi = (k, r) => {
      tc.beginPath();
      k.forEach((q, i) => (i ? tc.lineTo(q.x, q.y) : tc.moveTo(q.x, q.y)));
      tc.lineWidth = r;
      tc.stroke();
    };
    const boya = (renk, ek) => {
      tc.strokeStyle = tc.fillStyle = renk;
      const k = cm(w[9]);
      cizgi([e[1], e[2], e[3], e[4]], 2.05 * k + ek);
      for (const f of [5, 9, 13, 17]) cizgi([e[f], e[f + 1], e[f + 2], e[f + 3]], (f === 17 ? 1.55 : 1.85) * k + ek);
      tc.beginPath();
      [0, 1, 5, 9, 13, 17].forEach((i, j) => (j ? tc.lineTo(e[i].x, e[i].y) : tc.moveTo(e[i].x, e[i].y)));
      tc.closePath();
      tc.lineWidth = 2.4 * k + ek;
      tc.fill();
      tc.stroke();
      const d = s2(dirsek);
      const b1 = s2(ekle(w[0], yon, 2));
      const r0 = 2.7 * k + ek / 2;
      const r1 = 4.4 * cm(dirsek) + ek / 2;
      const nx = -(d.y - e[0].y);
      const ny = d.x - e[0].x;
      const l = Math.hypot(nx, ny) || 1;
      tc.beginPath();
      tc.moveTo(b1.x + (nx / l) * r0, b1.y + (ny / l) * r0);
      tc.lineTo(d.x + (nx / l) * r1, d.y + (ny / l) * r1);
      tc.lineTo(d.x - (nx / l) * r1, d.y - (ny / l) * r1);
      tc.lineTo(b1.x - (nx / l) * r0, b1.y - (ny / l) * r0);
      tc.closePath();
      tc.fill();
      cizgi([e[0], b1], r0 * 2);
    };
    const bas = (a) => {
      c.save();
      c.setTransform(1, 0, 0, 1, 0, 0);
      c.globalAlpha = a * g;
      c.drawImage(this.ten, 0, 0);
      c.restore();
    };
    boya('#a9b8dc', 2.6);
    bas(0.42);
    tc.globalCompositeOperation = 'source-over';
    boya('#343b50', 0);
    bas(0.86);
    // kemikler
    const kemik = (p, q, r0, r1, bel = 0.56) => {
      const a = s2(p);
      const b = s2(q);
      const k = (cm(p) + cm(q)) / 2;
      const l = Math.hypot(b.x - a.x, b.y - a.y);
      if (l < 1) return;
      const ux = (b.x - a.x) / l;
      const uy = (b.y - a.y) / l;
      const R0 = r0 * k;
      const R1 = r1 * k;
      const n = (t, y) => [a.x + ux * l * t - uy * y, a.y + uy * l * t + ux * y];
      const o0 = Math.min(0.2, (R0 * 1.1) / l);
      const o1 = 1 - Math.min(0.2, (R1 * 1.1) / l);
      const B = ((R0 + R1) / 2) * bel;
      c.beginPath();
      c.moveTo(...n(0.02, 0));
      c.bezierCurveTo(...n(0.0, R0), ...n(o0, R0 * 1.12), ...n(o0 + 0.1, B * 1.12));
      c.quadraticCurveTo(...n(0.5, B * 0.92), ...n(o1 - 0.1, B * 1.08));
      c.bezierCurveTo(...n(o1, R1 * 1.12), ...n(1.0, R1), ...n(0.98, 0));
      c.bezierCurveTo(...n(1.0, -R1), ...n(o1, -R1 * 1.12), ...n(o1 - 0.1, -B * 1.08));
      c.quadraticCurveTo(...n(0.5, -B * 0.92), ...n(o0 + 0.1, -B * 1.12));
      c.bezierCurveTo(...n(o0, -R0 * 1.12), ...n(0.0, -R0), ...n(0.02, 0));
      c.fillStyle = `rgba(186,196,228,${0.4 * g})`;
      c.fill();
      c.lineWidth = Math.max(1, 0.13 * k);
      c.strokeStyle = `rgba(236,241,255,${0.86 * g})`;
      c.stroke();
    };
    const ic2 = (p, q, a, b) => [vkar(p, q, a), vkar(p, q, b)];
    kemik(...ic2(w[1], w[2], 0.04, 0.93), 0.62, 0.58);
    kemik(...ic2(w[2], w[3], 0.06, 0.93), 0.52, 0.44);
    kemik(...ic2(w[3], w[4], 0.06, 0.86), 0.46, 0.3);
    for (const f of [5, 9, 13, 17]) {
      const k = f === 17 ? 0.84 : 1;
      kemik(...ic2(w[0], w[f], 0.3, 0.94), 0.5 * k, 0.56 * k, 0.5);
      kemik(...ic2(w[f], w[f + 1], 0.05, 0.94), 0.54 * k, 0.44 * k);
      kemik(...ic2(w[f + 1], w[f + 2], 0.06, 0.93), 0.45 * k, 0.37 * k);
      kemik(...ic2(w[f + 2], w[f + 3], 0.06, 0.84), 0.38 * k, 0.26 * k, 0.5);
    }
    // el bileği taşları
    const y = bir(cik(w[9], w[0]));
    const x = bir(cik(w[5], w[17]));
    for (const [a, b, r] of [[-1.35, 1.6, 0.66], [-0.45, 1.85, 0.72], [0.5, 1.75, 0.68], [1.4, 1.5, 0.66], [-1.1, 0.55, 0.68], [0.0, 0.45, 0.8], [1.15, 0.4, 0.82]]) {
      const p = ekle(ekle(w[0], x, a), y, b);
      const q = s2(p);
      c.beginPath();
      c.ellipse(q.x, q.y, r * cm(p), r * cm(p) * 0.86, a, 0, 7);
      c.fillStyle = `rgba(186,196,228,${0.34 * g})`;
      c.fill();
      c.lineWidth = Math.max(1, 0.11 * cm(p));
      c.strokeStyle = `rgba(236,241,255,${0.7 * g})`;
      c.stroke();
    }
    // ön kol
    kemik(ekle(ekle(w[0], x, 0.95), yon, 0.5), ekle(dirsek, x, 1.0), 1.2, 0.95, 0.5);
    kemik(ekle(ekle(w[0], x, -1.15), yon, 0.7), ekle(dirsek, x, -1.2), 0.72, 1.3, 0.52);
  }
}
export { qBir };
