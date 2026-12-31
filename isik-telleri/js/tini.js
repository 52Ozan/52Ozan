// Tınılar: her nota, sönen sinüslerin toplamı olarak hesaplanır. Kayıt dosyası yoktur.
// Hem sayfada hem ses işçisinde çalışır.

import { frekans } from './nota.js';

export const TINILAR = { tel: 'Tel', baglama: 'Bağlama', piyano: 'Piyano', kristal: 'Kristal' };

// y'ye bas örneğinden başlayarak sönen bir sinüs ekler.
function kismi(y, sr, f, genlik, tau, bas = 0) {
  const w = (2 * Math.PI * f) / sr;
  if (w > Math.PI * 0.9 || genlik === 0) return;
  const r = Math.exp(-1 / (tau * sr));
  const c = 2 * r * Math.cos(w);
  const r2 = r * r;
  let a = 0;
  let b = genlik * r * Math.sin(w);
  const son = Math.min(y.length, bas + Math.ceil(tau * sr * 7.5));
  for (let i = bas + 1; i < son; i++) {
    y[i] += b;
    const s = c * b - r2 * a;
    a = b;
    b = s;
  }
}

// Süzülmüş kısa gürültü: parmağın, mızrabın ya da çekicin değişi.
function tik(y, sr, genlik, sure, parlaklik, rastgele) {
  let s = 0;
  const n = Math.floor(sure * sr);
  for (let i = 0; i < n; i++) {
    s += parlaklik * (rastgele() * 2 - 1 - s);
    y[i] += s * genlik * Math.sin((Math.PI * i) / n) * Math.exp((-3 * i) / n);
  }
}

const tohumlu = (a) => () => {
  a = (a + 0x6d2b79f5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

const YAPICI = {
  // Yumuşak, arp gibi: örnek videodaki tını
  tel(y, sr, f, kanal, r) {
    const tau = 1.75 * (440 / f) ** 0.42;
    const B = 0.00012;
    const akort = kanal ? 1.0004 : 0.9996;
    for (let k = 1; k <= 20; k++) {
      const g = (Math.sin(k * Math.PI * 0.27) / k ** 1.65) * (k === 1 ? 1 : 0.85);
      kismi(y, sr, f * akort * k * Math.sqrt(1 + B * k * k), g, tau / (1 + 0.42 * (k - 1) + 0.03 * (k - 1) ** 2));
    }
    tik(y, sr, 0.16, 0.009, 0.35, r);
  },
  // Çift tel, üstüne bir oktav kalın tel; mızrap parlaklığı
  baglama(y, sr, f, kanal, r) {
    const yay = kanal ? 1 : -1;
    const teller = [
      [1 + yay * 0.0011, 0.62, 0],
      [1 - yay * 0.0017, 0.5, 0.0035],
      [0.5 * (1 + yay * 0.0008), 0.42, 0.006],
    ];
    for (const [oran, guc, gec] of teller) {
      const f0 = f * oran;
      const tau = 0.95 * (440 / f0) ** 0.4;
      for (let k = 1; k <= 30; k++) {
        const g = (guc * Math.sin(k * Math.PI * 0.13)) / k ** 0.98;
        kismi(y, sr, f0 * k * Math.sqrt(1 + 0.00016 * k * k), g * 0.72, tau / (1 + 0.21 * (k - 1)), Math.floor(gec * sr));
      }
    }
    tik(y, sr, 0.5, 0.006, 0.7, r);
  },
  piyano(y, sr, f, kanal, r) {
    const tau = 1.5 * (440 / f) ** 0.5;
    const B = 0.00035 * (f / 440) ** 0.6;
    for (let k = 1; k <= 24; k++) {
      const fk = f * k * Math.sqrt(1 + B * k * k);
      const g = (Math.exp(-fk / 4200) / k ** 0.75) * (k % 8 === 0 ? 0.25 : 1);
      const hizli = tau / (1 + 0.28 * (k - 1));
      // Üç telin küçük akort farkı: önce hızlı, sonra yavaş sönüm
      kismi(y, sr, fk * (kanal ? 1.00035 : 0.9997), g * 0.5, hizli * 0.45);
      kismi(y, sr, fk * (kanal ? 0.99985 : 1.0002), g * 0.34, hizli * 1.5);
    }
    tik(y, sr, 0.3, 0.018, 0.09, r);
  },
  kristal(y, sr, f, kanal) {
    const oran = [1, 2.002, 3.01, 4.17, 5.43, 6.79, 8.21];
    const guc = [1, 0.3, 0.26, 0.16, 0.13, 0.07, 0.04];
    const omur = [2.3, 1.7, 1.05, 0.62, 0.42, 0.28, 0.2];
    const boy = (660 / f) ** 0.3;
    oran.forEach((o, i) => kismi(y, sr, f * o * (kanal ? 1.0007 : 0.9993), guc[i], omur[i] * boy));
  },
};

// Notanın iki kanallı ses örneği
export function tiniYap(tini, nota, sr) {
  const f = frekans(nota);
  const boy = Math.floor(sr * Math.min(6.5, 2.4 + 2.6 * (440 / f) ** 0.5));
  const giris = Math.floor(sr * 0.0012);
  const cikis = Math.floor(sr * 0.25);
  let tepe = 0;
  const kanallar = [0, 1].map((k) => {
    const y = new Float32Array(boy);
    YAPICI[tini](y, sr, f, k, tohumlu(nota * 7 + k));
    for (let i = 0; i < giris; i++) y[i] *= i / giris;
    for (let i = 0; i < cikis; i++) y[boy - 1 - i] *= i / cikis;
    for (const v of y) if (v > tepe || -v > tepe) tepe = Math.abs(v);
    return y;
  });
  for (const y of kanallar) for (let i = 0; i < boy; i++) y[i] *= 0.72 / tepe;
  return kanallar;
}
