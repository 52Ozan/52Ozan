// Pencereler: kıstırıp sürükleyince açılır, içinden tutunca taşınır, iki elle tutunca boyu değişir.
// Yalnız geometri; el, fare ve dokunma aynı üç işle gelir: basla, surdur, bitir.

const EN_AZ = 54; // px: bundan küçük pencere yanlışlıkla açılmıştır
const EN_COK = 12;
const KOSE = 34; // fareyle köşeden tutma payı
const KAYIP = 0.3; // sn
const YENIDEN = 0.25; // sn: takip elden kaçırıp hemen yine bulduysa aynı iş sürer

export class Pencereler {
  constructor() {
    this.liste = []; // sondaki en üstte
    this.tutan = new Map(); // tutucu kimliği -> { p, tur, ... }
    this.secili = null;
    this._kistir = new Map();
    this._son = new Map(); // tutucu kimliği -> son bıraktığı iş
    this._no = 0;
    this._dinle = {};
    this.W = this.H = 1;
  }

  dinle(ad, f) {
    this._dinle[ad] = f;
    return this;
  }
  _soyle(ad, veri) {
    this._dinle[ad]?.(veri);
  }

  boyutla(W, H) {
    const a = W / this.W;
    const b = H / this.H;
    if (this.W > 1)
      for (const p of this.liste) {
        p.x *= a;
        p.w *= a;
        p.y *= b;
        p.h *= b;
      }
    this.W = W;
    this.H = H;
  }

  bul(x, y) {
    for (let i = this.liste.length - 1; i >= 0; i--) {
      const p = this.liste[i];
      if (!p.yeni && x >= p.x && x <= p.x + p.w && y >= p.y && y <= p.y + p.h) return p;
    }
    return null;
  }

  koseBul(x, y) {
    for (let i = this.liste.length - 1; i >= 0; i--) {
      const p = this.liste[i];
      if (p.yeni) continue;
      const sx = Math.abs(x - p.x) < KOSE ? -1 : Math.abs(x - p.x - p.w) < KOSE ? 1 : 0;
      const sy = Math.abs(y - p.y) < KOSE ? -1 : Math.abs(y - p.y - p.h) < KOSE ? 1 : 0;
      if (sx && sy && p.w > KOSE * 1.6 && p.h > KOSE * 1.6) return { p, sx, sy };
      if (x >= p.x && x <= p.x + p.w && y >= p.y && y <= p.y + p.h) return null;
    }
    return null;
  }

  basla(id, x, y, t, { kose = false } = {}) {
    if (this.tutan.has(id)) this.bitir(id, t);
    const k = kose && this.koseBul(x, y);
    const p = k ? k.p : this.bul(x, y);
    if (!p) {
      const yeni = { id: ++this._no, x, y, w: 0, h: 0, yeni: true, an: t };
      this.liste.push(yeni);
      if (this.liste.length > EN_COK) this._sil(this.liste.find((q) => q !== yeni && !this._tutuluyor(q)), t);
      this.tutan.set(id, { tur: 'yeni', p: yeni, x0: x, y0: y, x, y });
      this.secili = yeni;
      this._soyle('basladi', { p: yeni, x, y });
      return yeni;
    }
    this.liste.splice(this.liste.indexOf(p), 1);
    this.liste.push(p);
    this.secili = p;
    if (k) {
      // Karşı köşe yerinde kalır.
      this.tutan.set(id, { tur: 'yeni', p, x0: k.sx > 0 ? p.x : p.x + p.w, y0: k.sy > 0 ? p.y : p.y + p.h, dx: k.sx > 0 ? p.x + p.w - x : p.x - x, dy: k.sy > 0 ? p.y + p.h - y : p.y - y, x, y });
    } else {
      this.tutan.set(id, { tur: 'tasi', p, dx: x - p.x, dy: y - p.y, x, y });
      this._ikiEl(p);
    }
    this._soyle('tutuldu', { p, x, y });
    return p;
  }

  surdur(id, x, y, t) {
    const e = this.tutan.get(id);
    if (!e) return;
    e.x = x;
    e.y = y;
    const p = e.p;
    if (e.tur === 'yeni') {
      const a = x + (e.dx || 0);
      const b = y + (e.dy || 0);
      p.x = Math.min(e.x0, a);
      p.y = Math.min(e.y0, b);
      p.w = Math.abs(a - e.x0);
      p.h = Math.abs(b - e.y0);
    } else if (e.tur === 'tasi') {
      p.x = x - e.dx;
      p.y = y - e.dy;
    } else {
      // İki el: her eksende iki tutma noktası arasında gerilir
      const { a, b, r } = e.iki;
      for (const [k, w] of [['x', 'w'], ['y', 'h']]) {
        const u0 = b.b0[k] - a.b0[k];
        const u1 = b[k] - a[k];
        let g = Math.abs(u0) > 60 ? Math.abs(u1 / u0) : 1;
        g = Math.min(4, Math.max(EN_AZ / r[w], g));
        const orta0 = (a.b0[k] + b.b0[k]) / 2;
        const orta1 = (a[k] + b[k]) / 2;
        p[k] = orta1 + (r[k] - orta0) * g;
        p[w] = r[w] * g;
      }
    }
    p.degisti = t;
  }

  // Az önce bırakılan pencere aynı yerde yeniden tutuldu: yeni pencere açılmaz, kaldığı yerden sürer.
  _yeniden(id, x, y, t) {
    const s = this._son.get(id);
    this._son.delete(id);
    if (!s || t - s.t > YENIDEN || Math.hypot(x - s.e.x, y - s.e.y) > Math.max(90, this.H * 0.16) || this._tutuluyor(s.e.p)) return false;
    if (!this.liste.includes(s.e.p)) this.liste.push(s.e.p);
    this.tutan.set(id, s.e);
    this.secili = s.e.p;
    this.surdur(id, x, y, t);
    return true;
  }

  bitir(id, t) {
    const e = this.tutan.get(id);
    if (!e) return;
    this.tutan.delete(id);
    if (e.tur !== 'iki') this._son.set(id, { e, t });
    const p = e.p;
    const kalan = [...this.tutan.values()].filter((q) => q.p === p);
    if (e.tur === 'iki' || kalan.length) {
      for (const q of kalan) {
        q.tur = 'tasi';
        q.iki = null;
        q.dx = q.x - p.x;
        q.dy = q.y - p.y;
      }
      if (kalan.length) return;
    }
    if (p.w < EN_AZ || p.h < EN_AZ) {
      this._sil(p, t, p.yeni ? 'vazgecti' : 'silindi');
      return;
    }
    // Çoğu ekranın dışına itilen pencere atılmış sayılır.
    const gor = (Math.min(p.x + p.w, this.W) - Math.max(p.x, 0)) * (Math.min(p.y + p.h, this.H) - Math.max(p.y, 0));
    const orta = p.x + p.w / 2 > 0 && p.x + p.w / 2 < this.W && p.y + p.h / 2 > 0 && p.y + p.h / 2 < this.H;
    if (!orta && gor / (p.w * p.h) < 0.45) {
      this._sil(p, t);
      return;
    }
    const ilk = p.yeni;
    p.yeni = false;
    p.birakildi = t;
    this._soyle(ilk ? 'acildi' : 'birakildi', { p });
  }

  _tutuluyor(p) {
    return [...this.tutan.values()].some((e) => e.p === p);
  }

  _ikiEl(p) {
    const el = [...this.tutan.values()].filter((e) => e.p === p && e.tur !== 'yeni');
    if (el.length !== 2) return;
    const [a, b] = el;
    for (const e of el) e.b0 = { x: e.x, y: e.y };
    const iki = { a, b, r: { x: p.x, y: p.y, w: p.w, h: p.h } };
    for (const e of el) {
      e.tur = 'iki';
      e.iki = iki;
    }
  }

  _sil(p, t, olay = 'silindi') {
    if (!p) return;
    this.liste.splice(this.liste.indexOf(p), 1);
    for (const [id, e] of this.tutan) if (e.p === p) this.tutan.delete(id);
    if (this.secili === p) this.secili = this.liste.at(-1) || null;
    this._soyle(olay, { p, t });
  }

  sil(p, t) {
    if (this.liste.includes(p)) this._sil(p, t);
  }

  temizle(t) {
    const eski = this.liste;
    this.liste = [];
    this.tutan.clear();
    this._son.clear();
    this.secili = null;
    if (eski.length) this._soyle('temizlendi', { liste: eski, t });
  }

  // Takipten gelen eller: { id, tut: { var, x, y, birak } }. Her kıstırma bir kez başlar;
  // görünmeyen el, takip bir an şaşmış olabilir diye elindekini kısa süre daha tutar.
  eller(eller, t, onek = 'el') {
    for (const e of eller) {
      const id = onek + e.id;
      const k = this._kistir.get(id) || { var: false };
      this._kistir.set(id, { var: e.tut.var, t });
      if (e.tut.var) {
        if (!k.var) this._yeniden(id, e.tut.x, e.tut.y, t) || this.basla(id, e.tut.x, e.tut.y, t);
        else this.surdur(id, e.tut.x, e.tut.y, t);
      } else if (this.tutan.has(id)) {
        if (e.tut.birak) this.surdur(id, e.tut.birak.x, e.tut.birak.y, t);
        this.bitir(id, t);
      }
    }
    for (const [id, k] of this._kistir)
      if (t - k.t > KAYIP) {
        this._kistir.delete(id);
        this.bitir(id, t);
        this._son.delete(id);
      }
  }

  ellerGitti(t) {
    for (const id of this._kistir.keys()) this.bitir(id, t);
    this._kistir.clear();
  }
}
