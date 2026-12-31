// Tel mantığı: kurma, akort, taşıma, çalma, silme.
// Ekrandan ve sesten habersizdir; olup biteni olay olarak bildirir.
//
// Girdi (her takip karesinde): eller = [{
//   id, boy,                       // avuç uzunluğu, piksel
//   uclar: [p0..p4],               // başparmak, işaret, orta, yüzük, serçe ucu; null olabilir
//   kapali: [k0..k4],              // avuca kıvrılmış parmaklar: çalmaz
//   tut: { var, x, y, birak, siki }, // başparmak + işaret birleşik mi, nerede; birak: açılmadan önceki yer;
//                                  // siki: şu an gerçekten değiyorlar
//   sasti,                         // takip bu eli bir an şaşırdı: çalma sayılmaz
//   kesin,                         // fare ya da dokunma: niyet belli, beklemeden tutar, yavaş geçişte de çalar
// }]

import { HAZIRLAR, EN_KISA, boydanNota, enYakin, notadanBoy, olcekHesapla } from './nota.js';

const sinirla = (x, a, b) => Math.min(b, Math.max(a, x));
const uzaklik = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);

// pq ile ab doğru parçaları kesişiyor mu?
const kesisir = (p, q, a, b) => {
  const yan = (u, v, w) => (v.x - u.x) * (w.y - u.y) - (v.y - u.y) * (w.x - u.x);
  return yan(a, b, p) * yan(a, b, q) < 0 && yan(p, q, a) * yan(p, q, b) < 0;
};

// Hızlar "avuç boyu / saniye" cinsinden: kameraya uzaklıktan etkilenmez.
export const CALMA_ESIGI = 2.2; // bundan yavaş geçen parmak teli çalmaz
const TAM_HIZ = 14;
const DOKUNMA = [0.4, 40]; // aynı iki sınır, fare ve dokunma için
const SICRAMA = 50; // insan eli bu kadar hızlı değil: takip bir an şaşmıştır
// Parmak tele çok yakınsa ve hızla ona gidiyorsa bir sonraki kareyi beklemeden çal.
// Payı dar: parmaklar telin hemen önünde durabilir.
const ONGORU = 0.02; // sn
const ONGORU_YOL = 0.16; // avuç boyu
const TEL_DINLENME = 0.07; // aynı tel bu süre içinde ikinci kez çalınmaz
const EL_DINLENME = 0.13; // aynı elin peşinden gelen parmakları için
const YANLIS_TUTUS = 0.2; // bundan kısa tutuş istemsizdir: tel eski hâline döner
const BEKLEME = 0.35; // çalarken kıvrılan parmaklar teli götürmesin: gövdeden tutmak için durmak gerekir
const ALISMA = 0.12; // kadraja yeni giren elin ilk karelerinde noktalar oturana dek çalma sayılmaz
const YENIDEN = 0.4; // yeni tel gerilirken bir an açılan el bu süre içinde kapanırsa germe sürer
export const EN_COK_TEL = 20;
export const KIP = 4; // titreşim kipi sayısı

export class TelAlani {
  constructor() {
    this.teller = [];
    this.eller = new Map();
    this.parmaklar = new Map();
    this.geri = [];
    this.W = 1280;
    this.H = 720;
    this.dizi = 'kromatik';
    this.kok = 0;
    this._id = 0;
    this._dinleyen = {};
  }

  dinle(ad, f) {
    (this._dinleyen[ad] ??= []).push(f);
    return this;
  }

  _bildir(ad, veri) {
    for (const f of this._dinleyen[ad] || []) f(veri);
  }

  get olcek() {
    return olcekHesapla(this.W, this.H);
  }

  yenidenBoyutla(W, H) {
    const kx = W / this.W;
    const ky = H / this.H;
    for (const tel of this.teller) {
      for (const uc of [tel.a, tel.b]) {
        uc.x *= kx;
        uc.y *= ky;
      }
    }
    this.W = W;
    this.H = H;
    this.parmaklar.clear();
  }

  // ---------------------------------------------------------------- dizilim

  _telYap(a, b, nota) {
    return {
      id: ++this._id,
      a: { ...a },
      b: { ...b },
      nota,
      ham: nota, // diziye oturtulmadan önceki ses
      tutan: { a: null, b: null, govde: null },
      yeni: false,
      kisa: false,
      sonCalma: -99,
      sonEl: null,
      siddet: 0,
      kipler: new Float32Array(KIP),
      vurusYeri: 0.5,
      dogum: -99,
    };
  }

  boy(tel) {
    return uzaklik(tel.a, tel.b);
  }

  durum() {
    return this.teller
      .filter((t) => !t.yeni && t.nota !== null)
      .map((t) => [t.a.x / this.W, t.a.y / this.H, t.b.x / this.W, t.b.y / this.H, t.nota].map((n) => +n.toFixed(4)));
  }

  yukle(durum) {
    this._elleriBosalt();
    this.teller = durum
      .filter((d) => Array.isArray(d) && d.length === 5 && d.every(Number.isFinite))
      .slice(0, EN_COK_TEL)
      .map(([ax, ay, bx, by, nota]) =>
        this._telYap({ x: ax * this.W, y: ay * this.H }, { x: bx * this.W, y: by * this.H }, Math.round(nota)),
      );
  }

  _hatirla() {
    this.geri.push(this.durum());
    if (this.geri.length > 40) this.geri.shift();
  }

  geriAl() {
    const simdiki = JSON.stringify(this.durum());
    while (this.geri.length) {
      const onceki = this.geri.pop();
      if (JSON.stringify(onceki) === simdiki) continue;
      this.yukle(onceki);
      this._bildir('degisti');
      return true;
    }
    return false;
  }

  // Dizi ya da kök değişince teller en yakın sese oturur.
  diziSec(dizi, kok) {
    this.dizi = dizi;
    this.kok = kok;
    for (const tel of this.teller) if (tel.nota !== null) tel.nota = enYakin(tel.ham, dizi, kok);
    this._bildir('degisti');
  }

  temizle() {
    if (!this.teller.length) return;
    this._hatirla();
    const giden = this.teller;
    this._elleriBosalt();
    this.teller = [];
    this._bildir('temizlendi', { teller: giden });
    this._bildir('degisti');
  }

  hazirKur(ad, t = 0) {
    const hazir = HAZIRLAR[ad];
    this._hatirla();
    this._elleriBosalt();
    const dik = this.H > this.W;
    const satir = dik ? [0.2, 0.31, 0.43, 0.56] : this.H < 460 ? [0.25, 0.36, 0.49, 0.65] : [0.2, 0.325, 0.47, 0.645];
    const kur = (nota, i, yon) => {
      const boy = notadanBoy(nota, this.olcek);
      const ic = this.W * (0.5 + yon * (dik ? 0.03 : 0.045)) + (yon < 0 ? -this.W * (dik ? 0 : 0.09) : 0);
      const dis = sinirla(ic + yon * boy, this.W * 0.015, this.W * 0.985);
      const y = this.H * satir[i];
      const egim = yon < 0 ? boy * 0.05 : 0;
      const p = { x: ic, y: y - egim };
      const q = { x: dis, y: y + egim };
      const tel = yon < 0 ? this._telYap(q, p, nota) : this._telYap(p, q, nota);
      tel.dogum = t + i * 0.07 + (yon > 0 ? 0.04 : 0);
      return tel;
    };
    this.teller = [...hazir.sol.map((n, i) => kur(n, i, -1)), ...hazir.sag.map((n, i) => kur(n, i, 1))];
    this._bildir('degisti');
  }

  _elleriBosalt() {
    for (const k of this.eller.values()) {
      k.tutuyor = null;
      k.bos = false;
    }
    for (const tel of this.teller) tel.tutan = { a: null, b: null, govde: null };
  }

  // ---------------------------------------------------------------- takip karesi

  guncelle(eller, t) {
    const gorulen = new Set();
    for (const el of eller) {
      gorulen.add(el.id);
      let k = this.eller.get(el.id);
      if (!k) {
        k = { id: el.id, ilk: t, tutVar: false, tutBasi: 0, bos: false, tutuyor: null, birakti: -9, birakilan: null, biten: null };
        this.eller.set(el.id, k);
      }
      k.el = el;
      k.son = t;
      if (el.tut.var && !k.tutVar) this._tutmaBasla(k, t);
      else if (!el.tut.var && k.tutVar) this._birak(k, t);
      k.tutVar = el.tut.var;
    }

    // Kısa süre gözden kaçan el telini bırakmaz; uzarsa bırakır.
    for (const [id, k] of this.eller) {
      if (gorulen.has(id) || t - k.son < 0.35) continue;
      if (k.tutVar) this._birak(k, t);
      this.eller.delete(id);
    }

    // Boşta tutan iki el: arada yeni tel. Ellerden biri başka bir telin gövdesine
    // denk gelmişse o tel yerine döner, yeni tel yine kurulur.
    const hazir = [...this.eller.values()].filter((k) => k.tutVar && gorulen.has(k.id) && t - k.tutBasi > 0.05);
    const bos = hazir.filter((k) => k.bos);
    if (bos.length === 1) {
      const k = hazir.find((d) => d.tutuyor?.uc === 'govde' && uzaklik(d.tutuyor.tel.a, d.eski.a) < 0.4 * d.el.boy);
      if (k) {
        this._eskiyeDon(k);
        k.tutuyor.tel.tutan.govde = null;
        k.tutuyor = null;
        bos.push(k);
      }
    }
    if (bos.length >= 2 && this.teller.length < EN_COK_TEL) this._kur(bos[0], bos[1], t);
    else
      for (const k of bos) {
        const { x, y } = k.el.tut;
        if (k.el.tut.siki === false || t - k.tutBasi < BEKLEME || uzaklik(k.tutYeri, { x, y }) > 0.35 * k.el.boy) continue;
        const iyi = this.bul(x, y, this.erim(k.el.boy));
        if (iyi) this._tut(k, iyi);
      }

    for (const k of this.eller.values()) if (k.tutuyor && gorulen.has(k.id)) this._tasi(k, t);

    for (const el of eller) this._parmaklar(el, this.eller.get(el.id), t);
    for (const [ad, p] of this.parmaklar) if (t - p.t > 0.4) this.parmaklar.delete(ad);
  }

  // Tutma erimi: elin boyuna göre, piksel
  erim(boy) {
    return sinirla(boy * 0.5, 22, this.H * 0.13);
  }

  // (x, y) yakınında tutulabilecek tel ucu ya da (govde açıksa) gövdesi
  bul(x, y, erim, govde = true) {
    let iyi = null;
    let fark = erim;
    for (const tel of this.teller) {
      for (const uc of ['a', 'b']) {
        if (tel.tutan[uc] !== null || tel.tutan.govde !== null) continue;
        const f = uzaklik(tel[uc], { x, y });
        if (f < fark) {
          fark = f;
          iyi = { tel, uc };
        }
      }
    }
    if (iyi || !govde) return iyi;
    // Ucu değil gövdesi tutulursa tel notası değişmeden taşınır.
    fark = erim * 0.45;
    for (const tel of this.teller) {
      if (tel.tutan.a !== null || tel.tutan.b !== null || tel.tutan.govde !== null) continue;
      const L = this.boy(tel);
      if (L < erim * 2.2) continue;
      const s = sinirla(((x - tel.a.x) * (tel.b.x - tel.a.x) + (y - tel.a.y) * (tel.b.y - tel.a.y)) / (L * L), 0, 1);
      const f = Math.hypot(tel.a.x + (tel.b.x - tel.a.x) * s - x, tel.a.y + (tel.b.y - tel.a.y) * s - y);
      if (f < fark) {
        fark = f;
        iyi = { tel, uc: 'govde' };
      }
    }
    return iyi;
  }

  _tutmaBasla(k, t) {
    const { x, y } = k.el.tut;
    k.tutBasi = t;
    k.tutYeri = { x, y };
    k.bos = false;
    k.tutuyor = null;
    k.biten = null;
    const iyi = this.bul(x, y, this.erim(k.el.boy), !!k.el.kesin);
    if (!iyi) {
      k.bos = true;
      return;
    }
    this._tut(k, iyi);
    // Germe sürerken el bir an açık göründüyse öteki uç da eline döner.
    const { bitis } = iyi.tel;
    if (bitis && bitis.acan === k.id && t - bitis.t < YENIDEN) {
      const k2 = this.eller.get(bitis.oteki);
      if (k2?.tutVar && k2.biten === iyi.tel.id && iyi.tel.tutan[bitis.uc] === null) {
        this._tut(k2, { tel: iyi.tel, uc: bitis.uc });
        iyi.tel.yeni = true;
      }
    }
    iyi.tel.bitis = null;
  }

  _tut(k, iyi) {
    const { x, y } = k.el.tut;
    this._hatirla();
    k.bos = false;
    iyi.tel.tutan[iyi.uc] = k.id;
    k.tutuyor = iyi;
    k.eski = { a: { ...iyi.tel.a }, b: { ...iyi.tel.b }, nota: iyi.tel.nota, ham: iyi.tel.ham };
    k.kayma = iyi.uc === 'govde' ? null : { x: iyi.tel[iyi.uc].x - x, y: iyi.tel[iyi.uc].y - y };
    k.tasimaSon = { x, y };
    this._bildir('tutuldu', { tel: iyi.tel, uc: iyi.uc });
  }

  _kur(k1, k2, t) {
    const [sol, sag] = k1.el.tut.x <= k2.el.tut.x ? [k1, k2] : [k2, k1];
    this._hatirla();
    const tel = this._telYap(sol.el.tut, sag.el.tut, null);
    tel.yeni = true;
    tel.dogum = t;
    tel.tutan.a = sol.id;
    tel.tutan.b = sag.id;
    this.teller.push(tel);
    for (const [k, uc] of [
      [sol, 'a'],
      [sag, 'b'],
    ]) {
      k.bos = false;
      k.tutuyor = { tel, uc };
      k.kayma = { x: 0, y: 0 };
      k.tasimaSon = { x: k.el.tut.x, y: k.el.tut.y };
    }
    this._notala(tel);
    this._bildir('geriliyor', { tel });
  }

  _tasi(k, t) {
    const { tel, uc } = k.tutuyor;
    const { x, y } = k.el.tut;
    if (uc === 'govde') {
      const dx = x - k.tasimaSon.x;
      const dy = y - k.tasimaSon.y;
      tel.a.x += dx;
      tel.b.x += dx;
      tel.a.y += dy;
      tel.b.y += dy;
      k.tasimaSon = { x, y };
      return;
    }
    // Uç, parmakların arasına yumuşakça oturur. Fare ya da dokunmada ancak sürüklenince.
    if (!k.el.kesin || uzaklik(k.tasimaSon, { x, y }) > 1) {
      k.kayma.x *= 0.7;
      k.kayma.y *= 0.7;
    }
    k.tasimaSon = { x, y };
    tel[uc].x = sinirla(x + k.kayma.x, 0, this.W);
    tel[uc].y = sinirla(y + k.kayma.y, 0, this.H);
    this._notala(tel, t);
  }

  _notala(tel, t) {
    const boy = this.boy(tel);
    tel.kisa = boy < EN_KISA * this.olcek;
    if (tel.kisa) return;
    tel.ham = boydanNota(boy, this.olcek);
    const nota = enYakin(tel.ham, this.dizi, this.kok, tel.nota);
    if (nota === tel.nota) return;
    const onceki = tel.nota;
    tel.nota = nota;
    this._bildir('nota', { tel, onceki, t });
  }

  _eskiyeDon(k) {
    const { tel } = k.tutuyor;
    tel.a = { ...k.eski.a };
    tel.b = { ...k.eski.b };
    tel.ham = k.eski.ham;
    tel.kisa = false;
    if (tel.nota !== k.eski.nota) {
      const onceki = tel.nota;
      tel.nota = k.eski.nota;
      this._bildir('nota', { tel, onceki });
    }
  }

  _birak(k, t) {
    const tuttugu = k.tutuyor;
    k.bos = false;
    k.tutuyor = null;
    k.birakti = t;
    k.birakilan = tuttugu ? tuttugu.tel.id : k.biten;
    k.biten = null;
    if (!tuttugu) return;
    const { tel, uc } = tuttugu;
    const kisaTutus = t - k.tutBasi < YANLIS_TUTUS && !tel.yeni;
    if (kisaTutus) {
      k.tutuyor = tuttugu;
      this._eskiyeDon(k);
      k.tutuyor = null;
    } else if (uc !== 'govde' && k.el.tut.birak) {
      // Parmaklar açılırken orta nokta kayar; tel açılmadan önceki yerinde kalsın.
      tel[uc].x = sinirla(k.el.tut.birak.x, 0, this.W);
      tel[uc].y = sinirla(k.el.tut.birak.y, 0, this.H);
      this._notala(tel, t);
    }
    tel.tutan[uc] = null;
    // Yeni tel, ellerden ilki açılınca biter: öteki el inerken onu peşinden sürüklemesin.
    // Yerinde durup tutmayı sürdürürse ucu yeniden eline gelir.
    const uc2 = uc === 'a' ? 'b' : 'a';
    const k2 = tel.yeni && this.eller.get(tel.tutan[uc2]);
    if (k2) {
      tel.tutan[uc2] = null;
      tel.bitis = { t, acan: k.id, oteki: k2.id, uc: uc2 };
      k2.tutuyor = null;
      k2.biten = tel.id;
      k2.bos = true;
      k2.tutBasi = t;
      k2.tutYeri = { x: k2.el.tut.x, y: k2.el.tut.y };
    }
    if (tel.tutan.a !== null || tel.tutan.b !== null || tel.tutan.govde !== null) return;

    if (tel.kisa || tel.nota === null) {
      this.teller = this.teller.filter((d) => d !== tel);
      if (tel.nota !== null) this._bildir('silindi', { tel });
      this._bildir('degisti');
      return;
    }
    if (tel.a.x > tel.b.x) [tel.a, tel.b] = [tel.b, tel.a];
    const yeni = tel.yeni;
    tel.yeni = false;
    this._bildir('birakildi', { tel, yeni, uc });
    this._bildir('degisti');
  }

  // ---------------------------------------------------------------- çalma

  _parmaklar(el, k, t) {
    const sus = el.tut.var || el.sasti || t - k.birakti < 0.12 || (!el.kesin && t - k.ilk < ALISMA);
    for (let i = 0; i < 5; i++) {
      const u = el.uclar[i];
      const ad = el.id + ':' + i;
      if (!u) {
        this.parmaklar.delete(ad);
        continue;
      }
      const p = this.parmaklar.get(ad);
      if (!p || t - p.t > 0.25) {
        this.parmaklar.set(ad, { x: u.x, y: u.y, t, tetik: new Map() });
        continue;
      }
      const dt = Math.max(t - p.t, 1 / 240);
      if (!sus && !el.kapali?.[i]) {
        const calinabilir = this.teller.filter(
          (tel) =>
            tel.nota !== null &&
            !tel.kisa &&
            tel.tutan.a !== el.id &&
            tel.tutan.b !== el.id &&
            tel.tutan.govde !== el.id &&
            !(k.birakilan === tel.id && t - k.birakti < 0.4),
        );
        // Bu karede gerçekten geçilen tel varsa sıradaki tel için öngörü yapılmaz.
        const gecti = calinabilir.some((tel) => kesisir(p, u, tel.a, tel.b));
        for (const tel of calinabilir) this._gecisBak(tel, el, i, p, u, dt, t, gecti);
      }
      p.x = u.x;
      p.y = u.y;
      p.t = t;
    }
  }

  _gecisBak(tel, el, parmak, p, u, dt, t, gecti) {
    const { a, b } = tel;
    const L = this.boy(tel) || 1;
    const ux = (b.x - a.x) / L;
    const uy = (b.y - a.y) / L;
    const d0 = ux * (p.y - a.y) - uy * (p.x - a.x);
    const d1 = ux * (u.y - a.y) - uy * (u.x - a.x);
    const dikHiz = (d1 - d0) / dt;
    const hiz = Math.abs(dikHiz) / el.boy;
    const [enAz, tam] = el.kesin ? DOKUNMA : [CALMA_ESIGI, TAM_HIZ];
    if (hiz < enAz || (hiz > SICRAMA && !el.kesin)) return;

    let gx;
    let gy;
    if ((d0 <= 0 && d1 > 0) || (d0 >= 0 && d1 < 0)) {
      const o = d0 / (d0 - d1);
      gx = p.x + (u.x - p.x) * o;
      gy = p.y + (u.y - p.y) * o;
    } else if (!gecti && d1 * dikHiz < 0 && hiz > CALMA_ESIGI * 2 && -d1 / dikHiz < ONGORU && Math.abs(d1) < ONGORU_YOL * el.boy) {
      const kalan = -d1 / dikHiz;
      gx = u.x + ((u.x - p.x) / dt) * kalan;
      gy = u.y + ((u.y - p.y) / dt) * kalan;
    } else return;

    const s = ((gx - a.x) * ux + (gy - a.y) * uy) / L;
    const pay = (0.16 * el.boy) / L;
    if (s < -pay || s > 1 + pay) return;

    const yon = Math.sign(dikHiz);
    const onceki = p.tetik.get(tel.id);
    if (onceki && onceki.yon === yon && t - onceki.t < 0.16) return;
    p.tetik.set(tel.id, { yon, t });

    const gecen = t - tel.sonCalma;
    if (gecen < TEL_DINLENME || (tel.sonEl === el.id && gecen < EL_DINLENME)) return;

    const siddet = sinirla(((hiz - enAz) / (tam - enAz)) ** 0.75, el.kesin ? 0.25 : 0.12, 1);
    const v = Math.hypot(u.x - p.x, u.y - p.y) || 1;
    this.cal(tel, {
      yer: sinirla(s, 0.04, 0.96),
      siddet,
      yon,
      el: el.id,
      parmak,
      x: a.x + (b.x - a.x) * sinirla(s, 0, 1),
      y: a.y + (b.y - a.y) * sinirla(s, 0, 1),
      gidis: { x: (u.x - p.x) / v, y: (u.y - p.y) / v },
      t,
    });
  }

  cal(tel, vurus) {
    const { yer, siddet, yon, t } = vurus;
    tel.sonCalma = t;
    tel.sonEl = vurus.el ?? null;
    tel.siddet = siddet;
    tel.vurusYeri = yer;
    // Bir noktasından çekilip bırakılan telin kip genlikleri
    const h = Math.min(this.H * (0.014 + 0.034 * siddet), this.boy(tel) * 0.13) * yon;
    for (let n = 1; n <= KIP; n++) {
      tel.kipler[n - 1] = ((2 * h) / (n * n * Math.PI * Math.PI * yer * (1 - yer))) * Math.sin(n * Math.PI * yer);
    }
    this._bildir('calindi', { tel, ...vurus });
  }
}

// Telin s noktasındaki (0..1) dik sapması; faz hayalet çizgiler için.
export function sapma(tel, s, t, faz = 0) {
  const g = t - tel.sonCalma;
  if (g < 0 || g > 3.2) return 0;
  let y = 0;
  for (let n = 1; n <= KIP; n++) {
    y += tel.kipler[n - 1] * Math.sin(n * Math.PI * s) * Math.cos(2 * Math.PI * 7.5 * n * g + faz) * Math.exp(-g * (1.5 + 1.3 * n));
  }
  return y;
}
