// Etkileşim: eller, yüz ve fare/dokunma -> kafatasının duruşu, kesme düzlemleri, çerçeve, kutu.
// Çizim bilmez; sahne.js ve hud.js buradaki durumu okur.

import { Durus, bir, boy, capraz, cik, ekle, ic, kar, kis, olc, qBir, qCarp, qDon, qEksen, qEksenler, qKar, vkar, yaklas, yum } from './mat.js';
import { KUTU } from './sahne.js';

export const GORUNUMLER = ['MR görünümü', 'Beyin bölgeleri', 'Ak ve gri madde', 'Gerçek doku'];
export const EKSENLER = [
  { ad: 'önden', e: 2 },
  { ad: 'yandan', e: 0 },
  { ad: 'üstten', e: 1 },
];
// Kutunun altı yüzü: e eksen, y yön
export const YUZLER = [
  { ad: 'on', e: 2, y: 1 },
  { ad: 'arka', e: 2, y: -1 },
  { ad: 'sol', e: 0, y: 1 },
  { ad: 'sag', e: 0, y: -1 },
  { ad: 'ust', e: 1, y: 1 },
  { ad: 'alt', e: 1, y: -1 },
];
const sinir = (f) => (f.y > 0 ? KUTU.ust[f.e] : -KUTU.alt[f.e]); // n·x = d biçiminde dış sınır
const eksenN = (f) => [0, 1, 2].map((i) => (i === f.e ? f.y : 0));
const YEREL = new Durus([0, -1.6, -46]);
export const ELDE = 1.25; // elde ayrıntılar okunsun diye kafatası biraz büyür

export class Etkilesim {
  constructor({ olay = () => {}, isimler = [] } = {}) {
    this.olay = olay;
    this.isimler = isimler;
    this.gor = this.gor0 = 0;
    this.gec = 1;
    this.sifirla('kamera');
  }

  sifirla(ortam) {
    this.ortam = ortam; // kamera | serbest
    this.mod = ortam === 'serbest' ? 'serbest' : 'bekle';
    this.durus = YEREL.kopya();
    this.opak = 0;
    this.yuz = null;
    this.yuzAn = -9;
    this.kol = new Map();
    this.tasiyan = null;
    this.cerceve = { acik: false, g: 0, a: [0, 0], b: [0, 0], tutan: [false, false] };
    this.surgu = { s: 0, ss: 0, hiz: 0, eksen: 0, yon: 1, tutan: null, g: 0 };
    this.tarama = { g: 0, n: [0, 0, 1], d: 0, m: [0, 0, 0], q: qBir, el: null, yon: 1 };
    this.kutu = { acik: false, g: 0, d: YUZLER.map(sinir), hedef: YUZLER.map(sinir), etkin: -1, tutan: null, son: 0 };
    this.donme = { yatay: 0.5, dikey: 0.06, vy: 0, vd: 0, uzak: 1, son: -99 };
    this.imlecler = new Map();
    this.basAn = {};
    this.etiketler = [];
    this.duzlemler = [];
    this.kesik = false;
    this._etiketAn = -9;
    this.dt = 0;
  }

  // Denetimlerin ekrandaki yeri. pay: güvenli alan boşlukları
  yerlestir(W, H, pay = {}) {
    const dik = pay.dik ?? H > W;
    const u = kis(Math.min(W, H) / 720, 0.66, 1.6);
    const en = Math.max(52, 64 * u);
    // Kamerada sürgüyü tutan el de görüntünün içinde kalmalı. pay.gor: görüntünün ekranın sağından taşan bölümü
    const elPayi = pay.gor === undefined ? 0 : Math.min(H, W * 1.5) * 0.17 - pay.gor - en / 2;
    const sag = W - Math.max((pay.sag || 0) + (dik ? 14 : Math.max(18, W * 0.034)), elPayi) - en;
    const ust = dik ? Math.max(H * 0.17, (pay.ust || 0) + 84) : Math.max(H * 0.17, (pay.ust || 0) + 70);
    const yuk = dik ? Math.min(H * 0.4, 420 * u) : H * 0.47;
    const ara = 12 * u;
    this.ui = {
      u,
      dik,
      W,
      H,
      panel: { x: sag, y: ust, w: en, h: yuk },
      kapat: { x: sag, y: ust, w: en, h: en },
      yol: { x: sag + en / 2, y0: ust + yuk - en * 0.42, y1: ust + en * 1.28 },
      palet: { x: sag, y: ust + yuk + ara, w: en, h: en },
      eksen: { x: sag, y: ust + yuk + ara * 2 + en, w: en, h: en },
    };
    // Kesme kutusu düğmesi (kamerasız kullanımda): en alta, sığmazsa yana
    const y = this.ui.eksen.y + en + ara;
    this.ui.kutu = y + en > H - 8 ? { x: sag - en - ara, y: this.ui.eksen.y, w: en, h: en } : { x: sag, y, w: en, h: en };
  }

  // -------------------------------------------------------------- denetimler

  get surguVar() {
    return this.mod === 'serbest' ? !this.kutu.acik : this.cerceve.acik;
  }
  get kutuDugmeVar() {
    return this.mod === 'serbest' && !this.kutu.acik;
  }
  get kapatVar() {
    return this.kutu.acik || this.cerceve.acik;
  }

  _denetim(x, y, pay) {
    const { ui } = this;
    const icinde = (r) => x > r.x - pay && x < r.x + r.w + pay && y > r.y - pay && y < r.y + r.h + pay;
    const uz = (r) => Math.hypot(x - r.x - r.w / 2, y - r.y - r.h / 2);
    const aday = [];
    if (this.kapatVar && icinde(ui.kapat)) aday.push(['kapat', uz(ui.kapat)]);
    if (icinde(ui.palet)) aday.push(['palet', uz(ui.palet)]);
    if (this.surguVar && icinde(ui.eksen)) aday.push(['eksen', uz(ui.eksen)]);
    if (this.kutuDugmeVar && icinde(ui.kutu)) aday.push(['kutu', uz(ui.kutu)]);
    if (this.surguVar && x > ui.panel.x - pay && x < ui.panel.x + ui.panel.w + pay && y > ui.yol.y1 - pay * 0.5 && y < ui.yol.y0 + pay) aday.push(['surgu', Math.abs(y - this._surguY()) * 0.5]);
    aday.sort((a, b) => a[1] - b[1]);
    return aday[0]?.[0] || null;
  }
  _surguY() {
    return kar(this.ui.yol.y0, this.ui.yol.y1, this.surgu.s);
  }

  palet(yon = 1) {
    this.gor0 = this.gor;
    this.gor = (this.gor + yon + GORUNUMLER.length) % GORUNUMLER.length;
    this.gec = 0;
    this.olay('palet', { gor: this.gor });
  }
  gorunumSec(i) {
    if (i === this.gor) return;
    this.gor0 = this.gor;
    this.gor = i;
    this.gec = 0;
    this.olay('palet', { gor: i });
  }
  eksenDegis(i = (this.surgu.eksen + 1) % 3) {
    this.surgu.eksen = i;
    this._yonSec();
    this.surgu.g = 0;
    if (this.surgu.s < 0.05) this.surgu.s = 0.45;
    this.olay('eksen', { i });
  }
  kapat() {
    if (this.kutu.acik) this.kutuKapat();
    else if (this.cerceve.acik) {
      this.cerceve.acik = false;
      this.surgu.s = 0;
      this.surgu.tutan = null;
      this.olay('cerceveKapandi');
    }
  }
  kutuAc() {
    const k = this.kutu;
    k.acik = true;
    k.an = this.t || 0;
    k.hedef = YUZLER.map(sinir);
    k.d = YUZLER.map(sinir);
    k.etkin = -1;
    if (this.mod === 'serbest' && this.surgu.s > 0.02) {
      // Sürgüdeki kesit kutunun aynı yüzünde sürsün.
      const i = [0, 2, 4][this.surgu.eksen] + (this.surgu.yon < 0 ? 1 : 0);
      k.d[i] = k.hedef[i] = this._surguD();
      k.etkin = i;
    }
    this.olay('kutu', { acik: true });
  }
  kutuKapat() {
    this.kutu.acik = false;
    this.kutu.kapanis = this.t;
    this.kutu.tutan = null;
    if (this.mod === 'serbest') this.surgu.s = 0;
    this.kutu.hedef = YUZLER.map(sinir);
    this.olay('kutu', { acik: false });
  }
  // Kesit bakana yakın taraftan başlar: kesilen yüz hep görünür.
  _yonSec() {
    const { e } = EKSENLER[this.surgu.eksen];
    const goz = this.durus.geri([0, 0, 0])[e];
    this.surgu.yon = goz < [-4, KUTU.alt[1] - 8, -4][e] ? -1 : 1;
  }
  _surguD() {
    const { e } = EKSENLER[this.surgu.eksen];
    return this.surgu.yon > 0 ? kar(KUTU.ust[e], KUTU.alt[e], this.surgu.ss) : kar(-KUTU.alt[e], -KUTU.ust[e], this.surgu.ss);
  }

  // -------------------------------------------------------------- kutu yüzleri

  kose(i, d = this.kutu.d[i]) {
    const f = YUZLER[i];
    const [a, b] = [0, 1, 2].filter((e) => e !== f.e);
    return [[0, 0], [1, 0], [1, 1], [0, 1]].map(([p, q]) => {
      const v = [0, 0, 0];
      v[f.e] = d * f.y;
      v[a] = p ? KUTU.ust[a] : KUTU.alt[a];
      v[b] = q ? KUTU.ust[b] : KUTU.alt[b];
      return v;
    });
  }
  bakan(i) {
    return ic(eksenN(YUZLER[i]), this.durus.geri([0, 0, 0])) > this.kutu.d[i];
  }
  _yuzSec(h) {
    let en = [1e9, 0];
    YUZLER.forEach((f, i) => {
      let puan = Math.abs(h[f.e] * f.y - this.kutu.d[i]);
      for (const e of [0, 1, 2]) if (e !== f.e) puan += 0.7 * Math.max(0, KUTU.alt[e] - h[e], h[e] - KUTU.ust[e]);
      if (!this.bakan(i)) puan += 7;
      if (i === 0) puan -= 1.5;
      if (i === this.kutu.etkin) puan -= 1;
      if (puan < en[0]) en = [puan, i];
    });
    return en[1];
  }
  // Noktanın kutuya uzaklığı (cm), içindeyse 0
  _kutuya(h) {
    return Math.hypot(...[0, 1, 2].map((e) => Math.max(0, KUTU.alt[e] - h[e], h[e] - KUTU.ust[e])));
  }
  _yuzSecEkran(x, y, kam, pay = 30) {
    let en = [pay, -1];
    YUZLER.forEach((f, i) => {
      const k = this.kose(i).map((v) => kam.yansit(this.durus.uygula(v)));
      const oynadi = this.kutu.d[i] < sinir(f) - 0.1;
      if (!this.bakan(i) && !oynadi) return;
      k.forEach((a, j) => {
        const b = k[(j + 1) % 4];
        const l2 = (b.x - a.x) ** 2 + (b.y - a.y) ** 2 || 1;
        const t = kis(((x - a.x) * (b.x - a.x) + (y - a.y) * (b.y - a.y)) / l2);
        const u = Math.hypot(x - a.x - (b.x - a.x) * t, y - a.y - (b.y - a.y) * t) - (i === this.kutu.etkin ? 6 : 0) - (i === 0 ? 3 : 0);
        if (u < en[0]) en = [u, i];
      });
    });
    return en[1];
  }
  // Tutulan noktaya en yakın kenarın ekranda içeriye bakan yönü
  _kenarIci(i, k, kam) {
    const q = this.kose(i).map((v) => kam.yansit(this.durus.uygula(v)));
    const m = { x: q.reduce((a, p) => a + p.x / 4, 0), y: q.reduce((a, p) => a + p.y / 4, 0) };
    let en = [1e9, [0, -1]];
    q.forEach((a, j) => {
      const b = q[(j + 1) % 4];
      const l = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      let n = [-(b.y - a.y) / l, (b.x - a.x) / l];
      if ((m.x - a.x) * n[0] + (m.y - a.y) * n[1] < 0) n = [-n[0], -n[1]];
      const u = Math.abs((k.x0 - a.x) * n[0] + (k.y0 - a.y) * n[1]);
      if (u < en[0]) en = [u, n];
    });
    return en[1];
  }
  _yuzTut(i, k) {
    k.ic = null;
    this.kutu.etkin = i;
    this.kutu.tutan = k.id;
    k.rol = 'yuzey';
    k.d0 = this.kutu.hedef[i];
    this.olay('yuzey', { i });
  }
  _yuzSurukle(k, el, kam) {
    const i = this.kutu.etkin;
    const f = YUZLER[i];
    const n = eksenN(f);
    const m = this.kose(i, this.kutu.d[i]).reduce((a, v) => ekle(a, v, 0.25), [0, 0, 0]);
    const p = this.durus.uygula(m);
    const p2 = this.durus.uygula(ekle(m, n, 4));
    const a = kam.yansit(p);
    const b = kam.yansit(p2);
    const cm = kam.cmPx(a.w);
    const [ux, uy] = [(b.x - a.x) / 4, (b.y - a.y) / 4];
    const l2 = ux * ux + uy * uy;
    const dx = el.x - k.x0;
    const dy = el.y - k.y0;
    // Yüzün ekseni ekranda görünüyorsa o yöne çekilir. Bize bakıyorsa tutulan kenarı içeri çekmek derine keser.
    const yan = yum(Math.sqrt(l2) / cm, 0.2, 0.55);
    k.ic ??= this._kenarIci(i, k, kam);
    let ek = yan * ((dx * ux + dy * uy) / Math.max(l2, cm * cm * 0.05));
    ek -= (1 - yan) * ((dx * k.ic[0] + dy * k.ic[1]) / cm) * 1.5;
    this.kutu.hedef[i] = kis(k.d0 + ek, -(f.y > 0 ? -KUTU.alt[f.e] : KUTU.ust[f.e]) + 0.6, sinir(f));
  }

  // -------------------------------------------------------------- ana adım

  // eller: takip.js'teki süzülmüş eller; yuz: Durus ya da null
  guncelle({ eller = [], yuz = null, kam, t, dt }) {
    this.t = t;
    this.dt = dt;
    if (yuz) {
      this.yuz = yuz;
      this.yuzAn = t;
    }
    const yuzVar = this.yuz && t - this.yuzAn < 0.5;
    this.yuzVar = !!yuzVar;
    const noktalar = [...eller.map((e) => ({ id: e.id, x: e.tut.x, y: e.tut.y, var: e.tut.var, uzam: e.uzam, el: e, boy: e.boy })), ...this.imlecler.values()];
    this.noktalar = noktalar;

    for (const [id, k] of this.kol) if (!noktalar.some((n) => n.id === id) && t - k.t > 0.35) this._birak(k) || this.kol.delete(id);
    for (const n of noktalar) {
      let k = this.kol.get(n.id);
      if (!k) this.kol.set(n.id, (k = { id: n.id, var: false, rol: null, tutAn: -9 }));
      k.t = t;
      k.n = n;
      if (n.var && !k.var) this._tut(k, n, kam, t);
      else if (!n.var && k.var) this._birak(k);
      k.var = n.var;
      if (k.var) this._surdur(k, n, kam, t);
    }
    this._bekleyenler(kam, t);
    this._duruslar(eller, yuzVar, kam, t, dt);
    this._taramaGuncelle(eller, kam, dt);

    // yumuşatmalar
    const s = this.surgu;
    const once = s.ss;
    if (once < 0.012 && s.s > 0 && this.durus) this._yonSec();
    s.ss += (s.s - s.ss) * yaklas(dt, s.tutan ? 0.045 : 0.16);
    s.g += ((s.ss > 0.012 ? 1 : 0) - s.g) * yaklas(dt, 0.12);
    s.hiz = Math.abs(s.ss - once) / Math.max(dt, 1e-3);
    this.cerceve.g += ((this.cerceve.acik ? 1 : 0) - this.cerceve.g) * yaklas(dt, 0.13);
    const k = this.kutu;
    k.g = kis(k.g + (k.acik ? dt / 0.55 : -dt / 0.35));
    let kh = 0;
    k.d = k.d.map((d, i) => {
      const y = d + (k.hedef[i] - d) * yaklas(dt, k.tutan ? 0.05 : 0.14);
      kh = Math.max(kh, Math.abs(y - d) / Math.max(dt, 1e-3));
      return y;
    });
    this.gec = Math.min(1, this.gec + dt / 0.75);

    this._duzlemKur();
    this.kesimHizi = Math.max(s.hiz * 22, kh, this.tarama.g > 0.3 ? this.tarama.hiz || 0 : 0);
    this._etiketle(kam, t, dt);
  }

  _tut(k, n, kam, t) {
    k.x0 = n.x;
    k.y0 = n.y;
    k.tutAn = t;
    k.rol = null;
    const fare = !!n.fare;
    const d = this._denetim(n.x, n.y, fare ? 6 : 30 * this.ui.u);
    if (d) {
      this.olay('bas', { d });
      if (d === 'surgu') {
        k.rol = 'surgu';
        // Kola yakın basılınca kayma olmasın; uzağa basılınca kol oraya gelsin.
        k.s0 = Math.abs(n.y - this._surguY()) < 34 * this.ui.u ? this.surgu.s : kis((this.ui.yol.y0 - n.y) / (this.ui.yol.y0 - this.ui.yol.y1));
        this.surgu.tutan = k.id;
      } else {
        k.rol = 'dugme';
        k.dugme = d;
        if (fare) this._bas(k, t);
      }
      return;
    }
    if (fare) {
      const i = this.kutu.acik ? this._yuzSecEkran(n.x, n.y, kam, n.dokunma ? 40 : 30) : -1;
      if (i >= 0) return this._yuzTut(i, k);
      if (this.mod === 'serbest') k.rol = 'dondur';
      return;
    }
    if (this.mod === 'elde') {
      if (n.id === this.tasiyan?.id) return;
      const yer = n.uzam?.tutam || kam.ac(n.x, n.y, -this.durus.p[2]);
      if (this.kutu.acik) {
        if (t - this.kutu.an < 0.6) return;
        k.h0 = this.durus.geri(yer);
        // Derinlik ölçüsü oynaktır: ekranda kutuya yakın duran el de yakın sayılır.
        if (Math.min(this._kutuya(k.h0), this._kutuya(this.durus.geri(kam.ac(n.x, n.y, -this.durus.orta()[2])))) > 9) return;
        this._yuzTut(this._yuzSec(k.h0), k);
      } else if (this._kalkik(n, kam)) {
        this.kutuAc();
        k.rol = 'kutu';
      }
      return;
    }
    if (this.mod === 'takili') {
      // Karar bir an sonra: öteki el de tutarsa çerçeve, yalnız ve kafaya yakınsa kafatası çekilir.
      k.rol = 'bekleyen';
      k.kafada = this._kafaUzakligi(n, kam) < 1.32;
    }
  }

  // Elle basmak tık gibidir: parmaklar düğmenin üstünde açılınca ya da bir an durunca sayılır.
  // Üstünden geçip giden tutuş düğmeye basmaz.
  _bas(k, t) {
    const d = k.dugme;
    k.dugme = null;
    if (!d || t - (this.basAn[d] ?? -9) < (k.n?.fare ? 0 : 0.8)) return;
    this.basAn[d] = t;
    if (d === 'kapat') this.kapat();
    else if (d === 'palet') this.palet();
    else if (d === 'eksen') this.eksenDegis();
    else if (d === 'kutu') this.kutuAc();
  }

  // Ekrandaki noktanın kafaya uzaklığı; 1 kafatasının kenarı
  _kafaUzakligi(n, kam) {
    const m = kam.yansit(this.durus.uygula([0, 2.6, -1]));
    const r = 11.4 * kam.cmPx(m.w) * this.durus.s;
    return Math.hypot((n.x - m.x) / 0.8, n.y - m.y) / r;
  }

  _bekleyenler(kam, t) {
    if (this.mod !== 'takili') return;
    const b = [...this.kol.values()].filter((k) => k.rol === 'bekleyen' && k.var);
    // Kucakta dinlenen elin parmakları da birbirine değer. Çerçeve için iki el ya birlikte tutmalı ya da ikisi de kalkık olmalı.
    const alcak = (k) => k.n.y > this.ui.H * 0.8;
    if (b.length === 2 && (Math.abs(b[0].tutAn - b[1].tutAn) < 1 || !b.some((k) => alcak(k) || k.kafada))) {
      const [p, q] = b;
      p.rol = q.rol = 'cerceve';
      const c = this.cerceve;
      if (!c.acik) {
        this.surgu.s = this.surgu.ss = 0;
        this.surgu.eksen = 0;
        this.olay('cerceve');
      }
      c.acik = true;
      p.kose = 0;
      q.kose = 1;
      return;
    }
    const k = b.find((k) => k.kafada);
    if (!k) return;
    // Öteki el de kapanmak üzereyse çerçeve isteniyor olabilir, biraz daha bekle.
    const kapanan = this.noktalar.some((n) => n.el && n.id !== k.id && !n.var && n.el.aciklik < 0.5 && !alcak({ n }));
    if (t - k.tutAn > (kapanan ? 0.35 : 0.13)) this._kafaAl(k, t);
  }

  _kafaAl(k, t) {
    const u = k.n.uzam;
    if (!u) return;
    k.rol = 'kafa';
    this.mod = 'elde';
    this.cerceve.acik = false;
    this.surgu.s = 0;
    this.tasiyan = { id: k.id, ilk: t, son: t, yer: u.avuc, uzaklasti: false, g: 0, t0: u.tutam, d0: this.durus.kopya(), kanit: u.yan || 0, yan: u.yan < 0 ? -1 : 1 };
    this.olay('alindi');
  }

  // Kafatası avucun içinde: arkası avuca yaslanır, avuç nereye bakarsa oraya bakar.
  // Örnek videodaki tutuştan ölçüldü: ikisinin açısı bire bir aynı.
  _avucta(u, b) {
    const n = olc(qDon(u.q, [0, 0, 1]), b.yan);
    const f = qDon(u.q, [0, 1, 0]);
    // Avuç yukarı bakıyorsa kafatası avucun üstünde dik durur ve kameraya bakar.
    const w = yum(Math.abs(n[1]), 0.6, 0.92);
    const wf = 0.55 * yum(f[1], -0.2, 0.5);
    // Avuç kullanıcıya dönükken kafatası arkasını dönüp gitmesin, yandan görünsün.
    const z = bir(vkar([n[0], n[1] * 0.75, n[2] * (n[2] < 0 ? 0.35 : 1)], [f[0] * 0.6, 0, 1], w));
    const x = bir(capraz(vkar(vkar([0, 1, 0], f, wf), [n[0] * Math.sign(n[1]), Math.abs(n[1]), n[2] * Math.sign(n[1])], w), z));
    const s = b.d0.s * ELDE;
    return { c: ekle(ekle(u.avuc, n, 9.4 * s), f, 2 * s), q: qEksenler(x, capraz(z, x), z), s };
  }

  _surdur(k, n, kam) {
    const { ui } = this;
    if (k.rol === 'surgu') {
      const y = kis(k.s0 + (k.y0 - n.y) / (ui.yol.y0 - ui.yol.y1));
      this.surgu.s = y;
    } else if (k.rol === 'cerceve') {
      const c = this.cerceve;
      c[k.kose ? 'b' : 'a'] = [n.x, n.y];
      c.tutan[k.kose] = true;
    } else if (k.rol === 'yuzey') this._yuzSurukle(k, n, kam);
    else if (k.rol === 'dugme') {
      if (Math.hypot(n.x - k.x0, n.y - k.y0) > 22 * ui.u) k.rol = k.dugme = null;
      else if (this.t - k.tutAn > 0.22) this._bas(k, this.t);
    } else if (k.rol === null && this.mod === 'elde' && this.kutu.acik && n.id !== this.tasiyan?.id) {
      // Kutunun dışında başlayan tutuş bir yüze değince ona yapışır.
      const h = this.durus.geri(kam.ac(n.x, n.y, -this.durus.orta()[2]));
      if (this.t - this.kutu.an > 0.6 && this._kutuya(h) < 3 && this._kalkik(n, kam)) {
        k.x0 = n.x;
        k.y0 = n.y;
        k.h0 = h;
        // Hangi yüzün dışından gelindiyse o
        const dis = YUZLER.map((f, i) => [h[f.e] * f.y - this.kutu.d[i], i]).sort((a, b) => b[0] - a[0])[0];
        this._yuzTut(dis[0] > 0 ? dis[1] : this._yuzSec(h), k);
      }
    } else if (k.rol === 'dondur') {
      const d = this.donme;
      const dx = n.x - k.x0;
      const dy = n.y - k.y0;
      k.x0 = n.x;
      k.y0 = n.y;
      const o = 3.4 / Math.min(ui.W, ui.H);
      d.yatay += dx * o * kam.yon;
      // fırlatınca dönmeyi sürdürsün diye hız yumuşatılarak tutulur
      const uy = yaklas(this.dt, 0.05);
      d.vy = kar(d.vy, (dx * o * kam.yon) / Math.max(this.dt, 0.008), uy);
      d.vd = kar(d.vd, (dy * o) / Math.max(this.dt, 0.008), uy);
      d.dikey = kis(d.dikey + dy * o, -1.35, 1.35);
      d.son = this.t;
    }
  }

  _birak(k) {
    if (k.rol === 'surgu') this.surgu.tutan = null;
    if (k.rol === 'dugme') this._bas(k, this.t);
    if (k.rol === 'yuzey') {
      this.kutu.tutan = null;
      this.olay('birak');
    }
    if (k.rol === 'cerceve') {
      this.cerceve.tutan[k.kose] = false;
      this.olay('birak');
    }
    k.rol = null;
    k.var = false;
  }

  _duruslar(eller, yuzVar, kam, t, dt) {
    if (this.mod === 'serbest') return this._serbest(t, dt);
    let hedefOpak = 1;
    if (this.mod === 'bekle') {
      hedefOpak = 0;
      if (yuzVar) {
        this.mod = 'takili';
        this.olay('yuz');
      }
    }
    if (this.mod === 'takili') {
      if (yuzVar) this.durus = this.yuz.kopya();
      else hedefOpak = 0;
    } else if (this.mod === 'elde') {
      const b = this.tasiyan;
      let el = eller.find((e) => e.id === b.id);
      if (!el && t - b.son > 0.12) {
        // Takip eli bir an kaybedip yeni kimlikle bulduysa aynı el say.
        el = eller.find((e) => e.uzam && ![...this.kol.values()].some((k) => k.id === e.id && k.rol && k.rol !== 'bekleyen') && boy(cik(e.uzam.avuc, b.yer)) < 11);
        if (el) b.id = el.id;
      }
      if (el?.uzam) {
        b.son = t;
        b.yer = el.uzam.avuc;
        b.kanit = kis(b.kanit + (el.uzam.yan || 0) * dt * 2, -8, 8);
        if (b.kanit * b.yan < -2) b.yan = -b.yan;
        // Önce tutulan yerden çekilir, yarım saniyede avuca oturur.
        b.g = Math.min(1, b.g + dt / 0.6);
        const u = yum(b.g);
        const h = this._avucta(el.uzam, b);
        const o = this.durus;
        const c = vkar(o.orta(), vkar(ekle(b.d0.orta(), cik(el.uzam.tutam, b.t0)), h.c, u), yaklas(dt, 0.045));
        this.durus = Durus.ortadan(c, qKar(o.q, qKar(b.d0.q, h.q, u), yaklas(dt, 0.07)), kar(b.d0.s, h.s, u), o.o);
      }
      if (yuzVar) {
        const f = cik(this.durus.orta(), this.yuz.orta());
        const u = Math.hypot(f[0], f[1], f[2] * 0.35);
        if (u > 10) b.uzaklasti = true;
        if (!this.kutu.acik && b.uzaklasti && u < 5.6 && t - b.ilk > 0.9) this._don(t, 'takildi', 0.32);
      }
      if (this.mod === 'elde' && t - b.son > (yuzVar ? 1.1 : 2.5)) this._don(t, 'birakildi', 0.7);
    } else if (this.mod === 'donus') {
      const d = this.donus;
      const u = yum((t - d.t) / d.sure);
      if (yuzVar) this.durus = new Durus(ekle(vkar(d.b.p, this.yuz.p, u), [0, Math.sin(u * Math.PI) * d.yay, 0]), qKar(d.b.q, this.yuz.q, u), kar(d.b.s, this.yuz.s, u), vkar(d.b.o, this.yuz.o, u));
      else hedefOpak = 0;
      if (u >= 1) {
        this.mod = 'takili';
        this.olay('oturdu');
      }
    }
    this.opak += (hedefOpak - this.opak) * yaklas(dt, hedefOpak ? 0.18 : 0.12);
  }
  _don(t, ad, sure) {
    this.mod = 'donus';
    this.donus = { t, sure, b: this.durus.kopya(), yay: ad === 'birakildi' ? 2.5 : 0 };
    if (this.kutu.acik) this.kutuKapat();
    this.tasiyan = null;
    this.olay(ad);
  }

  _serbest(t, dt) {
    const d = this.donme;
    const tutulu = [...this.kol.values()].some((k) => k.rol === 'dondur');
    if (!tutulu) {
      d.yatay += d.vy * dt;
      d.dikey = kis(d.dikey + d.vd * dt, -1.35, 1.35);
      const s = Math.exp(-dt * 4.2);
      d.vy *= s;
      d.vd *= s;
      if (t - d.son > 5 && !this.sakinDur) d.yatay += Math.sin((t - d.son - 5) * 0.32) * 0.05 * dt * yum(t - d.son - 5, 0, 2);
    }
    const dik = this.ui.dik;
    const z = (dik ? -60 : -38) / d.uzak;
    this.durus = new Durus([dik ? 1.8 : 0.7, dik ? -0.6 : -1.7, z], qCarp(qEksen([1, 0, 0], d.dikey), qEksen([0, 1, 0], d.yatay)));
    // Dönme başın ortasından olsun
    const m = qDon(this.durus.q, [0, 1.4, -3]);
    this.durus.p = ekle(this.durus.p, m, -1);
    this.opak += (1 - this.opak) * yaklas(dt, 0.35);
  }

  // Kafatasının bir doğrultu boyunca başladığı ve bittiği yer (kafa uzayı)
  _aralik(n) {
    const c = ic(n, [0, 2.9, -4.1]);
    const r = Math.hypot(n[0] * 7.4, n[1] * 11.5, n[2] * 10);
    return [c - r, c + r];
  }

  // Dizde ya da masada duran el hareket sayılmaz: iş yapan el kafatasının hizasına kalkmış olur.
  // Elin derinliği oynak ölçülür, bu yüzden ekrandaki yerine bakılır.
  _kalkik(n, kam) {
    const o = kam.yansit(this.durus.orta());
    return n.y < Math.min(o.y + 15 * kam.cmPx(o.w), this.ui.H * 0.97);
  }

  _elDuzlemi(el) {
    return el.uzam.duzlem || { n: qDon(el.uzam.q, [0, 0, 1]), c: el.uzam.avuc };
  }

  _taramaGuncelle(eller, kam, dt) {
    const T = this.tarama;
    const el = this.mod === 'elde' && !this.kutu.acik ? eller.find((e) => e.id !== this.tasiyan?.id && e.uzam) : null;
    // Örnek videodaki gerçek ellerde ölçüldü: tarayan açık el 0,35-0,95 düzlükte, kucakta dinlenen kıvrık el 0'ın altında.
    const suruyor = T.g > 0.3;
    let acik = !!el && !el.tut.var && el.aciklik > (suruyor ? 0.3 : 0.4) && el.duzluk > (suruyor ? -0.1 : 0.3) && this._kalkik(kam.yansit(el.uzam.avuc), kam);
    if (acik) {
      // Düzlem kafatasına daha girmeden görünür ki elin nereye götürüleceği anlaşılsın; uzaktaki el sayılmaz.
      const { n: m, c } = this._elDuzlemi(el);
      const y = ic(m, c) < 0 ? 1 : -1;
      const q = this.durus.duzlemGeri(olc(m, y), ic(m, c) * y);
      const [az, cok] = this._aralik(q.n);
      const ters = Math.abs(ic(m, bir(c))) < 0.16; // eğik bakışta yön belirsiz, iki uca da izin ver
      acik = q.d > az - (suruyor || ters ? 14 : 6) && q.d < cok + (suruyor ? 18 : 14);
    }
    // El havadan geçerken ya da kutu yeni kapanmışken düzlem çakıp sönmesin
    T.sure = acik ? (T.sure || 0) + dt : 0;
    if (!suruyor && T.g < 0.03 && (T.sure < 0.22 || this.t - (this.kutu.kapanis ?? -9) < 1.4)) acik = false;
    if (acik) {
      let { n, c } = this._elDuzlemi(el);
      const bak = -ic(n, bir(c));
      const yon = Math.abs(bak) > 0.16 || T.g < 0.05 ? (bak >= 0 ? 1 : -1) : T.yon0 * T.yon || 1;
      T.yon = yon;
      T.yon0 = 1;
      n = olc(n, yon);
      const k = T.g < 0.03 ? 1 : yaklas(dt, 0.09);
      const once = T.d;
      T.n = bir(vkar(T.n, n, k));
      T.c = T.g < 0.03 ? c : vkar(T.c, c, yaklas(dt, 0.06));
      T.d = ic(T.n, T.c);
      T.q = T.g < 0.03 ? el.uzam.q : qKar(T.q, el.uzam.q, k);
      T.hiz = Math.abs(T.d - once) / Math.max(dt, 1e-3);
      if (T.g < 0.03) this.olay('tarama');
    }
    T.g = kis(T.g + (acik ? dt / 0.28 : -dt / 0.3));
  }

  // -------------------------------------------------------------- kesme düzlemleri

  _duzlemKur() {
    const o = [];
    if (this.kutu.g > 0.02 || this.kutu.acik) {
      YUZLER.forEach((f, i) => {
        if (this.kutu.d[i] < sinir(f) - 0.08) o.push({ n: eksenN(f), d: this.kutu.d[i], kim: i, opak: yum(sinir(f) - this.kutu.d[i], 0, 0.6) });
      });
    } else if (this.surgu.ss > 0.012) {
      const n = [0, 0, 0];
      n[EKSENLER[this.surgu.eksen].e] = this.surgu.yon;
      o.push({ n, d: this._surguD(), kim: 'surgu', opak: yum(this.surgu.ss, 0.01, 0.05) });
    }
    if (this.tarama.g > 0.02 && this.mod === 'elde') {
      // Düzlem belirirken bize doğru uzaktan gelir.
      const q = this.durus.duzlemGeri(this.tarama.n, this.tarama.d + (1 - yum(this.tarama.g)) * 14);
      // El kafatasının ötesine geçse de bir dilim kalsın
      q.d = Math.max(q.d, this._aralik(q.n)[0] + 3);
      o.push({ ...q, kim: 'tarama', opak: this.tarama.g });
    }
    this.duzlemler = o.slice(0, 6);
    const kesik = o.length > 0;
    if (kesik && !this.kesik) this.olay('kesim');
    this.kesik = kesik;
  }

  // -------------------------------------------------------------- isimler

  _etiketle(kam, t, dt) {
    const goz = this.durus.geri([0, 0, 0]);
    // En çok bize bakan kesit; kutuda elde tutulan yüz önce gelir.
    let ana = null;
    let en = 0.16;
    for (const q of this.duzlemler) {
      const m = ekle([0, 2, -2.5], q.n, q.d - ic(q.n, [0, 2, -2.5]));
      const y = ic(q.n, bir(cik(goz, m))) + (q.kim === this.kutu.etkin ? 0.35 : 0);
      if (y > en && (q.opak ?? 1) > 0.5) {
        en = y;
        ana = q;
      }
    }
    const { H, u, dik, panel } = this.ui;
    if (t - this._etiketAn > 0.09) {
      this._etiketAn = t;
      this._etiketSec(ana, kam, t);
    }
    // yerleşim: iki sütun, isim kendi noktasının hizasında
    const m = kam.yansit(this.durus.uygula([0, 2.4, -3]));
    const r = 12.4 * kam.cmPx(m.w) * this.durus.s;
    const yazi = (this.yazi = { ad: kis(19 * u, 13.5, 27), alt: kis(15 * u, 12, 21), dik });
    // dar ekranda isim sözcük sözcük alt alta yazılır
    const yaziEni = (e) => (dik ? Math.max(...e.ad.split(' ').map((m) => m.length)) * yazi.ad : Math.max(e.ad.length * yazi.ad, e.alt.length * yazi.alt)) * 0.6;
    for (const yan of [-1, 1]) {
      const hepsi = this.etiketler.filter((e) => e.yan === yan);
      // Giden isim yerinde söner, yeri hemen yenisine açılır.
      const l = hepsi.filter((e) => !e.gidiyor);
      const genis = l.reduce((a, e) => Math.max(a, yaziEni(e)), 0);
      const sinirX = yan < 0 ? (this.ui.sol0 || (dik ? 10 : 24)) + genis : panel.x - 14 - genis;
      const x = yan < 0 ? Math.max(m.x - r * 1.04, sinirX) : Math.min(m.x + r * 1.04, sinirX);
      for (const e of hepsi) {
        const p = kam.yansit(this.durus.uygula(e.p));
        e.nx = p.x;
        e.ny = p.y;
      }
      l.sort((a, b) => a.ny - b.ny);
      const ara = yazi.ad * (dik ? 3.1 : 2.9);
      let ust = H * 0.13;
      const y = l.map((e) => (ust = Math.max(e.ny, ust) + ara) - ara);
      let alt = H * (this.ui.alt0 || (dik ? 0.7 : 0.8));
      for (let i = l.length - 1; i >= 0; i--) {
        y[i] = Math.min(y[i], alt);
        alt = y[i] - ara;
      }
      l.forEach((e, i) => {
        const k = e.yeni ? 1 : yaklas(dt, 0.09);
        e.x = e.yeni ? x : kar(e.x, x, k);
        e.y = e.yeni ? y[i] : kar(e.y, y[i], k);
        e.yeni = false;
      });
      // Yer değiştirirken de yazılar üst üste binmesin
      for (let i = 1; i < l.length; i++) l[i].y = Math.max(l[i].y, l[i - 1].y + ara * 0.94);
      for (let i = l.length - 2; i >= 0; i--) l[i].y = Math.min(l[i].y, l[i + 1].y - ara * 0.94);
      for (const e of hepsi) if (e.gidiyor && l.some((d) => Math.abs(d.y - e.y) < ara * 0.9)) e.g = Math.min(e.g, 0.4);
    }
    for (const e of this.etiketler) e.g = kis(e.g + (e.gidiyor ? -dt / 0.14 : dt / 0.4));
    this.etiketler = this.etiketler.filter((e) => e.g > 0 || !e.gidiyor);
  }

  _etiketSec(ana, kam, t) {
    const kabul = new Map();
    if (ana) {
      for (const y of this.isimler) {
        if (y.tur === 2 && this.gor !== 3) continue;
        const nk = y.nokta.filter((p) => Math.abs(ic(ana.n, p) - ana.d) < 0.34 && this.duzlemler.every((q) => q === ana || ic(q.n, p) < q.d));
        if (nk.length < 3) continue;
        const parca = [nk.filter((p) => p[0] > 0.25), nk.filter((p) => p[0] < -0.25)].filter((l) => l.length > 2);
        const yer = (parca.length ? parca : [nk]).map((l) => {
          const m = l.reduce((a, p) => ekle(a, p, 1 / l.length), [0, 0, 0]);
          return l.reduce((a, p) => (boy(cik(p, m)) < boy(cik(a, m)) ? p : a));
        });
        kabul.set(y, { yer, puan: y.onem + Math.min(4, nk.length / 7) - (y.tur === 1 && this.gor !== 3 ? 2.5 : 0) + (this.etiketler.some((e) => e.y_ === y && !e.gidiyor) ? 2.2 : 0) });
      }
    }
    const say = { '-1': 0, 1: 0 };
    const m0 = kam.yansit(this.durus.uygula([0, 2.4, -3]));
    const orta = m0.x;
    const r = 12.4 * kam.cmPx(m0.w) * this.durus.s;
    // Yer dar olan yana isim konmaz, öteki yan biraz daha fazla alır.
    const { dik, u, panel } = this.ui;
    const gerek = dik ? 66 : 150 * u;
    const bos = { '-1': orta - r - (this.ui.sol0 || 0), 1: panel.x - orta - r };
    const kac = { '-1': dik ? 3 : 4, 1: dik ? 3 : 4 };
    for (const y of [-1, 1]) if (bos[y] < gerek && bos[-y] > bos[y]) (kac[y] = 0), (kac[-y] = dik ? 4 : 5);
    const secili = new Set();
    for (const [y, a] of [...kabul].sort((p, q) => q[1].puan - p[1].puan)) {
      const once = this.etiketler.find((e) => e.y_ === y && !e.gidiyor);
      const sec = [];
      for (const p of a.yer) {
        const dx = kam.yansit(this.durus.uygula(p)).x - orta;
        const yan = dx < 0 ? -1 : 1;
        sec.push({ p, yan, puan: say[yan] });
        // Ortadaki ya da tek başına duran yapı iki yana da yazılabilir.
        if (Math.abs(dx) < r * 0.3 || !kac[yan]) sec.push({ p, yan: -yan, puan: say[-yan] + 0.5 });
      }
      sec.sort((p, q) => p.puan - q.puan);
      const s = (once && sec.find((p) => p.yan === once.yan && say[p.yan] < kac[p.yan])) || sec.find((p) => say[p.yan] < kac[p.yan]);
      if (!s) continue;
      say[s.yan]++;
      if (once && once.yan !== s.yan) once.gidiyor = true;
      secili.add(y);
      if (once && once.yan === s.yan) once.hedef = s.p;
      else {
        this.etiketler.push({ y_: y, ad: y.ad, alt: y.aciklama, p: s.p, hedef: s.p, yan: s.yan, g: 0, yeni: true, bas: t });
        this.olay('etiket', { yan: s.yan });
      }
    }
    for (const e of this.etiketler) {
      if (!secili.has(e.y_)) {
        if (t - e.bas > 0.45) e.gidiyor = true;
      } else e.p = vkar(e.p, e.hedef, 0.4);
    }
  }

  // -------------------------------------------------------------- 3B çizgiler

  // Döner: { arka: [...], on: [...] } — kutu, düzlem çerçeveleri, tarama ızgarası
  cizgiler() {
    const arka = [];
    const on = [];
    const D = this.durus;
    const k = this.kutu;
    if (k.g > 0.01) {
      const g = yum(k.g);
      const b = 0.72 + 0.28 * g;
      const orta = [0, 1, 2].map((e) => (KUTU.alt[e] + KUTU.ust[e]) / 2);
      const c = (v) => D.uygula(vkar(orta, v, b));
      const goz = D.geri([0, 0, 0]);
      YUZLER.forEach((f, i) => {
        const arkada = ic(eksenN(f), goz) < sinir(f);
        const q = this.kose(i, sinir(f));
        q.forEach((v, j) => (arkada ? arka : on).push({ a: c(v), b: c(q[(j + 1) % 4]), r: [0.86, 0.9, 1, (arkada ? 0.26 : 0.3) * g], w: 1.1 }));
        if (!arkada) return;
        // iç duvarlar ve taban: ızgara
        const [p, r] = [0, 1, 2].filter((e) => e !== f.e);
        for (const [e1, e2] of [[p, r], [r, p]]) {
          const n = Math.round((KUTU.ust[e1] - KUTU.alt[e1]) / 2.5);
          for (let s = 1; s < n; s++) {
            const v = [0, 0, 0];
            v[f.e] = sinir(f) * f.y;
            v[e1] = kar(KUTU.alt[e1], KUTU.ust[e1], s / n);
            const v2 = [...v];
            v[e2] = KUTU.alt[e2];
            v2[e2] = KUTU.ust[e2];
            arka.push({ a: c(v), b: c(v2), r: [0.7, 0.78, 1, (f.ad === 'alt' ? 0.17 : 0.075) * g], w: 1 });
          }
        }
      });
      YUZLER.forEach((f, i) => {
        const oynadi = k.d[i] < sinir(f) - 0.08;
        const etkin = i === k.etkin;
        if (!oynadi && !(etkin && k.tutan)) return;
        const q = this.kose(i).map(c);
        const a = (etkin ? (k.tutan ? 1.5 : 0.95) : 0.45) * g;
        q.forEach((v, j) => on.push({ a: v, b: q[(j + 1) % 4], r: [1, 1, 1, a], w: etkin ? 2.6 : 1.5, p: etkin ? (k.tutan ? 13 : 8) : 0 }));
      });
    }
    const T = this.tarama;
    if (T.g > 0.02 && this.mod === 'elde') {
      const g = yum(T.g);
      const x = qDon(T.q, [1, 0, 0]);
      const a = bir(ekle(x, T.n, -ic(x, T.n)));
      const b = capraz(T.n, a);
      const s = D.orta();
      const iz = ekle(s, T.n, T.d - ic(T.n, s));
      const m = vkar(T.c, iz, 0.62);
      const R = 19;
      const n = 14;
      for (let i = 0; i <= n; i++) {
        const o = (i / n) * 2 - 1;
        const kenar = i === 0 || i === n;
        const r = [0.86, 0.92, 1, (kenar ? 0.55 : 0.17) * g];
        on.push({ a: ekle(ekle(m, a, o * R), b, -R), b: ekle(ekle(m, a, o * R), b, R), r, w: kenar ? 1.5 : 1, p: kenar ? 5 : 0 });
        on.push({ a: ekle(ekle(m, b, o * R), a, -R), b: ekle(ekle(m, b, o * R), a, R), r, w: kenar ? 1.5 : 1, p: kenar ? 5 : 0 });
      }
    }
    return { arka, on };
  }

  // sahne.ciz için hazır paket
  sahneDurumu() {
    const duman = Math.max(this.surgu.ss > 0.012 ? this.surgu.g : 0, this.tarama.g, this.kutu.g > 0.02 ? 1 : 0);
    return { kafalar: [{ durus: this.durus, duzlemler: this.duzlemler, opak: this.opak, duman }], gor: this.gor, gor0: this.gor0, gec: this.gec, ...this.cizgiler() };
  }
}
