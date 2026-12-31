import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { ElIskeleti, EL_KEMIKLERI, Kafa, KITAPLIK_ODAK, ceneYeri, kameraOdagi, oturtma, uygula } from '../js/iskelet.js';
import { kemikleriAc, normaller, yuvarla } from '../js/kemik.js';

const b = Buffer.from(fs.readFileSync(new URL('../model/kemikler.txt', import.meta.url), 'latin1'), 'base64');
const model = kemikleriAc(b.buffer.slice(b.byteOffset, b.byteOffset + b.length));

test('kemik dosyası eksiksiz açılır', () => {
  for (const k of ['kafa', 'ustdis', 'cene', 'altdis', 'c1', 'c7', ...EL_KEMIKLERI.map((k) => k.ad)]) assert.ok(model.parca[k], k);
  assert.match(model.kaynak, /BodyParts3D/);
  const k = model.parca.kafa.kose;
  let alt = 9, ust = -9;
  for (let i = 0; i < k.length; i += 3) [alt, ust] = [Math.min(alt, k[i]), Math.max(ust, k[i])];
  assert.ok(Math.abs(alt + ust) < 0.2, 'kafatası ortada durur');
});

test('normaller dışa bakar, yuvarlama ağı kapalı tutar', () => {
  const p = model.parca.capitate;
  const y = yuvarla(p);
  assert.equal(y.ucgen.length, p.ucgen.length * 4);
  const n = normaller(y);
  let hacim = 0;
  for (let i = 0; i < y.ucgen.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => y.kose.slice(y.ucgen[i + k] * 3, y.ucgen[i + k] * 3 + 3));
    hacim += (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6;
  }
  assert.ok(Math.abs(hacim) > 1 && Math.abs(hacim) < 8, `hacim ${hacim} cm3`);
  assert.ok(n.every((x) => Math.abs(x) <= 1.0001));
});

for (const ayna of [false, true])
  test(`el kemikleri eklemlere oturur (${ayna ? 'sağ' : 'sol'} el)`, () => {
    const e = new ElIskeleti(model.eklem, model.kok);
    const f = ayna ? -1 : 1;
    // rastgele kıvrılmış, eğilmiş el
    const aci = 0.4;
    const g = model.eklem.map((p, i) => {
      const x = p[0] * f;
      const k = i > 4 && i % 4 !== 1 ? -0.35 * (i % 4 || 4) : 0;
      const z = p[2] + k;
      return { x: 300 + 22 * (x * Math.cos(aci) + z * Math.sin(aci)), y: 400 - 22 * p[1], z: -22 * (-x * Math.sin(aci) + z * Math.cos(aci)) };
    });
    e.hesapla(g, ayna);
    for (const k of EL_KEMIKLERI) {
      if (k.b === undefined) continue;
      for (const j of [k.b, ...(k.a >= 0 ? [k.a] : [])]) {
        const q = e.noktaYeri(k.ad, model.eklem[j]);
        assert.ok(Math.hypot(q[0] - g[j].x, q[1] - g[j].y, q[2] + g[j].z) < 0.6, `${k.ad} ${j}`);
      }
    }
    assert.ok(Math.abs(e.olcek - 22) < 1.5);
  });

// Ölçü yüzünü bilinen bir duruşa koyup izdüşürür, sonra geri okur.
function yapay({ R, t, vw = 1280, vh = 720, cene = 0 }) {
  const odak = kameraOdagi(vw, vh);
  const C = { 10: [0, 8.26, 4.48], 9: [0, 4.89, 5.39], 2: [0, -2.09, 6.06], 13: [0, -3.99, 5.22], 14: [0, -4.04, 5.3], 61: [-2.46, -4.34, 4.28], 291: [2.46, -4.34, 4.28], 133: [-1.86, 2.59, 3.76], 362: [1.86, 2.59, 3.76], 152: [0, -9.4, 3.62],
    136: [-5.09, -7.18, 0.71], 365: [5.09, -7.18, 0.71], 172: [-5.94, -6.22, -0.63], 397: [5.94, -6.22, -0.63], 58: [-6.72, -4.79, -1.75], 288: [6.72, -4.79, -1.75], 132: [-7.27, -2.89, -2.25], 361: [7.27, -2.89, -2.25],
    93: [-7.54, -1.05, -2.43], 323: [7.54, -1.05, -2.43], 234: [-7.66, 0.67, -2.44], 454: [7.66, 0.67, -2.44], 127: [-7.74, 2.36, -2.01], 356: [7.74, 2.36, -2.01], 54: [-6.28, 6.62, 1.43], 284: [6.28, 6.62, 1.43] };
  const n = [];
  for (const [k, p] of Object.entries(C)) {
    let q = [...p];
    if (cene && [152, 14].includes(+k)) {
      q = [q[0], ...ceneYeri(model.cene, cene, [q[1], q[2]])];
    }
    const v = uygula(R, q).map((x, i) => x + t[i]);
    n[k] = { x: 0.5 + (0.5 * odak * v[0]) / -v[2] / (vw / vh), y: 0.5 - (0.5 * odak * v[1]) / -v[2] };
  }
  // kitaplığın 63° varsayımıyla bulacağı uzaklık
  const m = [R[0], R[3], R[6], 0, R[1], R[4], R[7], 0, R[2], R[5], R[8], 0, t[0], t[1], (t[2] * KITAPLIK_ODAK) / odak, 1];
  return { n, m, vw, vh };
}
const D = Math.PI / 180;
const yaw = (a) => [Math.cos(a), 0, Math.sin(a), 0, 1, 0, -Math.sin(a), 0, Math.cos(a)];

test('ortadaki kafa: açı ve uzaklık doğru çıkar', () => {
  const k = new Kafa(model.cene);
  const { n, m, vw, vh } = yapay({ R: yaw(20 * D), t: [0, 0, -60] });
  for (let i = 0; i < 40; i++) k.guncelle(m, n, vw, vh, i / 30);
  assert.ok(Math.abs(k.donus - 20) < 0.5, `dönüş ${k.donus}`);
  assert.ok(Math.abs(k.uzaklik - 53) < 0.5, `uzaklık ${k.uzaklik}`);
  assert.ok(Math.abs(k.egim) < 0.5 && Math.abs(k.yatis) < 0.5);
});

test('kapalı ağızda çene kapalı, açılınca açı yakın bulunur', () => {
  const k = new Kafa(model.cene);
  const kapali = yapay({ R: yaw(0), t: [2, -1, -55] });
  let t = 0;
  for (let i = 0; i < 60; i++) k.guncelle(kapali.m, kapali.n, kapali.vw, kapali.vh, (t += 1 / 30));
  assert.ok(k.cene < 0.03, `kapalı ${k.cene}`);
  const acik = yapay({ R: yaw(0), t: [2, -1, -55], cene: 0.35 });
  for (let i = 0; i < 20; i++) k.guncelle(acik.m, acik.n, acik.vw, acik.vh, (t += 1 / 30));
  assert.ok(Math.abs(k.cene - 0.35) < 0.08, `açık ${k.cene}`);
  assert.ok(k.ceneYuzde > 70);
});

test('kişiye uydurma ölçü yüzünde yerinde kalır, dar yüzde daralır', () => {
  const k = new Kafa(model.cene);
  const dar = yapay({ R: yaw(0), t: [0, 0, -60] });
  for (const p of dar.n) if (p) p.x = 0.5 + (p.x - 0.5) * 0.92;
  for (let i = 0; i < 200; i++) k.guncelle(dar.m, dar.n, dar.vw, dar.vh, i / 30);
  assert.ok(Math.abs(oturtma(k.oturt, 1).en - (7.66 / 7.125) * 0.92) < 0.03);
  assert.ok(Math.abs(oturtma(k.oturt, -8.82).y + 9.4) < 0.25);
});
