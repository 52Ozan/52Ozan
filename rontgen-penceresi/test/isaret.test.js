import assert from 'node:assert/strict';
import test from 'node:test';
import { panelBoyu, panelYeri } from '../js/isaret.js';

const [w, h] = panelBoyu(1, 1280, 6);
const pen = (x, y, w, h) => ({ x, y, w, h });
const ara = (secili, liste, engel = [], W = 1280, H = 720, onceki) => panelYeri(secili, liste, engel, w, h, 1, W, H, onceki);

test('panel pencerenin sağında, yer yoksa solunda durur', () => {
  const a = pen(400, 100, 300, 300);
  assert.equal(ara(a, [a]).yan, 'sag');
  const b = pen(900, 100, 340, 300);
  assert.equal(ara(b, [b]).yan, 'sol');
});

test('panel öteki pencereleri örtmez', () => {
  const sol = pen(112, 99, 268, 373);
  const orta = pen(466, 102, 383, 455);
  const sag = pen(901, 104, 259, 363);
  const cubuk = { ...pen(330, 640, 620, 80), kesin: true };
  const y = ara(sol, [orta, sag, sol], [cubuk]);
  assert.equal(y.p, sol);
  assert.equal(y.yan, 'alt');
});

test('dik telefonda pencerenin altına iner, hiç yer yoksa çizilmez', () => {
  const [w2, h2] = panelBoyu(0.72, 390, 6);
  assert.ok(w2 <= 390 - 24 && h2 < h);
  const dik = (p, engel = []) => panelYeri(p, [p], engel, w2, h2, 0.72, 390, 844);
  assert.equal(dik(pen(40, 120, 300, 300)).yan, 'alt');
  assert.equal(dik(pen(10, 20, 370, 800)), null);
  // Alt çubuğa değecekse üstüne geçer.
  assert.equal(dik(pen(40, 300, 300, 400), [{ ...pen(10, 770, 370, 60), kesin: true }]).yan, 'ust');
});

test('panel küçük farkla yer değiştirmez', () => {
  const a = pen(500, 300, 200, 100);
  const onceki = { p: a, yan: 'sol' };
  assert.equal(ara(a, [a], [], 1280, 720, onceki).yan, 'sol');
});
