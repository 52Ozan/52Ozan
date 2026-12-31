import assert from 'node:assert/strict';
import test from 'node:test';
import { ElIzleyici, Kol } from '../js/takip.js';

const yer = { W: 1280, H: 720, vw: 1280, vh: 720, s: 1, ox: 0, oy: 0, ayna: false };

// Avucu (x,y)'de, başparmak-işaret arası `ac` avuç boyu olan yapay el
function el(x, y, ac) {
  const n = Array.from({ length: 21 }, () => ({ x, y, z: 0 }));
  const koy = (i, dx, dy) => (n[i] = { x: (x + dx) / 1280, y: (y + dy) / 720, z: 0 });
  for (let i = 0; i < 21; i++) koy(i, 0, -40);
  koy(0, 0, 60); koy(5, -30, -40); koy(9, -10, -40); koy(13, 12, -38); koy(17, 30, -30);
  koy(4, -50 - ac * 50, -60); koy(8, -50 + ac * 50, -60);
  return [{ n, w: null, taraf: 'Right', guven: 0.95 }];
}
const yurut = (z, dizi, t0 = 0) => dizi.map(([x, y, ac], i) => z.guncelle(el(x, y, ac), yer, t0 + i / 30)[0].tut.var);

test('kıstırınca tutar, açınca bırakır', () => {
  const z = new ElIzleyici();
  const d = yurut(z, [...Array(5).fill([600, 300, 0.8]), ...Array(12).fill([600, 300, 0.05]), ...Array(5).fill([600, 300, 0.9])]);
  assert.equal(d[4], false);
  assert.equal(d[7], true);
  assert.equal(d[16], true);
  assert.equal(d[18], false); // açıldıktan sonraki ikinci karede
});

test('tek karelik şaşma tutmayı bozmaz', () => {
  const z = new ElIzleyici();
  const d = yurut(z, [...Array(10).fill([600, 300, 0.05]), [600, 300, 0.9], ...Array(5).fill([600, 300, 0.05])]);
  assert.ok(d.slice(3).every(Boolean));
});

test('el hızla giderken birkaç karelik şaşma tutmayı bozmaz, uzun açıklık bozar', () => {
  const git = (i, ac) => [300 + i * 14, 300, ac];
  const z = new ElIzleyici();
  const d = yurut(z, Array.from({ length: 30 }, (_, i) => git(i, i > 14 && i < 20 ? 0.8 : 0.05)));
  assert.ok(d.slice(4).every(Boolean));
  const z2 = new ElIzleyici();
  const d2 = yurut(z2, Array.from({ length: 30 }, (_, i) => git(i, i > 14 ? 0.8 : 0.05)));
  assert.equal(d2.at(-1), false);
});

// Sahte işçiler: her kare `sure[delege]` ms sürmüş görünür; sonuç, işçinin adını taşır.
function sahteIsciler(sure) {
  const acilan = [];
  globalThis.OffscreenCanvas ??= class {};
  globalThis.Worker = class {
    constructor() { acilan.push(this); }
    postMessage(m) {
      if (m.tur === 'kur') this.delege = m.delege;
      else this.sayi = (this.sayi || 0) + 1;
      setTimeout(() => !this.bitti && this.onmessage?.({ data: m.tur === 'kur' ? { tur: 'hazir' } : { tur: 'sonuc', no: m.no, sure: sure[this.delege], r: this.delege } }));
    }
    terminate() { this.bitti = true; }
  };
  return acilan;
}
async function yuruKol(kol, kac) {
  const gelen = [];
  for (let no = 1; no <= kac; no++) {
    kol.adayaVer(() => ({}), no);
    gelen.push(await kol.izle({}, no, no));
  }
  return gelen;
}

test('yavaş işlemcide ekran kartı arka planda denenir, hızlıysa iş ona geçer; hiçbir kare kaybolmaz', async () => {
  const acilan = sahteIsciler({ CPU: 60, GPU: 12 });
  const kol = new Kol('el', true);
  await kol.kur({});
  const gelen = await yuruKol(kol, 70);
  assert.equal(gelen.length, 70);
  assert.ok(gelen.every(Boolean));
  assert.equal(gelen[0], 'CPU');
  assert.equal(gelen.at(-1), 'GPU');
  assert.equal(kol.motor, 'GPU');
  assert.deepEqual(acilan.map((a) => !!a.bitti), [true, false]);
});

test('ekran kartı daha hızlı değilse işlemcide kalınır ve bir daha denenmez', async () => {
  const acilan = sahteIsciler({ CPU: 60, GPU: 200 });
  const kol = new Kol('el', true);
  await kol.kur({});
  const gelen = await yuruKol(kol, 120);
  assert.ok(gelen.every((g) => g === 'CPU'));
  assert.equal(acilan.length, 2);
  assert.deepEqual(acilan.map((a) => !!a.bitti), [false, true]);
});

test('işlemci yeterince hızlıysa ya da ekran kartı yazılımsa deneme yapılmaz', async () => {
  for (const [sure, kart] of [[12, true], [60, false]]) {
    const acilan = sahteIsciler({ CPU: sure, GPU: 5 });
    const kol = new Kol('yuz', kart);
    await kol.kur({});
    await yuruKol(kol, 80);
    assert.equal(acilan.length, 1);
    assert.equal(kol.motor, 'CPU');
  }
});
