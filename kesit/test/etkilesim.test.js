import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

// Hayalet kullanıcı tuvale çizer; burada yalnız hareketleri gerekiyor.
globalThis.document ??= { createElement: () => ({ getContext: () => ({}) }) };

const { Durus, Kamera, ODAK, boy, cik, ekle, ic, qDon, qEksen, qCarp } = await import('../js/mat.js');
const { ELDE, Etkilesim, YUZLER } = await import('../js/etkilesim.js');
const { KUTU, kesitCokgeni } = await import('../js/sahne.js');
const { ElUzami, YuzIzleyici, elDuzlugu } = await import('../js/takip.js');
const { Hayalet, SURE } = await import('../js/hayalet.js');

const oku = (ad) => JSON.parse(readFileSync(new URL(`../veri/${ad}`, import.meta.url)));
const isimler = oku('isimler.json').map(([ad, aciklama, onem, tur, n]) => {
  const nokta = [];
  for (let i = 0; i < n.length; i += 3) nokta.push([n[i] / 10, n[i + 1] / 10, n[i + 2] / 10]);
  return { ad, aciklama, onem, tur, nokta };
});
const yakin = (a, b, e = 1e-6) => assert.ok(boy(cik(a, b)) < e, `${a} ~ ${b}`);
const DT = 1 / 60;

function kur(W = 1280, H = 720) {
  const olaylar = [];
  const kam = new Kamera();
  kam.ayna = false;
  kam.kur(W, H, W, H);
  const etk = new Etkilesim({ isimler, olay: (ad, b) => olaylar.push([ad, b]) });
  etk.yerlestir(W, H);
  return { kam, etk, olaylar, adlar: () => olaylar.map((o) => o[0]) };
}
const YUZ = () => new Durus([0, 0, -48], qEksen([0, 1, 0], 0.1));
// Elin tutması yeten kısa bir kaydı
const el = (kam, id, p, { tut = false, q = qEksen([0, 1, 0], 0), aciklik = tut ? 0.1 : 0.7, duzluk = 0.7 } = {}) => {
  const s = kam.yansit(p);
  return { id, tut: { var: tut, x: s.x, y: s.y }, aciklik, duzluk, kapali: [false, false, false, false, false], boy: 100, uzam: { avuc: ekle(p, [0, -7, 0]), tutam: p, q } };
};

test('duruş ve kamera dönüşümleri geri alınabilir', () => {
  const d = new Durus([3, -2, -50], qCarp(qEksen([0, 1, 0], 0.6), qEksen([1, 0, 0], -0.3)), 1.07, [0.95, 1.1, 1.02]);
  for (const h of [[0, 0, 0], [4, 9, -7], [-6, -8, 3]]) yakin(d.geri(d.uygula(h)), h);
  const n = qDon(qEksen([1, 1, 0], 0.7), [0, 0, 1]);
  const q = d.duzlemGeri(n, 5);
  const p = ekle([0, 0, 0], q.n, q.d);
  const k = d.uygula(p);
  assert.ok(Math.abs(k[0] * n[0] + k[1] * n[1] + k[2] * n[2] - 5) < 1e-6);
  for (const ayna of [false, true]) {
    const kam = new Kamera();
    kam.ayna = ayna;
    kam.kur(390, 844, 1280, 720);
    const c = [5, -3, -42];
    const e = kam.yansit(c);
    yakin(kam.ac(e.x, e.y, 42), c, 1e-4);
  }
});

test('elin uzaydaki yeri görüntüden geri bulunur', () => {
  const w = Array.from({ length: 21 }, (_, i) => [Math.sin(i * 1.7) * 5, i * 0.7 - 6, Math.cos(i * 2.3) * 2]);
  const T = [7, -4, -46];
  const oran = 16 / 9;
  const im = w.map((p) => {
    const c = ekle(p, T);
    return { x: ((ODAK * c[0]) / -c[2] / oran + 1) / 2, y: (1 - (ODAK * c[1]) / -c[2]) / 2 };
  });
  const r = new ElUzami().coz(im, w.map((p) => ({ x: p[0] / 100, y: -p[1] / 100, z: -p[2] / 100 })), oran, 0.03);
  yakin(r.tutam, ekle([0, 1, 2].map((e) => (w[4][e] + w[8][e]) / 2), T), 0.02);
});

test('kafatası kişinin yüz ölçüsüne uyar', () => {
  const y = new YuzIzleyici();
  const o = [1.1, 0.93];
  const asil = new Durus([2, 1, -52], qEksen([0, 1, 0], 0.08), 1, [o[0], o[1], 1]);
  const nokta = {};
  for (const [i, p] of [[454, [7.664, 0.673, -2.436]], [234, [-7.664, 0.673, -2.436]], [152, [0, -9.403, 4.264]], [10, [0, 8.262, 4.482]]]) {
    const c = asil.uygula(p);
    nokta[i] = { x: ((ODAK * c[0]) / -c[2] + 1) / 2, y: (1 - (ODAK * c[1]) / -c[2]) / 2 };
  }
  const matris = [...new Durus(asil.p, asil.q).matris()];
  let d;
  for (let i = 0; i < 240; i++) d = y.guncelle({ nokta, matris }, 1, i / 30);
  assert.ok(Math.abs(d.o[0] - o[0]) < 0.03 && Math.abs(d.o[1] - o[1]) < 0.03, String(d.o));
});

test('kesit çokgeni kutunun içinde kalır ve öteki düzlemlerle kırpılır', () => {
  const c = kesitCokgeni(0, [{ n: [0, 0, 1], d: -2 }, { n: [1, 0, 0], d: 1.5 }]);
  assert.ok(c.length >= 4);
  for (const p of c) {
    assert.ok(Math.abs(p[2] + 2) < 1e-6 && p[0] < 1.5001);
    for (const e of [0, 1, 2]) assert.ok(p[e] > KUTU.alt[e] - 1e-6 && p[e] < KUTU.ust[e] + 1e-6);
  }
});

test('gösterinin tamamı: her hareket sırasıyla tanınır, sonunda kafatası yerine oturur', () => {
  for (const [W, H, yer] of [[1280, 720, { x: 20, y: 0, z: -45, don: -0.6, tasi: 0.55 }], [1080, 1080, { x: 0, y: 1, z: -45, don: -0.2, tasi: 0.27 }], [390, 844, { x: -1, y: 14, z: -75, don: 0, tasi: 0.17 }]]) {
    const { kam, etk, adlar } = kur(W, H);
    if (H > W) etk.yerlestir(W, H * 0.56);
    const h = new Hayalet(document.createElement('canvas'), oku('yuz-agi.json'));
    h.kur(kam, yer, etk);
    let enCok = 0;
    for (let t = DT; t < SURE - 0.5; t += DT) {
      const { eller, yuz } = h.adim(t);
      etk.guncelle({ eller, yuz, kam, t, dt: DT });
      enCok = Math.max(enCok, etk.etiketler.length);
      for (const e of etk.etiketler) assert.ok(Number.isFinite(e.x) && Number.isFinite(e.y));
    }
    const sira = ['yuz', 'cerceve', 'kesim', 'palet', 'cerceveKapandi', 'alindi', 'tarama', 'kutu', 'yuzey', 'takildi', 'oturdu'];
    let j = 0;
    for (const ad of adlar()) if (ad === sira[j]) j++;
    assert.equal(j, sira.length, `${W}x${H}: "${sira[j]}" gelmedi. Gelenler: ${adlar().filter((a) => a !== 'etiket').join(' ')}`);
    assert.equal(adlar().filter((a) => a === 'palet').length, 3);
    assert.equal(etk.mod, 'takili');
    assert.ok(enCok >= 4);
  }
});

function takiliKafa() {
  const s = kur();
  let t = 0;
  const adim = (eller = [], yuz = YUZ(), sure = DT) => {
    for (let k = 0; k < sure; k += DT) s.etk.guncelle({ eller, yuz, kam: s.kam, t: (t += DT), dt: DT });
  };
  adim([], YUZ(), 0.5);
  return { ...s, adim };
}
// Kafatasının ortası c'de dursun diye avucun olması gereken yer
const avucta = (c, q) => ekle(ekle(c, qDon(q, [0, 0, 1]), -9.4 * ELDE), qDon(q, [0, 1, 0]), -2 * ELDE);
const tutanEl = (kam, id, c, q, ek = {}) => {
  const avuc = avucta(c, q);
  const e = el(kam, id, ekle(avuc, [2, 7, 2]), { q, aciklik: 0.9, ...ek });
  return { ...e, uzam: { ...e.uzam, avuc, yan: 5 } };
};
const YAN = qEksen([0, 1, 0], 0.7);
function eldeKafa() {
  const s = takiliKafa();
  const p = s.etk.durus.uygula([-3, -7, 5]);
  s.adim([el(s.kam, 1, p)], YUZ(), 0.1);
  s.adim([el(s.kam, 1, p, { tut: true })], YUZ(), 0.3);
  assert.equal(s.etk.mod, 'elde');
  const c = ekle(YUZ().orta(), [-20, -2, 9]);
  const tasi = () => tutanEl(s.kam, 1, c, YAN);
  s.adim([tasi()], YUZ(), 1);
  return { ...s, c, tasi };
}

test('tek el kafadan uzakta tutunca hiçbir şey olmaz, iki el çerçeve açar', () => {
  const { kam, etk, adim } = takiliKafa();
  adim([el(kam, 1, [22, 10, -40], { tut: true })], YUZ(), 0.4);
  assert.equal(etk.mod, 'takili');
  assert.equal(etk.cerceve.acik, false);
  adim([el(kam, 1, [18, 12, -40], { tut: true }), el(kam, 2, [-18, -12, -40], { tut: true })], YUZ(), 0.2);
  assert.equal(etk.cerceve.acik, true);
});

test('kafatası avuca oturur, avucun baktığı yöne bakar, kafaya götürünce yerine geçer', () => {
  const { kam, etk, adim, adlar, c } = eldeKafa();
  yakin(etk.durus.orta(), c, 0.3);
  const bakis = () => qDon(etk.durus.q, [0, 0, 1]);
  yakin(bakis(), qDon(YAN, [0, 0, 1]), 0.06);
  // Avuç yukarı bakınca kafatası üstünde dik durur
  adim([tutanEl(kam, 1, c, qEksen([1, 0, 0], -Math.PI / 2))], YUZ(), 1);
  assert.ok(qDon(etk.durus.q, [0, 1, 0])[1] > 0.95 && bakis()[2] > 0.7);
  adim([tutanEl(kam, 1, YUZ().orta(), qEksen([0, 1, 0], 1.1))], YUZ(), 1.2);
  assert.ok(adlar().includes('oturdu'));
  assert.equal(etk.mod, 'takili');
});

test('el görüntüden çıkarsa kafatası kendiliğinden döner', () => {
  const { etk, adim, adlar } = eldeKafa();
  adim([], YUZ(), 2.4);
  assert.ok(adlar().includes('birakildi') && adlar().includes('oturdu'));
  assert.equal(etk.mod, 'takili');
});

test('takip eli yeni kimlikle bulursa kafatası düşmez', () => {
  const { kam, etk, adim, c } = eldeKafa();
  adim([], YUZ(), 0.2);
  adim([tutanEl(kam, 9, c, YAN)], YUZ(), 1.5);
  yakin(etk.durus.orta(), c, 0.3);
  assert.equal(etk.mod, 'elde');
  assert.equal(etk.tasiyan.id, 9);
});

test('dinlenen el tarama başlatmaz, kalkık ve açık el başlatır', () => {
  // Düzlük değerleri örnek videodaki gerçek ellerden: kucakta kıvrık -0,4 ile -0,9; tararken 0,35 ile 0,95
  const { kam, etk, adim, tasi } = eldeKafa();
  const o = etk.durus.orta();
  const a = ekle(o, [18, 5, 2]);
  adim([tasi(), el(kam, 2, a, { duzluk: -0.5, aciklik: 0.45 })], YUZ(), 0.5);
  assert.equal(etk.duzlemler.length, 0);
  adim([tasi(), el(kam, 2, ekle(o, [18, -16, 2]), { duzluk: 0.9 })], YUZ(), 0.5);
  assert.equal(etk.duzlemler.length, 0);
  adim([tasi(), el(kam, 2, a, { duzluk: 0.45 })], YUZ(), 0.6);
  assert.equal(etk.duzlemler[0]?.kim, 'tarama');
  // Kafatasının tamamı gitmez
  adim([tasi(), el(kam, 2, ekle(a, [0, 0, -12]), { duzluk: 0.45 })], YUZ(), 0.6);
  assert.equal(etk.duzlemler.length, 1);
  for (const q of etk.duzlemler) assert.ok(q.d > etk._aralik(q.n)[0] + 2.9);
});

test('kucakta parmakları birleşik duran el araya girmez: öteki el kafatasını alır, kutu açılmaz', () => {
  const { kam, etk, adim, adlar } = takiliKafa();
  const dizde = (tut) => el(kam, 2, [4, -21, -40], { tut, duzluk: -0.6 });
  adim([dizde(true)], YUZ(), 1.6);
  const p = etk.durus.uygula([-3, -7, 5]);
  adim([dizde(true), el(kam, 1, p)], YUZ(), 0.2);
  adim([dizde(true), el(kam, 1, p, { tut: true })], YUZ(), 0.4);
  assert.equal(etk.mod, 'elde');
  assert.ok(!adlar().includes('cerceve'));
  const c = ekle(YUZ().orta(), [-20, -2, 9]);
  const tasi = () => tutanEl(kam, 1, c, YAN);
  adim([dizde(true), tasi()], YUZ(), 1);
  for (const tut of [false, true, false]) adim([dizde(tut), tasi()], YUZ(), 0.3);
  assert.equal(etk.kutu.acik, false);
  // Kalkan el kutuyu açar, kutudan uzakta tutunca yüz oynamaz
  adim([el(kam, 2, ekle(c, [26, 4, 0]), { tut: true }), tasi()], YUZ(), 0.2);
  assert.equal(etk.kutu.acik, true);
  adim([el(kam, 2, [26, 16, -50]), tasi()], YUZ(), 0.7);
  adim([el(kam, 2, [26, 16, -50], { tut: true }), tasi()], YUZ(), 0.3);
  assert.equal(etk.kutu.tutan, null);
  // Tutarak içeri giren el, dışından geldiği yüze yapışır
  for (let x = 26; x > 2; x--) adim([el(kam, 2, ekle(c, [x, -3, 0]), { tut: true }), tasi()], YUZ(), DT * 2);
  assert.equal(etk.kutu.etkin, 2);
  assert.ok(etk.kutu.hedef[2] < KUTU.ust[0] - 2);
});

test('düğmeler: üstünden geçen tutuş basmaz, duran basar, titreme ikinci kez basmaz', () => {
  const { kam, etk, adim, adlar } = takiliKafa();
  const r = etk.ui.palet;
  const yer = (dx) => kam.ac(r.x + r.w / 2 + dx, r.y + r.h / 2, 45);
  const bas = (dx, tut = true) => adim([el(kam, 1, yer(dx), { tut })], YUZ(), DT * 3);
  for (let dx = 0; dx > -160; dx -= 40) bas(dx);
  bas(-160, false);
  assert.equal(adlar().filter((a) => a === 'palet').length, 0);
  bas(0, false);
  bas(0);
  bas(0, false);
  bas(0);
  bas(0, false);
  assert.equal(adlar().filter((a) => a === 'palet').length, 1);
  adim([el(kam, 1, yer(0))], YUZ(), 0.8);
  adim([el(kam, 1, yer(0), { tut: true })], YUZ(), 0.4);
  assert.equal(adlar().filter((a) => a === 'palet').length, 2);
});

test('kutunun yüzleri sınırı aşmaz ve karşı yüze dayanmaz', () => {
  const { kam, etk } = kur();
  etk.sifirla('serbest');
  let t = 0;
  const adim = (n = 1) => {
    for (let i = 0; i < n; i++) etk.guncelle({ kam, t: (t += DT), dt: DT });
  };
  adim(30);
  etk.kutuAc();
  adim(60);
  for (let i = 0; i < 6; i++) {
    const k = { id: 'f1', x0: 500, y0: 300 };
    etk._yuzTut(i, k);
    for (const [x, y] of [[-9000, 9000], [9000, -9000], [0, 5000], [5000, 0]]) {
      etk._yuzSurukle(k, { x, y }, kam);
      const f = YUZLER[i];
      const [az, cok] = f.y > 0 ? [KUTU.alt[f.e], KUTU.ust[f.e]] : [-KUTU.ust[f.e], -KUTU.alt[f.e]];
      assert.ok(etk.kutu.hedef[i] >= az + 0.59 && etk.kutu.hedef[i] <= cok + 1e-6);
    }
    etk.kutu.tutan = null;
  }
});

test('fareyle: iki kare arasındaki hızlı tık bile sayılır, sürgü sınırda kalır', () => {
  const { kam, etk, adlar } = kur();
  etk.sifirla('serbest');
  let t = 0;
  const adim = () => etk.guncelle({ kam, t: (t += DT), dt: DT });
  adim();
  const r = etk.ui.palet;
  etk.imlecler.set(1, { id: 'f1', x: r.x + 20, y: r.y + 20, var: true, fare: true });
  adim();
  etk.imlecler.get(1).var = false;
  adim();
  assert.ok(adlar().includes('palet') && etk.gor === 1);
  const y = etk.ui.yol;
  etk.imlecler.set(2, { id: 'f2', x: y.x, y: y.y0, var: true, fare: true });
  adim();
  etk.imlecler.get(2).y = -500;
  for (let i = 0; i < 60; i++) adim();
  assert.equal(etk.surgu.s, 1);
  assert.equal(etk.duzlemler.length, 1);
});

test('fareyle: sürükleyince kafatası döner, bırakınca yavaşlayıp durur; kutunun yüzü içeri itilir', () => {
  const { kam, etk, adlar } = kur();
  etk.sifirla('serbest');
  let t = 0;
  const adim = (n = 1) => {
    for (let i = 0; i < n; i++) etk.guncelle({ kam, t: (t += DT), dt: DT });
  };
  const surukle = (id, [x0, y0], [x1, y1]) => {
    etk.imlecler.set(id, { id: 'f' + id, x: x0, y: y0, var: true, fare: true });
    adim(2);
    for (let i = 1; i <= 10; i++) {
      Object.assign(etk.imlecler.get(id), { x: x0 + ((x1 - x0) * i) / 10, y: y0 + ((y1 - y0) * i) / 10 });
      adim();
    }
    etk.imlecler.get(id).var = false;
    adim();
    etk.imlecler.delete(id);
  };
  adim(5);
  const once = etk.donme.yatay;
  surukle(1, [512, 360], [640, 324]);
  const ara = etk.donme.yatay;
  assert.ok(ara > once + 0.2, 'sürükleme döndürmeli');
  adim(30);
  assert.ok(etk.donme.yatay > ara && etk.donme.yatay < ara + 1.5, 'bırakınca biraz daha dönmeli');
  adim(120);
  assert.ok(Math.abs(etk.donme.vy) < 0.05, 'dönme durmalı');
  // Kutu: farenin altındaki yüz tutulur, içeri çekince keser
  etk.donme.yatay = etk.donme.dikey = 0;
  const r = etk.ui.kutu;
  surukle(3, [r.x + 20, r.y + 20], [r.x + 20, r.y + 20]);
  assert.equal(etk.kutu.acik, true, 'kutu düğmesi kutuyu açmalı');
  adim(60);
  const n = kam.yansit(etk.durus.uygula([0, KUTU.ust[1], KUTU.ust[2]]));
  surukle(2, [n.x, n.y - 2], [n.x, n.y + 90]);
  adim(30);
  assert.ok(adlar().includes('yuzey'));
  assert.ok(etk.duzlemler.length >= 1, 'itilen yüz kesmeli');
});

test('kesit bakana yakın taraftan başlar, kutuya geçince aynı yüzde sürer', () => {
  const { etk, kam } = kur();
  etk.sifirla('serbest');
  let t = 0;
  const adim = (n) => {
    for (let i = 0; i < n; i++) etk.guncelle({ kam, t: (t += DT), dt: DT });
  };
  for (const [yatay, eksen, n] of [[0, 0, [0, 0, 1]], [Math.PI, 0, [0, 0, -1]], [1.2, 1, [-1, 0, 0]], [-1.2, 1, [1, 0, 0]], [0, 2, [0, 1, 0]]]) {
    etk.sifirla('serbest');
    etk.donme.yatay = yatay;
    adim(3);
    etk.eksenDegis(eksen);
    etk.surgu.s = 0.4;
    adim(90);
    const q = etk.duzlemler[0];
    yakin(q.n, n, 1e-9);
    // Kesilen yüz bize bakar, başın bir bölümü kalır
    assert.ok(ic(q.n, etk.durus.geri([0, 0, 0])) > q.d);
    const e = n.findIndex((x) => x);
    assert.ok(q.d < (n[e] > 0 ? KUTU.ust[e] : -KUTU.alt[e]) - 2);
    etk.kutuAc();
    adim(5);
    yakin(etk.duzlemler[0].n, n, 1e-9);
    assert.ok(Math.abs(etk.duzlemler[0].d - q.d) < 0.2);
  }
});

test('düz el ile kıvrık el ayrılır', () => {
  const kur = (b) => {
    const p = Array.from({ length: 21 }, () => ({ x: 0, y: 0, z: 0 }));
    [5, 9, 13, 17].forEach((k, i) => {
      let q = [i * 2 - 3, 9, 0];
      let a = 0;
      p[k] = { x: q[0], y: q[1], z: q[2] };
      for (let j = 1; j < 4; j++) {
        a += b;
        q = [q[0], q[1] + Math.cos(a) * 3, q[2] + Math.sin(a) * 3];
        p[k + j] = { x: q[0], y: q[1], z: q[2] };
      }
    });
    return elDuzlugu(p);
  };
  assert.ok(kur(0.08) > 0.9);
  assert.ok(kur(0.45) < 0.75);
});
