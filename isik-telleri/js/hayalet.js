// Açılıştaki hayalet eller: enstrümanın nasıl çalındığını gösterir.
// Eller gerçek takip verisi gibi TelAlani'na girer; teli onlar kurar, onlar çalar.

import { notadanBoy } from './nota.js';

// 21 el noktası, bilekten orta parmak köküne uzaklık = 1. x: başparmak yönü, y: yukarı.
const POZ = {
  acik: [
    [0, 0], [0.3, 0.16], [0.55, 0.42], [0.74, 0.68], [0.9, 0.9],
    [0.27, 0.97], [0.36, 1.4], [0.41, 1.66], [0.45, 1.88],
    [0.03, 1], [0.06, 1.48], [0.08, 1.77], [0.09, 2.0],
    [-0.19, 0.94], [-0.23, 1.37], [-0.25, 1.63], [-0.26, 1.84],
    [-0.4, 0.82], [-0.5, 1.13], [-0.55, 1.32], [-0.59, 1.48],
  ],
  tut: [
    [0, 0], [0.31, 0.14], [0.6, 0.36], [0.84, 0.6], [0.98, 0.84],
    [0.27, 0.97], [0.62, 1.24], [0.86, 1.12], [1.0, 0.92],
    [0.03, 1], [0.32, 1.38], [0.52, 1.42], [0.68, 1.36],
    [-0.19, 0.94], [0.02, 1.32], [0.18, 1.42], [0.32, 1.42],
    [-0.4, 0.82], [-0.28, 1.12], [-0.17, 1.24], [-0.06, 1.3],
  ],
  isaret: [
    [0, 0], [0.3, 0.15], [0.52, 0.4], [0.56, 0.68], [0.46, 0.88],
    [0.27, 0.97], [0.42, 1.4], [0.5, 1.66], [0.56, 1.9],
    [0.03, 1], [0.13, 1.33], [0.17, 1.2], [0.15, 1.02],
    [-0.19, 0.94], [-0.12, 1.24], [-0.07, 1.12], [-0.07, 0.95],
    [-0.4, 0.82], [-0.35, 1.06], [-0.3, 0.98], [-0.28, 0.84],
  ],
};
const TUT_YERI = [0.99, 0.88];
const UC_YERI = POZ.isaret[8];

const yumusa = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
const kar = (a, b, o) => a + (b - a) * o;

// yan: 1 → soldaki el (başparmak sağa bakar), -1 → sağdaki el
function elNoktalari({ x, y, boy, aci, yan, poz }) {
  const c = Math.cos(aci);
  const s = Math.sin(aci);
  return poz.map(([px, py]) => {
    const u = px * yan;
    return { x: x + (u * c + py * s) * boy, y: y + (u * s - py * c) * boy };
  });
}

const pozKar = (a, b, o) => a.map((p, i) => [kar(p[0], b[i][0], o), kar(p[1], b[i][1], o)]);

// Bir el noktasının istenen yere gelmesi için bileğin yeri
function bilek([hx, hy], [px, py], boy, aci, yan) {
  const c = Math.cos(aci);
  const s = Math.sin(aci);
  const u = px * yan;
  return [hx - (u * c + py * s) * boy, hy - (u * s - py * c) * boy];
}

const DONGU = 13.2;

export class Hayalet {
  // alan: gösterinin ekrandaki yeri { x, y, w, h }
  constructor() {
    this.tuval = document.createElement('canvas');
    this.tuval.width = 640;
    this.c = this.tuval.getContext('2d');
    this.bas = null;
    this.tur = -1;
  }

  yerlestir(alan, W, H, olcek) {
    this.alan = alan;
    this.W = W;
    this.H = H;
    this.boy = Math.min(alan.h * 0.23, alan.w * 0.13);
    const { x, y, w, h } = alan;
    const mx = x + w / 2;
    this.teller = [
      [84, 0.27],
      [79, 0.43],
      [74, 0.59],
    ].map(([nota, o]) => {
      const boy = Math.min(notadanBoy(nota, olcek), w * 0.72);
      return { a: [mx - boy / 2, y + h * o + boy * 0.02], b: [mx + boy / 2, y + h * o - boy * 0.02] };
    });
    this.tuval.height = Math.max(64, Math.round((640 * H) / W));
    this.bas = null;
  }

  // Döner: { eller, yeni } — yeni: döngü başa sardı, eski teller silinmeli
  adim(t) {
    if (this.bas === null) this.bas = t;
    const g = t - this.bas;
    const tur = Math.floor(g / DONGU);
    const yeni = tur !== this.tur;
    this.tur = tur;
    const z = g - tur * DONGU;
    const { boy, teller, alan } = this;
    const uzak = [
      [alan.x + alan.w * 0.02, alan.y + alan.h * 1.05],
      [alan.x + alan.w * 0.98, alan.y + alan.h * 1.05],
    ];
    const eller = [1, -1].map((yan, i) => {
      const uc = i ? 'b' : 'a';
      const aci = yan * 0.42;
      // Kurma: üç tel, her biri 1,9 sn
      let hedef = null;
      let kapali = 0;
      let isaret = 0;
      for (let n = 0; n < 3; n++) {
        const b = 0.5 + n * 1.9;
        if (z < b - 0.35 || z > b + 1.55) continue;
        const son = teller[n][uc];
        const orta = [(teller[n].a[0] + teller[n].b[0]) / 2 + (i ? 1 : -1) * alan.w * 0.035, (teller[n].a[1] + teller[n].b[1]) / 2];
        const acil = yumusa((z - b - 0.22) / 0.85);
        hedef = [kar(orta[0], son[0], acil), kar(orta[1], son[1], acil) - Math.sin(acil * Math.PI) * boy * 0.12];
        kapali = yumusa((z - b + 0.12) / 0.2) * (1 - yumusa((z - b - 1.18) / 0.16));
      }
      let bilekYeri;
      if (hedef) bilekYeri = bilek(hedef, TUT_YERI, boy, aci, yan);
      else if (z > 6.0 && z < 12.2) {
        // Çalma: sırayla süpürme
        isaret = 1;
        const vur = i ? [6.75, 8.55, 10.05, 10.95] : [7.65, 9.3, 10.5];
        const ust = teller[0][uc][1] - boy * 0.62;
        const alt = teller[2][uc][1] + boy * 0.62;
        const sx = kar(teller[1].a[0], teller[1].b[0], i ? 0.7 : 0.3);
        let y = ust;
        vur.forEach((v, k) => {
          const o = yumusa((z - v) / 0.42);
          y = k % 2 ? kar(alt, ust, o) * (z >= v) + y * (z < v) : kar(ust, alt, o) * (z >= v) + y * (z < v);
        });
        bilekYeri = bilek([sx + Math.sin(z * 1.3 + i) * boy * 0.12, y], UC_YERI, boy, aci * 0.6, yan);
      } else bilekYeri = uzak[i];
      return { yan, i, aci: isaret ? aci * 0.6 : aci, bilekYeri, kapali, isaret };
    });

    // Bölümler arasında eller yumuşak geçer.
    this.onceki ??= eller.map((e) => ({ x: e.bilekYeri[0], y: e.bilekYeri[1], kapali: 0, isaret: 0, aci: e.aci }));
    const dt = Math.min(0.05, Math.max(0, t - (this.sonT ?? t)));
    this.sonT = t;
    const cikti = eller.map((e, i) => {
      const o = this.onceki[i];
      const f = 1 - Math.exp(-dt * 26);
      o.x = kar(o.x, e.bilekYeri[0], f);
      o.y = kar(o.y, e.bilekYeri[1], f);
      o.isaret = kar(o.isaret, e.isaret, 1 - Math.exp(-dt * 14));
      o.aci = kar(o.aci, e.aci, f);
      o.kapali = e.kapali;
      const poz = pozKar(pozKar(POZ.acik, POZ.isaret, o.isaret), POZ.tut, o.kapali);
      const nokta = elNoktalari({ x: o.x, y: o.y, boy, aci: o.aci, yan: e.yan, poz });
      const tx = (nokta[4].x + nokta[8].x) / 2;
      const ty = (nokta[4].y + nokta[8].y) / 2;
      const gorunum = yumusa(z / 0.5) * (1 - yumusa((z - 12.3) / 0.6));
      return {
        id: 1 + i,
        boy,
        nokta,
        uclar: [4, 8, 12, 16, 20].map((k) => nokta[k]),
        tut: { var: e.kapali > 0.9, x: tx, y: ty, birak: null },
        gorunum,
      };
    });
    return { eller: cikti, yeni, sonme: 1 - yumusa((z - 12.3) / 0.7) };
  }

  // Kamera yerine geçen görüntü: loş oda ve ellerin yumuşak gövdesi
  ciz(eller) {
    const { c, tuval, W } = this;
    const o = tuval.width / W;
    const w = tuval.width;
    const h = tuval.height;
    const g = c.createRadialGradient(w * 0.62, h * 0.3, 0, w * 0.6, h * 0.42, Math.hypot(w, h) * 0.72);
    g.addColorStop(0, '#a48f97');
    g.addColorStop(0.55, '#75636b');
    g.addColorStop(1, '#40343a');
    c.globalAlpha = 1;
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);
    if (!eller) return tuval;
    for (const el of eller) this._el(el, o);
    c.globalAlpha = 1;
    return tuval;
  }
  // Eli ayrı bir tuvale tek parça siluet olarak çizer, gölgelendirir, sonra odaya yerleştirir.
  _el(el, o) {
    const e = (this.elTuvali ??= document.createElement('canvas'));
    if (e.width !== this.tuval.width || e.height !== this.tuval.height) {
      e.width = this.tuval.width;
      e.height = this.tuval.height;
    }
    const c = e.getContext('2d');
    const p = el.nokta.map((n) => [n.x * o, n.y * o]);
    const b = el.boy * o;
    const yol = (dizi) => {
      c.beginPath();
      for (const k of dizi) c.lineTo(...p[k]);
    };
    c.globalCompositeOperation = 'source-over';
    c.clearRect(0, 0, e.width, e.height);
    c.lineCap = c.lineJoin = 'round';
    c.strokeStyle = c.fillStyle = '#3b2b31';
    // kol: avucun içinden başlar, bilekte incedir, aşağıda karanlığa karışır
    const kx = p[0][0] - (p[9][0] - p[0][0]) * 2.6;
    const ky = p[0][1] - (p[9][1] - p[0][1]) * 2.6;
    const nx = -(p[9][1] - p[0][1]);
    const ny = p[9][0] - p[0][0];
    const bx = p[0][0] + (p[9][0] - p[0][0]) * 0.3;
    const by = p[0][1] + (p[9][1] - p[0][1]) * 0.3;
    const lx = p[0][0] - (p[9][0] - p[0][0]) * 0.35;
    const ly = p[0][1] - (p[9][1] - p[0][1]) * 0.35;
    c.beginPath();
    c.moveTo(bx + nx * 0.3, by + ny * 0.3);
    c.lineTo(bx - nx * 0.3, by - ny * 0.3);
    c.quadraticCurveTo(p[0][0] - nx * 0.24, p[0][1] - ny * 0.24, lx - nx * 0.26, ly - ny * 0.26);
    c.lineTo(kx - nx * 0.45, ky - ny * 0.45);
    c.lineTo(kx + nx * 0.45, ky + ny * 0.45);
    c.lineTo(lx + nx * 0.26, ly + ny * 0.26);
    c.quadraticCurveTo(p[0][0] + nx * 0.24, p[0][1] + ny * 0.24, bx + nx * 0.3, by + ny * 0.3);
    c.closePath();
    c.fill();
    c.lineWidth = b * 0.3;
    yol([0, 1, 5, 9, 13, 17]);
    c.closePath();
    c.fill();
    c.stroke();
    for (const [dizi, kal] of [
      [[17, 18, 19, 20], 0.17],
      [[13, 14, 15, 16], 0.195],
      [[9, 10, 11, 12], 0.205],
      [[5, 6, 7, 8], 0.195],
      [[1, 2, 3, 4], 0.22],
    ]) {
      c.lineWidth = b * kal;
      yol(dizi);
      c.stroke();
    }
    // Parmak uçlarındaki ışık, elin üstüne hafifçe vurur; kol aşağıda söner.
    c.globalCompositeOperation = 'source-atop';
    const [ox, oy] = [p[12][0], p[12][1]];
    let g = c.createRadialGradient(ox, oy, 0, ox, oy, b * 2);
    g.addColorStop(0, 'rgba(150,108,112,.75)');
    g.addColorStop(1, 'rgba(150,108,112,0)');
    c.fillStyle = g;
    c.fillRect(0, 0, e.width, e.height);
    c.globalCompositeOperation = 'destination-in';
    g = c.createLinearGradient(p[0][0], p[0][1], kx, ky);
    g.addColorStop(0, '#000');
    g.addColorStop(0.95, 'rgba(0,0,0,0)');
    c.fillStyle = g;
    c.fillRect(0, 0, e.width, e.height);
    this.c.globalAlpha = 0.92 * (el.gorunum ?? 1);
    this.c.drawImage(e, 0, 0);
  }
}
