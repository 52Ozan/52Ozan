import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { Pencere, alan, kenarlar, zarf } from '../js/pencere.js';
import { dokuYeri, kapla, sigdir } from '../js/yerlesim.js';
import { BirEuro, ElIzleyici } from '../js/takip.js';
import { izCoz, izKaresi } from '../js/gosteri.js';

const yakin = (a, b, pay = 1e-6) => assert.ok(Math.abs(a - b) <= pay, `${a} ≈ ${b}`);
const nokta = (...xy) => xy.map(([x, y]) => ({ x, y }));
const disi = (kose, x, y) => Math.max(...kenarlar(kose).map(([nx, ny, c]) => nx * x + ny * y + c));

// Görüntüye oranla (0-1) basit bir el: bilek altta, işaret ucu yukarıda, başparmak ucu yanda
function el(x, y, boy = 0.1, yon = 1) {
  const p = Array.from({ length: 21 }, (_, i) => ({ x: x + ((i % 5) - 2) * boy * 0.12, y: y - boy * 0.5 }));
  p[0] = { x, y };
  p[5] = { x: x + yon * boy * 0.3, y: y - boy };
  p[9] = { x, y: y - boy };
  p[13] = { x: x - yon * boy * 0.2, y: y - boy };
  p[17] = { x: x - yon * boy * 0.4, y: y - boy * 0.9 };
  p[8] = { x: x + yon * boy * 0.3, y: y - boy * 2 };
  p[4] = { x: x + yon * boy, y: y - boy * 0.8 };
  return p;
}
const YER = { ...sigdir(1280, 720, 1280, 720), ayna: false };

// ------------------------------------------------------------------ pencere

test('pencere dört uçla kurulur, uçların sırası önemli değildir', () => {
  const k = nokta([0, 0], [100, 0], [100, 50], [0, 50]);
  for (const s of [[0, 1, 2, 3], [2, 0, 3, 1], [3, 2, 1, 0], [1, 3, 0, 2]]) {
    const z = zarf(s.map((i) => k[i]));
    assert.equal(z.length, 4);
    yakin(alan(z), 5000);
  }
});

test('eller çaprazlanınca pencere kendini kesmez', () => {
  // sağ ve sol elin uçları yer değiştirmiş: düz sırayla çizilse papyon olurdu
  const z = zarf(nokta([0, 0], [100, 50], [100, 0], [0, 50]));
  yakin(alan(z), 5000);
});

test('uçlardan biri ötekilerin içinde kalınca pencere üçgen olur', () => {
  const z = zarf(nokta([0, 0], [100, 0], [50, 90], [50, 30]));
  assert.equal(z.length, 3);
  assert.ok(!z.some((k) => k.x === 50 && k.y === 30));
});

test('bir elde parmaklar birleşince o iki uç tek köşe sayılır', () => {
  assert.equal(zarf(nokta([0, 0], [0.5, 0.5], [100, 0], [100, 60])).length, 3);
});

test('dört uç aynı çizgideyse ya da aynı yerdeyse pencere yoktur', () => {
  assert.deepEqual(zarf(nokta([0, 0], [10, 10], [20, 20], [30, 30])), []);
  assert.deepEqual(zarf(nokta([5, 5], [5, 5], [5.2, 5], [5, 5.2])), []);
});

test('kenarlar pencerenin içini eksi, dışını artı ölçer', () => {
  const z = zarf(nokta([10, 10], [110, 20], [100, 80], [5, 70]));
  assert.ok(disi(z, 50, 45) < 0);
  for (const [x, y] of [[0, 45], [120, 50], [50, 5], [50, 95]]) assert.ok(disi(z, x, y) > 0, `${x},${y}`);
  yakin(disi(zarf(nokta([0, 0], [100, 0], [100, 50], [0, 50])), -7, 25), 7);
});

test('pencere iki elle açılır, el gidince son yerinde söner', () => {
  const p = new Pencere();
  const iki = [{ nokta: el(300, 500, 100) }, { nokta: el(900, 500, 100, -1) }];
  p.guncelle(iki.slice(0, 1));
  assert.equal(p.adim(0.1).acik, 0);
  p.guncelle(iki);
  assert.equal(p.kose.length, 4);
  p.adim(0.04);
  assert.ok(p.acik > 0 && p.acik < 1);
  assert.equal(p.adim(0.1).acik, 1);
  const son = p.kose;
  p.guncelle([]);
  assert.equal(p.kose, son);
  assert.ok(p.adim(0.05).acik < 1);
  assert.equal(p.adim(0.2).acik, 0);
});

// ------------------------------------------------------------------ yerleşim

test('çekimde görüntü en çok dörtte bir taşar, kalan yer boş kalır', () => {
  const ayni = sigdir(1280, 720, 1920, 1080);
  assert.deepEqual([ayni.x, ayni.y, ayni.w, ayni.h, ayni.kx, ayni.ky], [0, 0, 1280, 720, 0, 0]);
  const dik = sigdir(390, 844, 1280, 720); // dik telefonda yatay kamera
  yakin(dik.w, 390);
  yakin(dik.h, (390 / 1280) * 1.25 * 720);
  yakin(dik.kx, (390 * 1.25 - 390) / 2);
  yakin(dik.y, (844 - dik.h) / 2);
});

test('giriş görüntüsü alanı boşluksuz kaplar, figür kadrajda kalır', () => {
  for (const [w, h] of [[1440, 900], [390, 440], [2560, 1080], [1024, 768]]) {
    const y = kapla({ x: 0, y: 0, w, h }, 1152, 864, 0.7, 0.42);
    assert.ok(1152 * y.s >= w - 1e-6 && 864 * y.s >= h - 1e-6);
    assert.ok(y.kx >= 0 && y.kx <= 1152 * y.s - w + 1e-6);
    assert.ok(y.ky >= 0 && y.ky <= 864 * y.s - h + 1e-6);
    const x = 0.7 * 1152 * y.s - y.kx;
    assert.ok(x > 0 && x < w, `odak ${w}x${h}: ${x}`);
  }
});

test('aynalı görüntüde el, görüntüdeki yerinin üstüne düşer', () => {
  const yer = { ...sigdir(800, 600, 1280, 720), ayna: true };
  const [x0, y0, en, boy] = dokuYeri(yer);
  const [e] = new ElIzleyici().guncelle({ isaret: [el(0.3, 0.6)] }, yer, 1);
  // tuvaldeki nokta dokuda hangi yere bakıyorsa, ham nokta da orası olmalı
  yakin(x0 + (e.nokta[0].x / yer.w) * en, 0.3);
  yakin(y0 + (e.nokta[0].y / yer.h) * boy, 0.6);
});

// ------------------------------------------------------------------ el izleme

test('iki el kimliğini korur, sırası değişse de', () => {
  const iz = new ElIzleyici();
  const ilk = iz.guncelle({ isaret: [el(0.25, 0.6), el(0.75, 0.6)] }, YER, 1);
  const sonra = iz.guncelle({ isaret: [el(0.74, 0.6), el(0.26, 0.6)] }, YER, 1.033);
  const bul = (e, sol) => e.find((q) => q.nokta[0].x < 640 === sol).id;
  assert.equal(ilk.length, 2);
  assert.equal(bul(ilk, true), bul(sonra, true));
  assert.equal(bul(ilk, false), bul(sonra, false));
});

test('aynı eli iki kez bulan sonuç tek el sayılır', () => {
  assert.equal(new ElIzleyici().guncelle({ isaret: [el(0.5, 0.6), el(0.51, 0.6)], guven: [0.9, 0.6] }, YER, 1).length, 1);
});

test('takip eli bir an yitirirse pencere kapanmaz, uzun sürerse el bırakılır', () => {
  const iz = new ElIzleyici();
  iz.guncelle({ isaret: [el(0.25, 0.6), el(0.75, 0.6)] }, YER, 1);
  assert.equal(iz.guncelle({ isaret: [el(0.25, 0.6)] }, YER, 1.1).length, 2);
  assert.equal(iz.guncelle({ isaret: [el(0.25, 0.6)] }, YER, 1.3).length, 1);
});

test('süzgeç duran elin titremesini alır, hızlı eli geciktirmez', () => {
  const s = new BirEuro();
  let en = 0;
  for (let i = 0; i < 90; i++) {
    const x = s.suz(0.5 + (i % 2 ? 0.002 : -0.002), 1 / 30);
    if (i > 30) en = Math.max(en, Math.abs(x - 0.5));
  }
  assert.ok(en < 0.001, `titreme ${en}`);
  const h = new BirEuro();
  let x = 0;
  for (let i = 0; i <= 15; i++) x = h.suz(i * 0.05, 1 / 30); // saniyede bir buçuk ekran
  assert.ok(0.75 - x < 0.02, `gecikme ${0.75 - x}`);
});

// ------------------------------------------------------------------ gösteri

test('gösterinin el kaydı videoyla aynı sayıda karedir ve okunur', () => {
  const ham = JSON.parse(fs.readFileSync(new URL('../gosteri/eller.json', import.meta.url)));
  const iz = izCoz(ham);
  assert.equal(iz.nokta.length, iz.kare * 84);
  assert.equal(izKaresi(iz, iz.ilk).length, 2);
  assert.equal(izKaresi(iz, 0).length, 0, 'döngü eller aşağıdayken başlar');
  for (let i = 0; i < iz.kare; i++) for (const e of izKaresi(iz, i)) for (const n of e) assert.ok(n.x >= 0 && n.x <= 1 && n.y >= 0 && n.y <= 1);
});
