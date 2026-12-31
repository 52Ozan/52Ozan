// Ekran üstü çizimler (2B tuval): çerçeve, sürgü, palet, isim çizgileri, durum yazısı.
// Keskin kalsın diye 3B sahneden ayrı, ekranın kendi çözünürlüğünde çizilir.

import { kis, yum } from './mat.js';

const MONO = '"Martian Mono", ui-monospace, Menlo, Consolas, monospace';
const BEYAZ = (a) => `rgba(244,247,255,${a})`;
const PALET = [
  ['#1b1d24', '#5d6470', '#aeb6c4', '#ffffff'],
  ['#4da3ff', '#ef3b32', '#fbe62e', '#55e6ee'],
  ['#0a0b0e', '#0a0b0e', '#ffffff', '#ffffff'],
  ['#8f2f26', '#c98a6a', '#e9c7a0', '#5e1c18'],
];

export class Hud {
  constructor(tuval) {
    this.tuval = tuval;
    this.c = tuval.getContext('2d');
    this.vurgu = new Map(); // düğme -> basılma anı
  }

  boyut(W, H, dpr) {
    Object.assign(this, { W, H, dpr });
    this.tuval.width = Math.round(W * dpr);
    this.tuval.height = Math.round(H * dpr);
  }

  bas(ad, t) {
    this.vurgu.set(ad, t);
  }

  // d: { etk, t, durum: [[ad, değer]...], durumG, denetim, eller }
  ciz({ etk, t, durum, durumG = 1, denetim = 1, imlec = true, ust = 0, sol = 0, bas = 0 }) {
    const { c, dpr, W, H } = this;
    c.setTransform(dpr, 0, 0, dpr, 0, 0);
    c.clearRect(0, 0, W, H);
    this.u = etk.ui.u;
    this.t = t;
    this._cerceve(etk, bas);
    this._isimler(etk);
    if (denetim > 0.01) this._denetimler(etk, denetim);
    if (durum && durumG > 0) this._durum(durum, durumG, ust, sol);
    if (imlec) this._imlecler(etk);
  }

  _cizgi(x0, y0, x1, y1) {
    const { c } = this;
    c.moveTo(x0, y0);
    c.lineTo(x1, y1);
  }
  _yari(v) {
    // ince çizgi pikselin ortasına otursun
    return (Math.floor(v * this.dpr) + 0.5) / this.dpr;
  }

  // ---------------------------------------------------------------- çerçeve

  // bas: kılavuzlar bu x'ten soldaki yazının üstüne taşmaz
  _cerceve(etk, bas) {
    const { c, W, H, u, t } = this;
    const f = etk.cerceve;
    const g = yum(f.g);
    if (g < 0.01) return;
    const [xa, xb] = [f.a[0], f.b[0]].map((v) => this._yari(v));
    const [ya, yb] = [f.a[1], f.b[1]].map((v) => this._yari(v));
    const x0 = Math.min(xa, xb);
    const x1 = Math.max(xa, xb);
    const y0 = Math.min(ya, yb);
    const y1 = Math.max(ya, yb);
    c.save();
    c.lineWidth = 1;
    // boydan boya kılavuzlar köşelerden dışarı uzar
    c.strokeStyle = BEYAZ(0.3 * g);
    c.beginPath();
    for (const x of [x0, x1]) this._cizgi(x, y0 - (y0 + 2) * g, x, y1 + (H - y1) * g);
    for (const y of [y0, y1]) this._cizgi(x0 - (x0 - bas + 2) * g, y, x1 + (W - x1) * g, y);
    c.stroke();
    c.strokeStyle = BEYAZ(0.72 * g);
    c.strokeRect(x0, y0, x1 - x0, y1 - y0);
    // kılavuz bölümleri
    c.strokeStyle = BEYAZ(0.42 * g);
    c.beginPath();
    const ara = 34 * u;
    for (let x = x0 % ara; x < W; x += ara) {
      if (x < bas) continue;
      const b = Math.round((x - x0) / ara) % 5 === 0 ? 7 : 3.5;
      this._cizgi(x, y0 - b, x, y0);
      this._cizgi(x, y1, x, y1 + b);
    }
    for (let y = y0 % ara; y < H; y += ara) {
      const b = Math.round((y - y0) / ara) % 5 === 0 ? 7 : 3.5;
      this._cizgi(x0 - b, y, x0, y);
      this._cizgi(x1, y, x1 + b, y);
    }
    c.stroke();
    // köşeler
    const k = 6.5 * u;
    const dolu = (x, y) => (x === xa && y === ya && f.tutan[0]) || (x === xb && y === yb && f.tutan[1]);
    for (const x of [x0, x1])
      for (const y of [y0, y1]) {
        c.fillStyle = dolu(x, y) ? 'rgba(255,232,240,.82)' : 'rgba(12,14,20,.35)';
        c.fillRect(x - k, y - k, k * 2, k * 2);
        c.strokeStyle = BEYAZ(0.95 * g);
        c.lineWidth = 1.3;
        c.strokeRect(x - k, y - k, k * 2, k * 2);
      }
    // köşenin yeri, ekranın payı olarak
    const b = Math.max(12, 14 * u);
    const sagda = x1 + b * 9 < etk.ui.panel.x || x1 + b * 9 < W * 0.8;
    c.font = `condensed 600 ${b}px ${MONO}`;
    c.textAlign = sagda ? 'left' : 'right';
    c.textBaseline = 'top';
    const tx = x1 + (sagda ? 1 : -1) * (k + 7 * u);
    this._yazi(`X ${(x1 / W).toFixed(4)}`, tx, y0 + k + 5 * u, BEYAZ(0.95 * g));
    this._yazi(`Y ${(1 - y0 / H).toFixed(4)}`, tx, y0 + k + 5 * u + b * 1.35, BEYAZ(0.95 * g));
    // küçük nokta sırası
    c.fillStyle = BEYAZ(0.8 * g);
    for (let i = 0; i < 6; i++) {
      if (Math.sin(t * 5 + i * 2.1) < -0.55) continue;
      c.fillRect(x0 - (18 + i * 7) * u, y1 + 11 * u, 2.4 * u, 2.4 * u);
    }
    c.restore();
  }

  // Parlak görüntü üstünde de okunsun diye harflerin arkası koyulaştırılır.
  _yazi(m, x, y, renk, kalin = 3.5) {
    const { c } = this;
    c.lineJoin = 'round';
    c.lineWidth = kalin;
    c.strokeStyle = `rgba(7,9,14,${0.5 * parseFloat(renk.split(',')[3])})`;
    c.strokeText(m, x, y);
    c.fillStyle = renk;
    c.fillText(m, x, y);
  }

  // ---------------------------------------------------------------- isimler

  _isimler(etk) {
    const { c } = this;
    const { ad, alt, dik } = etk.yazi || {};
    for (const e of etk.etiketler) {
      const g = yum(e.g) * yum(etk.opak, 0.3, 0.8);
      if (g < 0.01 || e.nx === undefined) continue;
      const s = e.yan;
      const bas = e.x - s * 9;
      // dirsekli kılavuz: isimden yatay gelir, noktaya eğik iner
      const egik = Math.min(Math.abs(e.ny - e.y) * 0.55, Math.abs(bas - e.nx) * 0.6);
      const dx = e.nx + s * egik;
      const yol = [[e.nx, e.ny], [dx, e.y], [bas, e.y]];
      const boy = Math.hypot(dx - e.nx, e.y - e.ny) + Math.abs(bas - dx);
      let kalan = boy * yum(g, 0, 0.6);
      c.beginPath();
      c.moveTo(...yol[0]);
      for (let i = 1; i < 3 && kalan > 0; i++) {
        const [ax, ay] = yol[i - 1];
        const [bx, by] = yol[i];
        const l = Math.hypot(bx - ax, by - ay) || 1;
        const k = Math.min(1, kalan / l);
        c.lineTo(ax + (bx - ax) * k, ay + (by - ay) * k);
        kalan -= l;
      }
      c.lineWidth = 3.4;
      c.strokeStyle = `rgba(7,9,14,${0.35 * g})`;
      c.stroke();
      c.lineWidth = 1.3;
      c.strokeStyle = BEYAZ(0.92 * g);
      c.stroke();
      c.beginPath();
      c.arc(e.nx, e.ny, 3.1, 0, 7);
      c.fillStyle = BEYAZ(g);
      c.fill();
      const y = yum(g, 0.45, 1);
      if (y <= 0 || e.x === undefined) continue;
      // Aydınlık görüntünün üstünde de okunsun: yazının arkasında koyu, ince bir zemin
      const sat = dik ? e.ad.split(' ').length : 1;
      const en = dik ? Math.max(...e.ad.split(' ').map((m) => m.length)) * ad * 0.6 : Math.max(e.ad.length * ad, e.alt.length * alt) * 0.6;
      const yuk = dik ? ad * 1.22 * sat + ad * 0.35 : ad * 1.25 + alt * 1.45;
      c.beginPath();
      c.roundRect(s < 0 ? e.x - en - 7 : e.x - 7, e.y - ad * 0.8, en + 14, yuk, 4);
      c.fillStyle = `rgba(9,11,17,${0.46 * y})`;
      c.fill();
      c.textAlign = s < 0 ? 'right' : 'left';
      c.textBaseline = 'middle';
      const kac = Math.ceil(e.ad.length * y);
      const yaz = (m, yy) => this._yazi(s < 0 ? m.slice(-kac) : m.slice(0, kac), e.x, yy, BEYAZ(y), 4.5);
      const buyuk = e.ad.toLocaleUpperCase('en');
      c.font = `condensed 700 ${ad}px ${MONO}`;
      if (dik) buyuk.split(' ').forEach((m, i) => yaz(m, e.y + i * ad * 1.22));
      else {
        yaz(buyuk, e.y);
        c.font = `condensed 500 ${alt}px ${MONO}`;
        this._yazi(e.alt, e.x, e.y + ad * 0.62 + alt * 0.78, `rgba(208,217,236,${0.96 * y})`, 4);
      }
    }
  }

  // ---------------------------------------------------------------- denetimler

  _kutucuk(r, g, bas) {
    const { c, u } = this;
    c.beginPath();
    c.roundRect(r.x, r.y, r.w, r.h, 9 * u);
    c.fillStyle = `rgba(${bas > 0 ? '225,232,248' : '168,176,194'},${(0.24 + 0.34 * bas) * g})`;
    c.fill();
  }
  _basim(ad) {
    return 1 - kis((this.t - (this.vurgu.get(ad) ?? -9)) / 0.35);
  }

  _denetimler(etk, G) {
    const { c, u } = this;
    const { panel, kapat, yol, palet, eksen, kutu: kutuD } = etk.ui;
    const surgu = etk.mod === 'serbest' ? (etk.kutu.acik ? 0 : 1) : yum(etk.cerceve.g);
    const kutu = etk.kutu.acik ? 1 : 0;
    if (surgu > 0.01) {
      const a = surgu * G;
      const serbest = etk.mod === 'serbest';
      const h = panel.h * (0.15 + 0.85 * surgu);
      this._kutucuk({ ...panel, h }, a, 0);
      c.save();
      c.globalAlpha = a * yum(surgu, 0.5, 1);
      // cetvel
      c.strokeStyle = BEYAZ(0.6);
      c.lineWidth = 1;
      c.beginPath();
      const x = this._yari(yol.x);
      this._cizgi(x, yol.y1, x, yol.y0);
      const n = 24;
      for (let i = 0; i <= n; i++) {
        const y = this._yari(yol.y0 + ((yol.y1 - yol.y0) * i) / n);
        const b = (i % 6 === 0 ? 11 : i % 3 === 0 ? 7 : 4.5) * u;
        const ic = 3.5 * u;
        this._cizgi(x - ic - b * 0.7, y, x - ic, y);
        this._cizgi(x + ic, y, x + ic + b * 0.7, y);
      }
      c.stroke();
      // dolu kısım ve kol
      const y = yol.y0 + (yol.y1 - yol.y0) * etk.surgu.s;
      const kalin = etk.surgu.tutan !== null;
      c.strokeStyle = '#fff';
      c.lineWidth = 4.2 * u;
      c.lineCap = 'round';
      if (etk.surgu.s > 0.004) {
        c.beginPath();
        this._cizgi(x, yol.y0, x, y);
        c.stroke();
      }
      const r = (kalin ? 10.5 : 8.5) * u;
      const is = c.createRadialGradient(x, y, r * 0.5, x, y, r * 3.6);
      is.addColorStop(0, `rgba(214,228,255,${kalin ? 0.75 : 0.42})`);
      is.addColorStop(1, 'rgba(214,228,255,0)');
      c.fillStyle = is;
      c.fillRect(x - r * 4, y - r * 4, r * 8, r * 8);
      c.beginPath();
      c.arc(x, y, r, 0, 7);
      c.fillStyle = '#fff';
      c.fill();
      c.beginPath();
      c.arc(x, y, r + 3.4 * u, 0, 7);
      c.lineWidth = 1.4;
      c.strokeStyle = BEYAZ(0.85);
      c.stroke();
      c.restore();
      this._kutucuk(eksen, a, this._basim('eksen'));
      this._eksenSimge(eksen, etk.surgu.eksen, a);
      if (serbest) {
        this._kutucuk(kutuD, a, this._basim('kutu'));
        this._kutuSimge(kutuD, a);
      }
      if (!serbest) this._carpi(kapat, a, this._basim('kapat'));
    }
    if (kutu) {
      this._kutucuk(kapat, G * yum(etk.kutu.g), this._basim('kapat'));
      this._carpi(kapat, G * yum(etk.kutu.g), 0);
    }
    this._kutucuk(palet, G, this._basim('palet'));
    this._paletSimge(palet, etk, G);
  }

  _carpi(r, a) {
    const { c, u } = this;
    const x = r.x + r.w / 2;
    const y = r.y + r.h / 2;
    const b = 11 * u;
    c.strokeStyle = BEYAZ(0.95 * a);
    c.lineWidth = 1.6;
    c.strokeRect(x - b, y - b, b * 2, b * 2);
    c.lineWidth = 2;
    c.lineCap = 'round';
    c.beginPath();
    const i = b * 0.52;
    this._cizgi(x - i, y - i, x + i, y + i);
    this._cizgi(x + i, y - i, x - i, y + i);
    c.stroke();
  }

  _paletSimge(r, etk, a) {
    const { c, u } = this;
    const b = 26 * u;
    const x = r.x + (r.w - b) / 2;
    const y = r.y + (r.h - b) / 2;
    c.save();
    c.globalAlpha = a;
    const bol = (p, k) => {
      const e = b / p.length;
      p.forEach((renk, i) => {
        c.fillStyle = renk;
        c.fillRect(x + i * e, y + b * (1 - k), e + 0.4, b * k);
      });
    };
    bol(PALET[etk.gor0], 1);
    bol(PALET[etk.gor], yum(etk.gec, 0, 0.8));
    c.strokeStyle = BEYAZ(0.95);
    c.lineWidth = 1.5;
    c.strokeRect(x - 0.5, y - 0.5, b + 1, b + 1);
    c.restore();
  }

  // Kesit yönü: küçük bir kutunun içindeki parlak düzlem
  _eksenSimge(r, i, a) {
    const { c, u } = this;
    const b = 10.5 * u;
    const m = { x: r.x + r.w / 2, y: r.y + r.h / 2 };
    const p = (x, y, z) => [m.x + (x * 0.86 - z * 0.62) * b, m.y + (-y * 0.86 + z * 0.34 - x * 0.0) * b];
    const dort = (l) => {
      c.beginPath();
      l.forEach((q, k) => (k ? c.lineTo(...q) : c.moveTo(...q)));
      c.closePath();
    };
    c.lineJoin = 'round';
    c.strokeStyle = BEYAZ(0.62 * a);
    c.lineWidth = 1.2;
    dort([p(-1, -1, 1), p(1, -1, 1), p(1, 1, 1), p(-1, 1, 1)]);
    c.stroke();
    dort([p(-1, 1, 1), p(1, 1, 1), p(1, 1, -1), p(-1, 1, -1)]);
    c.stroke();
    dort([p(1, -1, 1), p(1, 1, 1), p(1, 1, -1), p(1, -1, -1)]);
    c.stroke();
    dort(
      [
        [p(-1, -1, 0), p(1, -1, 0), p(1, 1, 0), p(-1, 1, 0)],
        [p(0, -1, 1), p(0, 1, 1), p(0, 1, -1), p(0, -1, -1)],
        [p(-1, 0, 1), p(1, 0, 1), p(1, 0, -1), p(-1, 0, -1)],
      ][i],
    );
    c.fillStyle = BEYAZ(0.85 * a);
    c.fill();
  }

  // Kesme kutusu: köşesi kesik küp
  _kutuSimge(r, a) {
    const { c, u } = this;
    const b = 10.5 * u;
    const m = { x: r.x + r.w / 2, y: r.y + r.h / 2 };
    const p = ([x, y, z]) => [m.x + (x * 0.86 - z * 0.62) * b, m.y + (-y * 0.86 + z * 0.34) * b];
    const cok = (...l) => {
      c.beginPath();
      l.forEach((q, k) => (k ? c.lineTo(...p(q)) : c.moveTo(...p(q))));
      c.closePath();
    };
    c.lineJoin = 'round';
    const ic = [[[0, 0, 1], [1, 0, 1], [1, 0, 0], [0, 0, 0], 0.95], [[0, 0, 1], [0, 1, 1], [0, 1, 0], [0, 0, 0], 0.62], [[0, 1, 0], [1, 1, 0], [1, 0, 0], [0, 0, 0], 0.4]];
    for (const l of ic) {
      cok(...l.slice(0, 4));
      c.fillStyle = BEYAZ(l[4] * a);
      c.fill();
    }
    c.strokeStyle = BEYAZ(0.8 * a);
    c.lineWidth = 1.2;
    cok([-1, -1, 1], [1, -1, 1], [1, 0, 1], [0, 0, 1], [0, 1, 1], [-1, 1, 1]);
    c.stroke();
    cok([-1, 1, 1], [0, 1, 1], [0, 1, 0], [1, 1, 0], [1, 1, -1], [-1, 1, -1]);
    c.stroke();
    cok([1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 0], [1, 0, 0], [1, 0, 1]);
    c.stroke();
  }

  // ---------------------------------------------------------------- durum yazısı

  _durum(satir, g, ust, sol) {
    const { c, u } = this;
    const b = kis(14.5 * u, 12, 21);
    c.font = `condensed 500 ${b}px ${MONO}`;
    c.textAlign = 'left';
    c.textBaseline = 'top';
    const x = 24 * u + sol;
    let y = 24 * u + ust;
    let kalan = Math.floor(satir.reduce((a, [k, v]) => a + k.length + String(v).length + 3, 0) * g);
    for (const [k, v] of satir) {
      if (kalan <= 0) break;
      const ad = k.slice(0, kalan);
      this._yazi(ad, x, y, `rgba(196,206,228,.92)`);
      kalan -= k.length + 3;
      if (kalan > 0 && v !== '') this._yazi(String(v).slice(0, kalan), x + b * 0.66 * 11, y, BEYAZ(0.98));
      kalan -= String(v).length;
      y += b * 1.5;
    }
    if (g < 1) {
      c.fillStyle = BEYAZ(0.9);
      c.fillRect(x, y, b * 0.6, b * 1.05);
    }
  }

  // ---------------------------------------------------------------- parmak imleçleri

  _imlecler(etk) {
    const { c, u } = this;
    for (const n of etk.noktalar || []) {
      if (n.fare || !n.el) continue;
      const k = etk.kol.get(n.id);
      if (k?.rol === 'cerceve' || n.id === etk.tasiyan?.id) continue;
      const y = kis(1 - (n.el.aciklik - 0.22) / 0.4);
      if (y <= 0.02 && !n.var) continue;
      const r = (n.var ? 7 : 7 + 12 * (1 - y)) * u;
      c.beginPath();
      c.arc(n.x, n.y, r, 0, 7);
      if (n.var) {
        c.fillStyle = 'rgba(255,240,246,.85)';
        c.fill();
      }
      c.lineWidth = 1.5;
      c.strokeStyle = BEYAZ(n.var ? 0.95 : 0.65 * y);
      c.stroke();
    }
  }
}
