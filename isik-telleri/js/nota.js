// Nota adları, diziler ve "tel boyu ↔ nota" bağıntısı.

export const HARF = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
export const HECE = ['Do', 'Do#', 'Re', 'Re#', 'Mi', 'Fa', 'Fa#', 'Sol', 'Sol#', 'La', 'La#', 'Si'];

export const DIZILER = {
  kromatik: { ad: 'Kromatik', adim: [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] },
  major: { ad: 'Majör', adim: [0, 2, 4, 5, 7, 9, 11] },
  minor: { ad: 'Minör', adim: [0, 2, 3, 5, 7, 8, 10] },
  pentatonik: { ad: 'Pentatonik', adim: [0, 2, 4, 7, 9] },
  hicaz: { ad: 'Hicaz', adim: [0, 1, 4, 5, 7, 8, 10] },
};

export const EN_KALIN = 40; // E2
export const EN_INCE = 91; // G6

// Örnek videodan ölçüldü: E6 teli kadraj genişliğinin %8,3'ü,
// her yarım ton pesleşme teli %1,83 uzatıyor.
const SIFIR_NOTA = 88;
const SIFIR_BOY = 0.083;
const YARIM_TON = 0.0183;

// Bundan kısa tel ses vermez; bırakılırsa silinir.
export const EN_KISA = 0.042;

const sinirla = (x, a, b) => Math.min(b, Math.max(a, x));

// Dik ekranda kadraj dar olduğundan notalar biraz daha seyrek dizilir.
export const olcekHesapla = (W, H) => W * sinirla(1 + (H / W - 1) * 0.35, 1, 1.2);

export const boydanNota = (boy, olcek) => SIFIR_NOTA - (boy / olcek - SIFIR_BOY) / YARIM_TON;
export const notadanBoy = (nota, olcek) => (SIFIR_BOY + (SIFIR_NOTA - nota) * YARIM_TON) * olcek;

export const frekans = (nota) => 440 * 2 ** ((nota - 69) / 12);

export const notaAdi = (nota, hece = false) =>
  (hece ? HECE : HARF)[((nota % 12) + 12) % 12] + (Math.floor(nota / 12) - 1);

export const dizide = (nota, dizi, kok) => DIZILER[dizi].adim.includes((((nota - kok) % 12) + 12) % 12);

// Gerçel nota değerine dizideki en yakın sesi bulur. Şimdiki ses verilirse
// iki notanın sınırında titremesin diye ondan ancak belirgin uzaklaşınca ayrılır.
export function enYakin(m, dizi, kok, simdiki = null) {
  m = sinirla(m, EN_KALIN, EN_INCE);
  let iyi = null;
  let fark = Infinity;
  for (let n = Math.floor(m) - 5; n <= Math.ceil(m) + 5; n++) {
    if (n < EN_KALIN || n > EN_INCE || !dizide(n, dizi, kok)) continue;
    const f = Math.abs(n - m);
    if (f < fark) {
      fark = f;
      iyi = n;
    }
  }
  if (simdiki !== null && iyi !== simdiki && dizide(simdiki, dizi, kok) && Math.abs(simdiki - m) < fark + 0.3) return simdiki;
  return iyi;
}

function hsl(h, s, l) {
  h = (((h % 360) + 360) % 360) / 30;
  const a = s * Math.min(l, 1 - l);
  const f = (n) => {
    const k = (n + h) % 12;
    return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1));
  };
  return [f(0), f(8), f(4)];
}

// İnce sesler buz mavisi, orta sesler lila ve pembe, kalın sesler kor rengi.
export function notaRengi(nota) {
  let ton;
  if (nota >= 88) ton = 187 - (nota - 88) * 6;
  else if (nota >= 73) ton = 187 + (88 - nota) * 7;
  else ton = 292 + (73 - nota) * 4.2;
  return hsl(ton, 0.95, 0.66);
}

// [nota, iç ucun x'i, y, eğim] — sol sütun içten sola, sağ sütun içten sağa uzar.
const iki = (sol, sag) => ({ sol, sag });
export const HAZIRLAR = {
  video: { ad: 'Sekiz tel', ...iki([88, 87, 85, 81], [76, 75, 73, 80]) },
  major: { ad: 'Do majör', ...iki([84, 83, 81, 79], [77, 76, 74, 72]) },
  pentatonik: { ad: 'Pentatonik', ...iki([88, 86, 84, 81], [79, 76, 74, 72]) },
  hicaz: { ad: 'Hicaz', ...iki([86, 84, 82, 81], [79, 78, 75, 74]) },
};
