// Pencere: iki elin başparmak ve işaret uçları arasında gerilen alan.
// Ekrandan ve el takibi kitaplığından bağımsızdır; kurallarını `npm test` sınar.

export const BASPARMAK = 4;
export const ISARET = 8;

const ACILMA = 0.08; // renklerin belirme süresi (sn)
const SOLMA = 0.15;

// Dört ucun dışbükey zarfı. Eller çaprazlansa, dönse, üst üste gelse de pencere
// kendini kesmez ve şekli sıçramaz. Birbirine değen uçlar tek köşe sayılır.
export function zarf(noktalar, enAz = 1.5) {
  const p = [...noktalar].sort((a, b) => a.x - b.x || a.y - b.y);
  const donus = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
  const yari = (dizi) => {
    const z = [];
    for (const n of dizi) {
      while (z.length > 1 && donus(z.at(-2), z.at(-1), n) <= 0) z.pop();
      z.push(n);
    }
    z.pop();
    return z;
  };
  const z = [...yari(p), ...yari(p.reverse())];
  const kose = z.filter((n, i) => {
    const s = z[(i + 1) % z.length];
    return Math.hypot(s.x - n.x, s.y - n.y) > enAz;
  });
  return kose.length > 2 && alan(kose) > enAz * enAz ? kose : [];
}

export function alan(kose) {
  let a = 0;
  kose.forEach((n, i) => {
    const s = kose[(i + 1) % kose.length];
    a += n.x * s.y - s.x * n.y;
  });
  return Math.abs(a) / 2;
}

// Her kenar [nx, ny, c]: nx*x + ny*y + c artıysa nokta o kenarın dışındadır.
export function kenarlar(kose) {
  return kose.map((n, i) => {
    const s = kose[(i + 1) % kose.length];
    const b = Math.hypot(s.x - n.x, s.y - n.y);
    const nx = (s.y - n.y) / b;
    const ny = (n.x - s.x) / b;
    return [nx, ny, -(nx * n.x + ny * n.y)];
  });
}

export class Pencere {
  constructor() {
    this.sifirla();
  }

  sifirla() {
    this.kose = [];
    this.acik = 0;
    this.hedef = 0;
  }

  // Yeni el konumları geldiğinde. İki el varsa pencere vardır.
  guncelle(eller) {
    this.hedef = eller.length > 1 ? 1 : 0;
    if (this.hedef) this.kose = zarf(eller.slice(0, 2).flatMap((e) => [e.nokta[ISARET], e.nokta[BASPARMAK]]));
  }

  // Her ekran karesinde: renkler hızla belirir, el gidince söner.
  adim(dt) {
    this.acik = this.hedef ? Math.min(1, this.acik + dt / ACILMA) : Math.max(0, this.acik - dt / SOLMA);
    return this;
  }
}
