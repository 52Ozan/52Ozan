// Işık efektleri: parmak uçları, izler, kıvılcımlar, halkalar, nota geçmişi ve teller.

import { notaRengi } from './nota.js';
import { sapma } from './teller.js';

// başparmak kor, işaret gül, orta mor, yüzük buz, serçe beyaz
export const PARMAK_RENGI = [
  [1, 0.5, 0.16],
  [1, 0.24, 0.42],
  [0.66, 0.38, 1],
  [0.32, 0.82, 0.92],
  [0.95, 0.96, 0.88],
];
const BEYAZ = [1, 1, 1];
const TUTUS = [1, 0.62, 0.94];
const IZ_OMRU = 0.6;
const N = 41; // tel başına nokta

const sinirla = (x, a, b) => Math.min(b, Math.max(a, x));
const gurultu = (a, b) => {
  const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453;
  return (s - Math.floor(s)) * 2 - 1;
};

export class Efektler {
  constructor() {
    this.izler = new Map();
    this.kivilcim = [];
    this.halkalar = [];
    this.gecmis = [];
    this.xs = new Float32Array(N);
    this.ys = new Float32Array(N);
    this.sade = false; // hareketi azalt
    this.W = 1280;
    this.H = 720;
    this.k = 1;
  }

  boyutla(W, H) {
    this.W = W;
    this.H = H;
    this.k = sinirla(Math.sqrt(W * H) / 960, 0.62, 2.4);
    this.izler.clear();
  }

  // Her takip karesinde bir kez
  izEkle(eller, t) {
    for (const el of eller) {
      el.uclar.forEach((u, i) => {
        if (!u) return;
        const ad = el.id + ':' + i;
        let iz = this.izler.get(ad);
        if (!iz) this.izler.set(ad, (iz = { i, n: [] }));
        const son = iz.n.at(-1);
        const hiz = son ? Math.hypot(u.x - son.x, u.y - son.y) / Math.max(t - son.t, 1 / 240) / el.boy : 0;
        if (son && (t - son.t > 0.3 || hiz > 60)) iz.n = [];
        iz.n.push({ x: u.x, y: u.y, t, hiz });
      });
    }
    for (const [ad, iz] of this.izler) {
      while (iz.n.length && t - iz.n[0].t > IZ_OMRU) iz.n.shift();
      if (!iz.n.length) this.izler.delete(ad);
    }
  }

  calindi({ tel, x, y, gidis, siddet, t }) {
    const renk = notaRengi(tel.nota);
    this.gecmis.push({ t, nota: tel.nota, siddet, renk });
    if (this.gecmis.length > 120) this.gecmis.shift();
    if (this.sade) return;
    const k = this.k;
    this.halkalar.push({ x, y, t, renk, siddet, R: (34 + 52 * siddet) * k });
    const aci0 = Math.atan2(gidis.y, gidis.x);
    const n = Math.round(12 + 26 * siddet);
    for (let i = 0; i < n; i++) {
      const a = aci0 + (Math.random() - 0.5) * 2.5;
      const v = (70 + 330 * Math.random() ** 1.6) * (0.55 + 0.75 * siddet) * k;
      this.kivilcim.push({
        x: x + (Math.random() - 0.5) * 8 * k,
        y: y + (Math.random() - 0.5) * 8 * k,
        vx: Math.cos(a) * v,
        vy: Math.sin(a) * v,
        t,
        omur: 0.28 + 0.5 * Math.random(),
        renk: Math.random() < 0.5 ? BEYAZ : renk,
      });
    }
  }

  // Silinen tel ışık tozuna döner.
  dagildi(tel, t) {
    if (this.sade) return;
    const renk = notaRengi(tel.nota);
    const L = Math.hypot(tel.b.x - tel.a.x, tel.b.y - tel.a.y);
    const n = Math.round(sinirla(L / (7 * this.k), 16, 70));
    for (let i = 0; i < n; i++) {
      const s = (i + Math.random()) / n;
      this.kivilcim.push({
        x: tel.a.x + (tel.b.x - tel.a.x) * s,
        y: tel.a.y + (tel.b.y - tel.a.y) * s,
        vx: (Math.random() - 0.5) * 60 * this.k,
        vy: (Math.random() * 80 - 60) * this.k,
        t,
        omur: 0.5 + 0.7 * Math.random(),
        renk,
      });
    }
  }

  yerlesti(tel, t) {
    if (this.sade) return;
    const renk = notaRengi(tel.nota);
    for (const p of [tel.a, tel.b]) this.halkalar.push({ x: p.x, y: p.y, t, renk, siddet: 0.35, R: 26 * this.k });
  }

  // ---------------------------------------------------------------- çizim

  ciz(z, { teller, eller, t, dt, iskelet = false, gecmis = true }) {
    this._teller(z, teller, eller, t);
    this._izler(z, t);
    this._eller(z, eller, t, iskelet);
    this._halkalar(z, t);
    this._kivilcimlar(z, t, dt);
    if (gecmis) this._gecmis(z, t);
  }

  _teller(z, teller, eller, t) {
    const { xs, ys, k } = this;
    for (const tel of teller) {
      const { a, b } = tel;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const L = Math.hypot(dx, dy) || 1;
      const nx = -dy / L;
      const ny = dx / L;
      const renk = tel.nota === null ? BEYAZ : notaRengi(tel.nota);
      const gecen = t - tel.sonCalma;
      const parlak = gecen >= 0 && gecen < 4 ? tel.siddet * Math.exp(-gecen / 0.34) + 0.35 * tel.siddet * Math.exp(-gecen / 1.3) : 0;
      const dogus = sinirla((t - tel.dogum) / 0.28, 0, 1);
      if (dogus <= 0) continue;
      const elde = tel.tutan.a !== null || tel.tutan.b !== null || tel.tutan.govde !== null;
      let guc = (elde ? 1 : 0.88) * dogus + parlak * 0.45;
      if (tel.kisa) guc *= 0.35 + 0.15 * Math.sin(t * 22);

      const egri = (faz, oran) => {
        for (let i = 0; i < N; i++) {
          const s = i / (N - 1);
          const y = sapma(tel, s, t, faz) * oran;
          xs[i] = a.x + dx * s + nx * y;
          ys[i] = a.y + dy * s + ny * y;
        }
      };
      const titrer = gecen >= 0 && gecen < 1.6;
      if (titrer && !this.sade) {
        // Titreşimin gözde bıraktığı soluk çizgiler
        for (const [faz, oran] of [
          [0.9, 1],
          [2.1, 1.05],
          [3.6, 0.95],
        ]) {
          egri(faz, oran);
          z.serit(xs, ys, N, renk, 0.42 * tel.siddet * Math.exp(-gecen / 0.42), 0.7 * k, 0);
        }
      }
      if (titrer) egri(0, 1);
      else {
        xs[0] = a.x;
        ys[0] = a.y;
        xs[1] = b.x;
        ys[1] = b.y;
      }
      z.serit(xs, ys, titrer ? N : 2, renk, guc, (1.5 + parlak * 2) * k, (5.6 + parlak * 2.4) * k);

      for (const uc of ['a', 'b']) {
        const p = tel[uc];
        if (tel.tutan[uc] !== null) {
          const nabiz = 1 + 0.07 * Math.sin(t * 9 + (uc === 'a' ? 0 : 2));
          z.nokta(p.x, p.y, TUTUS, 0.85, 5.6 * k, 6 * k, 0.55);
          z.halka(p.x, p.y, 13.5 * k * nabiz, TUTUS, 1, 1.25 * k, 2.2 * k);
        } else z.nokta(p.x, p.y, renk, 1 * dogus + parlak * 0.4, 3.7 * k, 4.6 * k, 0.8);
      }

      // Yaklaşan parmak teli hafifçe parlatır: derinlik hissi verir.
      for (const el of eller) {
        if (el.tut.var) continue;
        el.uclar.forEach((u, i) => {
          if (!u) return;
          const s = ((u.x - a.x) * dx + (u.y - a.y) * dy) / (L * L);
          if (s < 0 || s > 1) return;
          const d = Math.abs((u.x - a.x) * nx + (u.y - a.y) * ny);
          const yakin = 1 - d / (34 * k);
          if (yakin > 0) z.nokta(a.x + dx * s, a.y + dy * s, PARMAK_RENGI[i], 0.55 * yakin * yakin, 2.6 * k, 9 * k, 0.5);
        });
      }
    }
  }

  _izler(z, t) {
    const { k } = this;
    const tik = Math.floor(t * 18);
    for (const { i, n } of this.izler.values()) {
      const renk = PARMAK_RENGI[i];
      let onceki = null;
      for (let j = n.length - 1; j >= 0; j--) {
        const p = n[j];
        const yas = 1 - (t - p.t) / IZ_OMRU;
        if (yas <= 0) break;
        const hizli = sinirla(p.hiz / 7, 0, 1);
        // Durgun parmakta iz, titrek bir elektrik kıvılcımına dönüşür.
        const oyna = this.sade ? 0 : (1 - hizli) * (1 - yas) * 5.5 * k;
        const x = p.x + gurultu(j + i * 7, tik) * oyna;
        const y = p.y + gurultu(j + i * 13, tik + 5) * oyna;
        const g = yas ** 1.5 * (0.26 + 0.7 * hizli);
        const r = (0.55 + 2.5 * hizli * yas) * k;
        if (onceki) z.parca(onceki.x, onceki.y, x, y, renk, onceki.g, g, onceki.r, r, 3 * k * hizli, 0.3);
        if (hizli > 0.3) z.nokta(x, y, renk, g * 0.8, 1.5 * k, 0, 0.85);
        onceki = { x, y, g, r };
      }
    }
  }

  _eller(z, eller, t, iskelet) {
    const { k } = this;
    for (const el of eller) {
      const gor = el.gorunum ?? 1;
      if (iskelet && el.nokta) {
        for (const [a, b] of KEMIK) {
          const p = el.nokta[a];
          const q = el.nokta[b];
          z.parca(p.x, p.y, q.x, q.y, [1, 0.13, 0.1], 0.6 * gor, 0.6 * gor, 1.1 * k, 1.1 * k, 0, 0.05);
        }
        for (const p of el.nokta) z.nokta(p.x, p.y, [0.75, 0.98, 0.2], 0.9 * gor, 2.3 * k, 0, 0.1);
      }
      el.uclar.forEach((u, i) => {
        if (!u) return;
        const s = 0.9 + 0.1 * Math.sin(t * 7 + i * 1.9 + el.id * 3);
        const r = PARMAK_RENGI[i];
        z.nokta(u.x, u.y, r, 1.05 * s * gor, 2.4 * k, 7.2 * k, 0.85);
      });
    }
  }

  _halkalar(z, t) {
    this.halkalar = this.halkalar.filter((h) => t - h.t < 0.6);
    for (const h of this.halkalar) {
      const o = (t - h.t) / 0.6;
      if (o < 0) continue;
      const R = h.R * (1 - (1 - o) ** 2.6) + 5 * this.k;
      z.halka(h.x, h.y, R, h.renk, (1 - o) ** 1.7 * (0.35 + 0.6 * h.siddet), 1.05 * this.k, 2.4 * this.k);
      if (o < 0.25) z.nokta(h.x, h.y, h.renk, (1 - o / 0.25) * 0.9 * h.siddet, 5 * this.k, 9 * this.k, 0.7);
    }
  }

  _kivilcimlar(z, t, dt) {
    const sur = Math.exp(-dt * 2.6);
    this.kivilcim = this.kivilcim.filter((p) => t - p.t < p.omur);
    if (this.kivilcim.length > 900) this.kivilcim.splice(0, this.kivilcim.length - 900);
    for (const p of this.kivilcim) {
      p.vx *= sur;
      p.vy = p.vy * sur + 190 * this.k * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      const o = Math.max(0, 1 - (t - p.t) / p.omur);
      const u = 0.045;
      z.parca(p.x, p.y, p.x - p.vx * u, p.y - p.vy * u, p.renk, 1.15 * o, 0.2 * o, 1.05 * this.k, 0.6 * this.k, 0, 0.6);
    }
  }

  // Çalınan notalar altta sağdan sola akar; yüksekliği sesin inceliğidir.
  _gecmis(z, t) {
    const { W, H, k } = this;
    this.gecmis = this.gecmis.filter((g) => t - g.t < 11);
    for (const g of this.gecmis) {
      const s = t - g.t;
      const x = W * 0.965 - s * W * 0.052;
      const y = H * 0.985 - ((g.nota - 45) / 46) * H * 0.055;
      const o = sinirla(s / 0.15, 0, 1) * sinirla((11 - s) / 4, 0, 1);
      z.nokta(x, y, g.renk, 0.8 * o, (1.8 + 1.7 * g.siddet) * k, 4.5 * k, 0.65);
    }
  }
}

export const KEMIK = [
  [0, 1],
  [1, 2],
  [2, 3],
  [3, 4],
  [0, 5],
  [5, 6],
  [6, 7],
  [7, 8],
  [5, 9],
  [9, 10],
  [10, 11],
  [11, 12],
  [9, 13],
  [13, 14],
  [14, 15],
  [15, 16],
  [13, 17],
  [17, 18],
  [18, 19],
  [19, 20],
  [0, 17],
];

// ------------------------------------------------------------------ yazılar

const YAZI = 'Newsreader, Georgia, serif';

// Nota adları ve durum satırı: ışık katmanından ayrı, tam çözünürlükte, keskin.
export function yazilariCiz(c, { teller, W, H, dpr, t, ad, durum, ust = 0, sol = 0 }) {
  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  c.clearRect(0, 0, W, H);
  const k = sinirla(Math.sqrt(W * H) / 960, 0.66, 2);
  c.lineJoin = 'round';
  c.textBaseline = 'alphabetic';
  const yaz = (metin, x, y, boy, kalin, saydam = 1, hiza = 'left') => {
    c.globalAlpha = saydam;
    c.textAlign = hiza;
    c.font = `italic ${kalin} ${boy}px ${YAZI}`;
    c.lineWidth = Math.max(2, boy * 0.11);
    c.strokeStyle = 'rgba(20,13,17,.62)';
    c.strokeText(metin, x, y);
    c.fillStyle = '#fff';
    c.fillText(metin, x, y);
  };

  for (const tel of teller) {
    if (tel.nota === null) continue;
    const elde = tel.tutan.a !== null || tel.tutan.b !== null;
    const metin = ad(tel.nota);
    if (elde) {
      const mx = (tel.a.x + tel.b.x) / 2;
      const my = (tel.a.y + tel.b.y) / 2;
      const boy = 38 * k;
      const silinir = tel.kisa && !tel.yeni;
      if (tel.kisa && !silinir) continue;
      yaz(silinir ? 'bırakınca silinir' : metin, mx, Math.max(boy * 1.1 + ust, my - 17 * k), silinir ? 22 * k : boy, 500, 1, 'center');
    } else {
      const g = sinirla((t - tel.dogum) / 0.4, 0, 1);
      const p = tel.a.x <= tel.b.x ? tel.a : tel.b;
      yaz(metin, p.x + 16 * k, p.y - 11 * k, Math.max(14, 17 * k), 700, 0.95 * g);
    }
  }
  if (durum) {
    const g = t - durum.t;
    const o = sinirla(g / 0.12, 0, 1) * sinirla((3.4 - g) / 0.9, 0, 1);
    if (o > 0) yaz(durum.yazi, 20 * k + sol, 40 * k + ust, Math.max(20, 25 * k), 500, o);
  }
  c.globalAlpha = 1;
}
