import test from 'node:test';
import assert from 'node:assert/strict';
import { Pencereler } from '../js/pencere.js';

const kur = () => {
  const p = new Pencereler();
  p.boyutla(1280, 720);
  return p;
};
const el = (id, x, y, v = true, birak = null) => ({ id, tut: { var: v, x, y, birak } });

test('boş yerde kıstırıp sürüklemek pencere açar', () => {
  const p = kur();
  p.eller([el(1, 300, 100)], 0);
  p.eller([el(1, 700, 520)], 0.1);
  assert.equal(p.liste.length, 1);
  assert.equal(p.liste[0].yeni, true);
  p.eller([el(1, 700, 520, false, { x: 690, y: 510 })], 0.2);
  const q = p.liste[0];
  assert.deepEqual([q.x, q.y, q.w, q.h, q.yeni], [300, 100, 390, 410, false]);
});

test('ters yöne sürüklemek de çalışır', () => {
  const p = kur();
  p.basla('a', 700, 500, 0);
  p.surdur('a', 400, 200, 0.1);
  p.bitir('a', 0.2);
  const q = p.liste[0];
  assert.deepEqual([q.x, q.y, q.w, q.h], [400, 200, 300, 300]);
});

test('küçücük pencere sayılmaz', () => {
  const p = kur();
  const olay = [];
  p.dinle('vazgecti', () => olay.push('v'));
  p.basla('a', 100, 100, 0);
  p.surdur('a', 120, 300, 0.1);
  p.bitir('a', 0.2);
  assert.equal(p.liste.length, 0);
  assert.deepEqual(olay, ['v']);
});

test('içinden tutunca taşınır, boyu değişmez', () => {
  const p = kur();
  p.basla('a', 100, 100, 0);
  p.surdur('a', 400, 400, 0);
  p.bitir('a', 0);
  p.eller([el(3, 200, 200)], 1);
  p.eller([el(3, 350, 260)], 1.1);
  p.eller([el(3, 350, 260, false)], 1.2);
  const q = p.liste[0];
  assert.deepEqual([p.liste.length, q.x, q.y, q.w, q.h], [1, 250, 160, 300, 300]);
});

test('iki el aynı pencereyi gerer, biri bırakınca öteki taşımayı sürdürür', () => {
  const p = kur();
  p.basla('a', 200, 200, 0);
  p.surdur('a', 600, 500, 0);
  p.bitir('a', 0);
  p.eller([el(1, 250, 250)], 1);
  p.eller([el(1, 250, 250), el(2, 550, 450)], 1.1);
  p.eller([el(1, 150, 150), el(2, 750, 550)], 1.2);
  const q = p.liste[0];
  assert.equal(q.w, 800);
  assert.equal(q.h, 600);
  p.eller([el(1, 150, 150, false), el(2, 750, 550)], 1.3);
  p.eller([el(1, 150, 150, false), el(2, 760, 560)], 1.4);
  assert.equal(q.w, 800);
  assert.equal(p.liste.length, 1);
});

test('dışarı atılan pencere silinir; el hâlâ kısılıyken yenisi açılmaz', () => {
  const p = kur();
  p.basla('a', 100, 100, 0);
  p.surdur('a', 400, 400, 0);
  p.bitir('a', 0);
  p.eller([el(1, 200, 200)], 1);
  p.eller([el(1, -150, 200)], 1.1);
  p.eller([el(1, -150, 200, false)], 1.2);
  assert.equal(p.liste.length, 0);
  p.basla('b', 100, 100, 2);
  p.surdur('b', 400, 400, 2);
  p.bitir('b', 2);
  p.eller([el(1, 200, 200)], 2.1);
  p.temizle(2.2);
  p.eller([el(1, 300, 300)], 2.3);
  assert.equal(p.liste.length, 0);
});

test('takip bir an kaybolunca pencere elden düşmez, uzun kaybolunca bırakılır', () => {
  const p = kur();
  p.eller([el(1, 300, 100)], 0);
  p.eller([el(1, 600, 400)], 0.1);
  p.eller([], 0.2);
  assert.equal(p.tutan.size, 1);
  p.eller([el(1, 700, 500)], 0.3);
  assert.equal(p.liste[0].w, 400);
  p.eller([], 0.7);
  assert.equal(p.tutan.size, 0);
  assert.equal(p.liste[0].yeni, false);
});

test('köşeden tutunca karşı köşe yerinde kalır', () => {
  const p = kur();
  p.basla('a', 100, 100, 0);
  p.surdur('a', 400, 400, 0);
  p.bitir('a', 0);
  p.basla('f', 396, 104, 1, { kose: true });
  p.surdur('f', 496, 54, 1.1);
  p.bitir('f', 1.2);
  const q = p.liste[0];
  assert.deepEqual([q.x, q.y, q.w, q.h], [100, 50, 400, 350]);
});

test('ekran boyu değişince pencereler oranını korur', () => {
  const p = kur();
  p.basla('a', 128, 72, 0);
  p.surdur('a', 640, 360, 0);
  p.bitir('a', 0);
  p.boyutla(640, 720);
  const q = p.liste[0];
  assert.deepEqual([q.x, q.y, q.w, q.h], [64, 72, 256, 288]);
});

test('takip eli bir an kaçırınca pencere yarıda kalmaz, kaldığı yerden sürer', () => {
  const p = new Pencereler();
  p.boyutla(1280, 720);
  const el = (v, x, y) => [{ id: 1, tut: { var: v, x, y } }];
  p.eller(el(true, 200, 100), 0);
  p.eller(el(true, 400, 300), 0.1);
  p.eller(el(false, 405, 305), 0.13);
  assert.equal(p.liste.length, 1);
  p.eller(el(true, 420, 320), 0.2);
  p.eller(el(true, 600, 500), 0.3);
  p.eller(el(false, 600, 500), 0.4);
  assert.equal(p.liste.length, 1);
  assert.deepEqual([p.liste[0].x, p.liste[0].y, p.liste[0].w, p.liste[0].h], [200, 100, 400, 400]);
  // Aradan zaman geçince yeni kıstırma yeni pencere açar.
  p.eller(el(true, 800, 100), 1);
  p.eller(el(true, 900, 300), 1.1);
  p.eller(el(false, 900, 300), 1.2);
  assert.equal(p.liste.length, 2);
});
