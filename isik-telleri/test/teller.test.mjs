// Çalıştır: npm test   (tarayıcı gerekmez)
import test from 'node:test';
import assert from 'node:assert/strict';
import { TelAlani, sapma } from '../js/teller.js';
import { boydanNota, enYakin, notaAdi, notadanBoy, notaRengi } from '../js/nota.js';
import { kapaliParmaklar } from '../js/takip.js';

const KARE = 1 / 30;

// Deneme eli: beş ucu ve tutma noktası verilen yere göre dizilir.
function el(id, x, y, { tut = false, birak = null, boy = 80, uclar } = {}) {
  return { id, boy, uclar: uclar || [0, 1, 2, 3, 4].map((i) => ({ x: x + i * 14, y })), tut: { var: tut, x, y, birak } };
}

function kurulu() {
  const alan = new TelAlani();
  const olay = [];
  for (const ad of ['geriliyor', 'nota', 'birakildi', 'calindi', 'silindi', 'tutuldu', 'temizlendi']) alan.dinle(ad, (v) => olay.push([ad, v]));
  let t = 0;
  const kare = (...eller) => alan.guncelle(eller, (t += KARE));
  return { alan, olay, kare, say: (ad) => olay.filter((o) => o[0] === ad).length, son: (ad) => olay.filter((o) => o[0] === ad).at(-1)?.[1], bekle: (s) => (t += s) };
}

// İki elle (x1..x2) arasına tel gerip bırakır.
function telGer(d, x1, x2, y) {
  for (let i = 0; i < 4; i++) d.kare(el('sol', x1, y, { tut: true }), el('sag', x2, y, { tut: true }));
  d.kare(el('sol', x1, y), el('sag', x2, y));
  for (let i = 0; i < 6; i++) d.kare(el('sol', x1, y + 200), el('sag', x2, y + 200));
  d.bekle(1);
  for (let i = 0; i < 2; i++) d.kare(el('sol', x1, y + 200), el('sag', x2, y + 200));
  return d.alan.teller.at(-1);
}

test('nota adları ve boy bağıntısı videodaki ölçülerle uyuşur', () => {
  assert.equal(notaAdi(88), 'E6');
  assert.equal(notaAdi(75), 'D#5');
  assert.equal(notaAdi(88, true), 'Mi6');
  // videoda ölçülen: genişlik 720 iken tel boyları (piksel)
  for (const [nota, boy] of [[88, 60], [81, 147], [76, 222], [75, 235], [73, 258]]) {
    assert.ok(Math.abs(boydanNota(boy, 720) - nota) <= 1.2, `${notaAdi(nota)}: ${boydanNota(boy, 720)}`);
  }
  for (let n = 45; n <= 90; n++) assert.equal(enYakin(boydanNota(notadanBoy(n, 1000), 1000), 'kromatik', 0), n);
});

test('dizi seçilince yalnız o dizinin notaları gelir; sınırda titremez', () => {
  for (let m = 45; m < 90; m += 0.3) assert.ok([0, 2, 4, 7, 9].includes(enYakin(m, 'pentatonik', 0) % 12));
  assert.equal(enYakin(76.55, 'kromatik', 0, 76), 76);
  assert.equal(enYakin(76.8, 'kromatik', 0, 76), 77);
  assert.equal(enYakin(-50, 'kromatik', 0), 40);
  assert.ok(notaRengi(88)[2] > notaRengi(88)[0], 'ince ses mavi');
  assert.ok(notaRengi(73)[0] > notaRengi(73)[1], 'kalın ses pembe');
});

test('iki elle tutunca tel kurulur, bırakınca yerinde kalır', () => {
  const d = kurulu();
  const tel = telGer(d, 400, 700, 300);
  assert.equal(d.alan.teller.length, 1);
  assert.equal(d.say('geriliyor'), 1);
  assert.equal(d.say('birakildi'), 1);
  assert.ok(Math.abs(tel.a.x - 400) < 1 && Math.abs(tel.b.x - 700) < 1 && tel.a.y === 300);
  assert.equal(tel.nota, enYakin(boydanNota(300, d.alan.olcek), 'kromatik', 0));
  assert.equal(d.say('calindi'), 0, 'kurarken ses çıkmamalı');
});

test('tek el boşta tutunca tel oluşmaz', () => {
  const d = kurulu();
  for (let i = 0; i < 10; i++) d.kare(el('sol', 300, 300, { tut: true }), el('sag', 700, 300));
  assert.equal(d.alan.teller.length, 0);
});

test('el telin soluna geçse de uçlar soldan sağa sıralı kalır', () => {
  const d = kurulu();
  for (let i = 0; i < 3; i++) d.kare(el('sol', 400, 300, { tut: true }), el('sag', 600, 300, { tut: true }));
  for (let x = 600; x > 100; x -= 50) d.kare(el('sol', 400, 300, { tut: true }), el('sag', x, 300, { tut: true }));
  d.kare(el('sol', 400, 300), el('sag', 150, 300));
  assert.ok(d.alan.teller[0].a.x < d.alan.teller[0].b.x);
});

test('hızlı geçen parmak bir kez çalar, yavaş geçen çalmaz', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  const tek = (y) => el('sol', 0, 0, { uclar: [null, { x: 550, y }, null, null, null] });
  for (let y = 240; y <= 360; y += 30) d.kare(tek(y)); // 900 px/sn, 80 px avuç: 11 avuç/sn
  assert.equal(d.say('calindi'), 1);
  assert.ok(Math.abs(d.son('calindi').yer - 0.5) < 0.02);
  d.bekle(1);
  for (let y = 360; y >= 240; y -= 4) d.kare(tek(y)); // 120 px/sn
  assert.equal(d.say('calindi'), 1, 'yavaş dönüş sessiz');
  for (let y = 240; y <= 360; y += 24) d.kare(tek(y));
  assert.equal(d.say('calindi'), 2);
});

test('geçişi hemen önünde sezer ama iki kez çalmaz; sert vuruş daha şiddetli', () => {
  const vur = (adim) => {
    const d = kurulu();
    telGer(d, 400, 700, 300);
    const y0 = 300 - adim * 2 - 8;
    let ilk = null;
    for (let i = 0; i < 6; i++) {
      d.kare(el('sol', 0, 0, { uclar: [{ x: 500, y: y0 + i * adim }, null, null, null, null] }));
      if (ilk === null && d.say('calindi')) ilk = i;
    }
    assert.equal(d.say('calindi'), 1);
    return { ilk, siddet: d.son('calindi').siddet };
  };
  const hafif = vur(14);
  const sert = vur(40);
  assert.ok(sert.siddet > hafif.siddet + 0.2, JSON.stringify([hafif, sert]));
  assert.equal(sert.ilk, 2, 'tele 8 piksel kala, geçilmeden bir kare önce çalmalı');
});

test('teli geçip sıradaki telin önünde duran parmak yalnız geçtiği teli çalar', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  telGer(d, 400, 720, 380);
  d.olay.length = 0;
  for (const y of [240, 262, 322, 352, 364, 368, 366]) d.kare(el('sol', 0, 0, { uclar: [{ x: 550, y }, null, null, null, null] }));
  assert.equal(d.say('calindi'), 1);
  assert.equal(Math.round(d.son('calindi').y), 300);
});

test('ekranda çok hızlı ya da yavaş kayan parmak da çalar', () => {
  for (const adim of [4, 400]) {
    const d = kurulu();
    telGer(d, 400, 700, 300);
    for (let y = 280 - adim; y < 320 + adim * 2; y += adim) d.kare({ ...el('fare', 0, 0, { boy: 55, uclar: [null, { x: 550, y }, null, null, null] }), kesin: true });
    assert.equal(d.say('calindi'), 1, `adım ${adim}`);
  }
});

test('takip şaştığında el tel çalmaz', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  d.kare(el('sol', 550, 260));
  d.kare({ ...el('sol', 550, 340), sasti: true });
  assert.equal(d.say('calindi'), 0);
});

test('anlık, istemsiz tutuş teli değiştirmez', () => {
  const d = kurulu();
  const tel = telGer(d, 400, 700, 300);
  const nota = tel.nota;
  d.kare(el('sol', 700, 300, { tut: true }));
  d.kare(el('sol', 640, 300, { tut: true }));
  d.kare(el('sol', 640, 300));
  assert.equal(tel.nota, nota);
  assert.equal(Math.round(tel.b.x), 700);
});

test('eski telin gövdesine denk gelen el yeni tel kurmaya engel olmaz', () => {
  const d = kurulu();
  const eski = telGer(d, 300, 700, 300);
  for (let i = 0; i < 3; i++) d.kare(el('sol', 450, 306, { tut: true }));
  for (let i = 0; i < 4; i++) d.kare(el('sol', 452, 308, { tut: true }), el('sag', 800, 420, { tut: true }));
  assert.equal(d.alan.teller.length, 2);
  assert.deepEqual([eski.a.x, eski.a.y, eski.b.x, eski.b.y].map(Math.round), [300, 300, 700, 300]);
});

test('takip bir an sıçrarsa tel çalmaz', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  const tek = (y) => el('sol', 0, 0, { uclar: [{ x: 550, y }, null, null, null, null] });
  d.kare(tek(80));
  d.kare(tek(600));
  d.kare(tek(80));
  assert.equal(d.say('calindi'), 0);
});

test('telin dışından geçen parmak çalmaz', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  for (let y = 200; y <= 400; y += 30) d.kare(el('sol', 0, 0, { uclar: [{ x: 760, y }, null, null, null, null] }));
  assert.equal(d.say('calindi'), 0);
});

test('ucundan tutup çekince notası değişir, diğer uç yerinde kalır', () => {
  const d = kurulu();
  const tel = telGer(d, 400, 700, 300);
  const ilk = tel.nota;
  for (let x = 700; x <= 820; x += 20) d.kare(el('sag', x, 300, { tut: true }));
  for (let i = 0; i < 12; i++) d.kare(el('sag', 820, 300, { tut: true }));
  d.kare(el('sag', 820, 300));
  assert.equal(d.alan.teller.length, 1);
  assert.ok(tel.nota < ilk, 'uzayan tel pesleşir');
  assert.ok(Math.abs(tel.a.x - 400) < 1 && Math.abs(tel.b.x - 820) < 2);
  assert.equal(d.say('birakildi'), 2);
});

test('bırakırken parmakların açılması ucu kaydırmaz', () => {
  const d = kurulu();
  for (let i = 0; i < 4; i++) d.kare(el('sol', 400, 300, { tut: true }), el('sag', 700, 300, { tut: true }));
  d.kare(el('sol', 380, 330, { birak: { x: 400, y: 300 } }), el('sag', 720, 260, { birak: { x: 700, y: 300 } }));
  const tel = d.alan.teller[0];
  assert.deepEqual([tel.a.x, tel.a.y, tel.b.x, tel.b.y], [400, 300, 700, 300]);
});

test('iki uç birleşince tel silinir, geri al getirir', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  for (let x = 700; x >= 420; x -= 20) d.kare(el('sag', x, 300, { tut: true }));
  for (let i = 0; i < 12; i++) d.kare(el('sag', 410, 300, { tut: true }));
  assert.ok(d.alan.teller[0].kisa);
  d.kare(el('sag', 410, 300));
  assert.equal(d.alan.teller.length, 0);
  assert.equal(d.say('silindi'), 1);
  assert.ok(d.alan.geriAl());
  assert.equal(d.alan.teller.length, 1);
  assert.ok(Math.abs(d.alan.teller[0].b.x - 700) < 1);
});

test('gövdesinden tutulan tel notası değişmeden taşınır', () => {
  const d = kurulu();
  const tel = telGer(d, 300, 800, 300);
  const ilk = tel.nota;
  for (let i = 0; i < 12; i++) d.kare(el('sag', 550, 300, { tut: true }));
  for (let y = 300; y <= 400; y += 20) d.kare(el('sag', 550, y, { tut: true }));
  d.kare(el('sag', 550, 400));
  assert.equal(tel.nota, ilk);
  assert.ok(Math.abs(tel.a.y - 400) < 1 && Math.abs(tel.b.y - 400) < 1);
});

test('çalarken gövde üstünde kıvrılan el teli götürmez', () => {
  const d = kurulu();
  const tel = telGer(d, 300, 800, 300);
  for (let y = 300; y <= 420; y += 15) d.kare(el('sag', 550, y, { tut: true }));
  d.kare(el('sag', 550, 420));
  assert.equal(Math.round(tel.a.y), 300);
  assert.equal(tel.tutan.govde, null);
});

test('ilk el açılınca tel biter: öteki el inerken sürüklemez, yerinde durursa ucu yine tutar', () => {
  const ger = () => {
    const d = kurulu();
    for (let i = 0; i < 6; i++) d.kare(el('sol', 400, 300, { tut: true }), el('sag', 700, 300, { tut: true }));
    d.kare(el('sol', 400, 300), el('sag', 700, 300, { tut: true }));
    return d;
  };
  let d = ger();
  for (let y = 320; y < 600; y += 40) d.kare(el('sag', 700, y, { tut: true }));
  assert.equal(Math.round(d.alan.teller[0].b.y), 300);
  d = ger();
  for (let i = 0; i < 13; i++) d.kare(el('sag', 702, 300, { tut: true }));
  for (let x = 710; x <= 800; x += 15) d.kare(el('sag', x, 300, { tut: true }));
  assert.ok(d.alan.teller[0].b.x > 780);
});

test('gerilirken bir an açık görünen el germeyi bitirmez', () => {
  const d = kurulu();
  for (let i = 0; i < 6; i++) d.kare(el('sol', 400, 300, { tut: true }), el('sag', 700, 300, { tut: true }));
  d.kare(el('sol', 400, 300), el('sag', 705, 300, { tut: true }));
  for (let i = 0; i < 6; i++) d.kare(el('sol', 398 - i * 8, 300, { tut: true }), el('sag', 710 + i * 10, 300, { tut: true }));
  const [tel] = d.alan.teller;
  assert.equal(d.alan.teller.length, 1);
  assert.ok(tel.b.x > 740 && tel.a.x < 375, JSON.stringify([tel.a, tel.b]));
});

test('el bir an kaybolursa tel elde kalır, uzun kaybolursa bırakılır', () => {
  const d = kurulu();
  for (let i = 0; i < 4; i++) d.kare(el('sol', 400, 300, { tut: true }), el('sag', 700, 300, { tut: true }));
  for (let i = 0; i < 5; i++) d.kare(el('sol', 400, 300, { tut: true }));
  d.kare(el('sol', 400, 300, { tut: true }), el('sag', 720, 300, { tut: true }));
  assert.equal(d.say('birakildi'), 0);
  for (let i = 0; i < 20; i++) d.kare();
  assert.equal(d.say('birakildi'), 1);
  assert.equal(d.alan.teller.length, 1);
});

test('tutan el, tuttuğu teli ve komşularını çalmaz', () => {
  const d = kurulu();
  telGer(d, 400, 700, 300);
  telGer(d, 400, 700, 420);
  for (let i = 0; i < 3; i++) d.kare(el('sag', 700, 300, { tut: true }));
  for (let y = 300; y <= 500; y += 40) d.kare(el('sag', 700, y, { tut: true }));
  assert.equal(d.say('calindi'), 0);
});

test('aynı elin beş parmağı bir geçişte teli bir kez çalar', () => {
  const d = kurulu();
  telGer(d, 400, 800, 300);
  for (let i = 0; i < 9; i++) d.kare(el('sol', 0, 0, { uclar: [0, 1, 2, 3, 4].map((k) => ({ x: 480 + k * 30, y: 200 + i * 30 - k * 12 })) }));
  assert.equal(d.say('calindi'), 1);
});

test('hazır dizilimler ekrana sığar, boyları notalarıyla tutarlıdır', () => {
  for (const [W, H] of [[1280, 720], [390, 844], [820, 1180], [1920, 1080]]) {
    const alan = new TelAlani();
    alan.yenidenBoyutla(W, H);
    for (const ad of ['video', 'major', 'pentatonik', 'hicaz']) {
      alan.hazirKur(ad);
      assert.equal(alan.teller.length, 8);
      for (const t of alan.teller) {
        assert.ok(t.a.x >= 0 && t.b.x <= W && t.a.x < t.b.x, `${ad} ${W}x${H} ${notaAdi(t.nota)} ${t.a.x}..${t.b.x}`);
        assert.ok(Math.abs(boydanNota(alan.boy(t), alan.olcek) - t.nota) < 0.6, `${ad} ${W}x${H} ${notaAdi(t.nota)}: ${boydanNota(alan.boy(t), alan.olcek)}`);
      }
    }
  }
});

test('kaydedilen dizilim başka ekran boyunda da geri yüklenir', () => {
  const alan = new TelAlani();
  alan.hazirKur('video');
  const kayit = JSON.parse(JSON.stringify(alan.durum()));
  const diger = new TelAlani();
  diger.yenidenBoyutla(390, 844);
  diger.yukle([...kayit, 'bozuk', [1, 2, null, 3, 4]]);
  assert.equal(diger.teller.length, 8);
  assert.deepEqual(diger.durum(), kayit);
});

test('titreşim uçlarda sıfırdır ve söner', () => {
  const alan = new TelAlani();
  alan.hazirKur('video');
  const tel = alan.teller[4];
  alan.cal(tel, { yer: 0.3, siddet: 1, yon: 1, t: 10 });
  assert.ok(Math.abs(sapma(tel, 0, 10)) < 1e-6 && Math.abs(sapma(tel, 1, 10)) < 1e-4);
  assert.ok(Math.abs(sapma(tel, 0.3, 10)) > 5);
  assert.ok(Math.abs(sapma(tel, 0.3, 12.5)) < 0.5);
  assert.equal(sapma(tel, 0.3, 20), 0);
});

// Bilek, sonra her parmak kökten uca dört nokta. acik: o parmak düz mü?
function elNoktalari(acik) {
  const p = [{ x: 0, y: 0 }];
  // başparmak açıkken yana uzanır, kapalıyken işaret parmağının köküne yaslanır
  p.push({ x: 25, y: -20 }, { x: 45, y: -45 }, ...(acik[0] ? [{ x: 65, y: -65 }, { x: 85, y: -85 }] : [{ x: 45, y: -70 }, { x: 35, y: -90 }]));
  for (let i = 1; i < 5; i++) {
    const x = 27 - (i - 1) * 20;
    p.push({ x, y: -98 }, { x, y: -140 }, ...(acik[i] ? [{ x, y: -168 }, { x, y: -192 }] : [{ x, y: -122 }, { x, y: -100 }]));
  }
  return p;
}

test('yalnız işaret parmağı uzatılınca öteki parmaklar kapalı sayılır', () => {
  assert.deepEqual(kapaliParmaklar(elNoktalari([1, 1, 1, 1, 1])), [false, false, false, false, false]);
  assert.deepEqual(kapaliParmaklar(elNoktalari([0, 1, 0, 0, 0])), [true, false, true, true, true]);
});

test('avuca kıvrılmış parmak telin üstünden geçse de çalmaz', () => {
  for (const [kapali, beklenen] of [[false, 1], [true, 0]]) {
    const d = kurulu();
    d.alan.yukle([[0.3, 0.5, 0.6, 0.5, 76]]);
    for (let i = 0; i < 9; i++) {
      const e = el('sol', 0, 0, { uclar: [null, null, { x: 520, y: 200 + i * 30 }, null, null] });
      d.kare({ ...e, kapali: [false, false, kapali, false, false] });
    }
    assert.equal(d.say('calindi'), beklenen);
  }
});
