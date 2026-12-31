// Örnek kayıt: bilgisayar çizimi bir kişinin videosu ve takibin o videoda bulduğu noktalar.
// Kamera açılmadan da her şey aynı yoldan işler; yalnız noktalar takipten değil dosyadan gelir.
//
// Dosya: Int16 dizisi (base64). [sürüm, kare/sn, en, boy, kare sayısı, yüz noktası sayısı F, F numara]
// ve kare başına: el sayısı, 2 × [taraf (0 sol), güven‰, 21 × xyz], yüz var mı, matris (9 dönüş, 3 yer), F × xy

import { coz, indir } from './takip.js';

export const YUZ_NOKTALARI = [9, 10, 1, 2, 13, 14, 61, 291, 133, 362, 33, 263, 152, 136, 365, 172, 397, 58, 288, 132, 361, 93, 323, 234, 454, 127, 356, 54, 284];
const O = 16000;
const EL = 2 + 63;
export const kareBoyu = (F) => 1 + 2 * EL + 1 + 12 + 2 * F;

export function yaz({ fps, vw, vh, kareler }) {
  const F = YUZ_NOKTALARI.length;
  const bas = 6 + F;
  const d = new Int16Array(bas + kareler.length * kareBoyu(F));
  d.set([1, fps, vw, vh, kareler.length, F, ...YUZ_NOKTALARI]);
  kareler.forEach(({ el, yuz }, i) => {
    let o = bas + i * kareBoyu(F);
    d[o++] = Math.min(2, el.length);
    for (let k = 0; k < 2; k++, o += EL) {
      const e = el[k];
      if (!e) continue;
      d[o] = e.taraf === 'Left' ? 0 : 1;
      d[o + 1] = Math.round(e.guven * 1000);
      e.n.forEach((p, j) => d.set([p.x * O, p.y * O, p.z * O].map(Math.round), o + 2 + j * 3));
    }
    d[o++] = yuz ? 1 : 0;
    if (!yuz) return;
    const m = yuz.matris;
    d.set([...[0, 1, 2, 4, 5, 6, 8, 9, 10].map((j) => Math.round(m[j] * 20000)), ...[12, 13, 14].map((j) => Math.round(m[j] * 100))], o);
    YUZ_NOKTALARI.forEach((k, j) => d.set([yuz.n[k].x * O, yuz.n[k].y * O].map(Math.round), o + 12 + j * 2));
  });
  return d;
}

export function oku(d) {
  const [, fps, vw, vh, N, F] = d;
  const nolar = d.subarray(6, 6 + F);
  const kare = (i) => {
    let o = 6 + F + i * kareBoyu(F);
    const say = d[o++];
    const el = [];
    for (let k = 0; k < 2; k++, o += EL) {
      if (k >= say) continue;
      const n = Array.from({ length: 21 }, (_, j) => ({ x: d[o + 2 + j * 3] / O, y: d[o + 3 + j * 3] / O, z: d[o + 4 + j * 3] / O }));
      el.push({ n, taraf: d[o] ? 'Right' : 'Left', guven: d[o + 1] / 1000 });
    }
    if (!d[o++]) return { el, yuz: null };
    const r = Array.from(d.subarray(o, o + 9), (x) => x / 20000);
    const t = Array.from(d.subarray(o + 9, o + 12), (x) => x / 100);
    const n = [];
    nolar.forEach((k, j) => (n[k] = { x: d[o + 12 + j * 2] / O, y: d[o + 13 + j * 2] / O }));
    return { el, yuz: { n, matris: [r[0], r[1], r[2], 0, r[3], r[4], r[5], 0, r[6], r[7], r[8], 0, ...t, 1] } };
  };
  return { fps, vw, vh, N, kare };
}

export const ornekAc = async () => oku(new Int16Array(coz(await indir('iz.txt', undefined, new URL('../ornek/', import.meta.url)))));
