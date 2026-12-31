// El ve yüz takibi: kitaplığı yükler, kareleri işçiye yollar, gelen ham noktaları
// kimlikli, süzülmüş ellere ve bir kafa duruşuna çevirir.

import { Durus, ODAK, ayir, bir, capraz, cik, ekle, ic, kar, kis, olc, qAci, qDon, qEksenler, qKar, vkar } from './mat.js';

const KOK = new URL('../kutuphane/', import.meta.url);
const uzaklik = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);

// ------------------------------------------------------------------ süzgeç

// One Euro süzgeci: yavaşken titremeyi alır, hızlıyken gecikme eklemez.
export class BirEuro {
  constructor(enAz = 1.8, hizPayi = 16) {
    this.enAz = enAz;
    this.hizPayi = hizPayi;
    this.x = null;
    this.v = 0;
  }
  suz(x, dt) {
    if (this.x === null || dt > 0.3) {
      this.x = x;
      this.v = 0;
      return x;
    }
    const k = (fc) => 1 / (1 + 1 / (2 * Math.PI * fc * dt));
    this.v += k(3) * ((x - this.x) / dt - this.v);
    this.x += k(this.enAz + this.hizPayi * Math.abs(this.v)) * (x - this.x);
    return this.x;
  }
}

// ------------------------------------------------------------------ eller

// Başparmak-işaret ucu arası / avuç boyu. Örnek videodaki gerçek ellerde ölçüldü:
// birleşikken 0,03-0,21; gevşek açık elde 0,36 ve üstü.
const TUT_BASLA = 0.25;
const TUT_BIRAK = [0.28, 0.5]; // bırakma eşiğinin alt ve üst sınırı
const TUT_HIZ = 3.5; // avuç boyu/sn: hızla savrulan el tel tutmaz
const SASMA = 0.2; // avucun biçimi bir karede bu kadar değişmez: takip şaşmıştır
const AVUC = [0, 5, 9, 13, 17];

// Avuca kıvrılmış parmaklar tel çalmaz; yalnız işaret parmağıyla çalarken ötekiler araya girmesin.
// Örnek videoda çalan parmakların en kıvrığı 0,71, en kapalı başparmak 0,4'ün üstündeydi.
const PARMAK = [5, 9, 13, 17]; // işaret, orta, yüzük, serçe kökleri
const KIVRIK = 0.5; // kökten uca kuş uçuşu / parmağın boyu
const BASPARMAK_KAPALI = 0.3; // başparmak ucu - işaret kökü / avuç boyu
export function kapaliParmaklar(p) {
  const u = (a, b) => Math.hypot(p[a].x - p[b].x, p[a].y - p[b].y, (p[a].z ?? 0) - (p[b].z ?? 0));
  return [u(4, 5) < BASPARMAK_KAPALI * u(0, 9), ...PARMAK.map((k) => u(k, k + 3) < KIVRIK * (u(k, k + 1) + u(k + 1, k + 2) + u(k + 2, k + 3)))];
}

// Dümdüz açık el: parmak uçları avuçla aynı doğrultuda. 1 tam düz, gevşek elde 0,75 dolayı.
export function elDuzlugu(p) {
  const y = (a, b) => {
    const v = [p[b].x - p[a].x, p[b].y - p[a].y, p[b].z - p[a].z];
    const l = Math.hypot(...v) || 1;
    return v.map((k) => k / l);
  };
  return PARMAK.reduce((s, k) => {
    const a = y(0, k);
    const b = y(k, k + 3);
    return s + (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / 4;
  }, 0);
}

// Açık elin düzlemi: bilek dışında bütün noktalara en yakın düzlem (en küçük kareler).
// Bilek bükükken avuç yan dönse de parmakların gösterdiği yüzeyi verir.
export function elDuzlemi(P, n0) {
  const c = [0, 0, 0];
  for (let k = 5; k < 21; k++) for (let e = 0; e < 3; e++) c[e] += P[k][e] / 16;
  let [xx, xy, xz, yy, yz, zz] = [1e-3, 0, 0, 1e-3, 0, 1e-3];
  for (let k = 5; k < 21; k++) {
    const [x, y, z] = cik(P[k], c);
    xx += x * x;
    xy += x * y;
    xz += x * z;
    yy += y * y;
    yz += y * z;
    zz += z * z;
  }
  // en küçük özvektör: ters yineleme
  const T = [
    [yy * zz - yz * yz, xz * yz - xy * zz, xy * yz - xz * yy],
    [xz * yz - xy * zz, xx * zz - xz * xz, xy * xz - xx * yz],
    [xy * yz - xz * yy, xy * xz - xx * yz, xx * yy - xy * xy],
  ];
  let n = n0;
  for (let i = 0; i < 12; i++) n = bir([ic(T[0], n), ic(T[1], n), ic(T[2], n)]);
  return { n: ic(n, n0) < 0 ? olc(n, -1) : n, c };
}

export class ElIzleyici {
  constructor() {
    this.eller = [];
    this._id = 0;
  }

  sifirla() {
    this.eller = [];
  }

  // yer: { W, H, vw, vh, s, ox, oy, ayna } — görüntünün ekrana yerleşimi
  guncelle(sonuc, yer, t) {
    const adaylar = sonuc.isaret.map((nokta, i) => {
      const p = nokta.map((n) => ({
        x: (yer.ayna ? 1 - n.x : n.x) * yer.vw * yer.s + yer.ox,
        y: n.y * yer.vh * yer.s + yer.oy,
      }));
      const boy = Math.max(uzaklik(p[0], p[9]), uzaklik(p[0], p[5]), uzaklik(p[5], p[17]) * 1.3);
      const orta = { x: 0, y: 0 };
      for (const k of [0, 5, 9, 13, 17]) {
        orta.x += p[k].x / 5;
        orta.y += p[k].y / 5;
      }
      const w = sonuc.dunya?.[i];
      const w3 = (a, b) => Math.hypot(w[a].x - w[b].x, w[a].y - w[b].y, w[a].z - w[b].z);
      // Ekranda üst üste duran ama derinlikte epey ayrı parmaklar tutma sayılmasın.
      // Derinlik kestirimi gürültülü olduğundan payı düşük.
      const acik2 = uzaklik(p[4], p[8]) / boy;
      const acik3 = w ? w3(4, 8) / Math.max(w3(0, 9), 0.05) : acik2;
      return { p, w, boy, orta, ham2: nokta, guven: sonuc.guven?.[i] ?? 1, aciklik: Math.max(acik2, acik3 * 0.45), kapali: kapaliParmaklar(w || p) };
    });

    // Kitaplık bazen aynı eli iki kez bulur.
    adaylar.sort((a, b) => b.guven - a.guven);
    const secili = [];
    for (const a of adaylar) if (!secili.some((b) => uzaklik(a.orta, b.orta) < 0.4 * Math.max(a.boy, b.boy))) secili.push(a);

    this.eller = this.eller.filter((e) => t - e.son < 0.45);
    const ciftler = [];
    for (const e of this.eller) for (const a of secili) ciftler.push([uzaklik(e.orta, a.orta) / Math.max(e.boy, a.boy), e, a]);
    ciftler.sort((x, y) => x[0] - y[0]);
    const eslesen = new Map();
    const dolu = new Set();
    for (const [f, e, a] of ciftler) {
      if (f > 2.6 || dolu.has(e) || eslesen.has(a)) continue;
      eslesen.set(a, e);
      dolu.add(e);
    }

    const sonuclar = [];
    for (const a of secili) {
      let e = eslesen.get(a);
      if (!e) {
        e = { id: ++this._id, uzam: new ElUzami(), suzgec: Array.from({ length: 42 }, () => new BirEuro()), boy: a.boy, son: t, tutVar: false, say: 0, gecmis: [], sasma: -9 };
        this.eller.push(e);
      }
      const dt = Math.max(t - e.son, 1 / 240);
      e.nokta = a.p.map((q, i) => ({ x: e.suzgec[i * 2].suz(q.x / yer.H, dt) * yer.H, y: e.suzgec[i * 2 + 1].suz(q.y / yer.H, dt) * yer.H }));
      if (e.ham) {
        let fark = 0;
        for (let i = 0; i < 5; i++)
          for (let j = i + 1; j < 5; j++) fark += Math.abs(uzaklik(a.p[AVUC[i]], a.p[AVUC[j]]) - uzaklik(e.ham[AVUC[i]], e.ham[AVUC[j]])) / 10;
        if (fark / e.boy / Math.max(1, dt * 30) > SASMA) e.sasma = t;
      }
      e.ham = a.p;
      e.boy += (a.boy - e.boy) * Math.min(1, dt * 8);
      e.orta = a.orta;
      e.son = t;
      e.guven = a.guven;
      this._tutma(e, a.aciklik, t, dt);
      const uzam = a.w ? e.uzam.coz(a.ham2, a.w, yer.vw / yer.vh, dt) : null;
      sonuclar.push({
        id: e.id,
        boy: e.boy,
        nokta: e.nokta,
        uclar: [4, 8, 12, 16, 20].map((k) => e.nokta[k]),
        kapali: a.kapali,
        duzluk: a.w ? elDuzlugu(a.w) : 0,
        uzam,
        tut: { var: e.tutVar, x: e.tx, y: e.ty, birak: e.birak, siki: a.aciklik < TUT_BASLA },
        sasti: t - e.sasma < 0.14,
        aciklik: a.aciklik,
        guven: a.guven,
        t,
      });
    }
    return sonuclar;
  }

  _tutma(e, aciklik, t, dt) {
    const x = (e.nokta[4].x + e.nokta[8].x) / 2;
    const y = (e.nokta[4].y + e.nokta[8].y) / 2;
    const hiz = e.ox === undefined ? 0 : Math.hypot(x - e.ox, y - e.oy) / dt / e.boy;
    e.ox = e.tx = x;
    e.oy = e.ty = y;
    if (!e.tutVar) {
      e.say = aciklik < TUT_BASLA && hiz < TUT_HIZ ? e.say + 1 : 0;
      if (e.say < 2 && !(e.say && aciklik < TUT_BASLA * 0.6)) return;
      e.tutVar = true;
      e.say = 0;
      e.acikBas = null;
      e.gecmis = [];
      e.birak = null;
    } else {
      // Yandan görünen el kapalıyken de biraz açık ölçülür: eşik, elin olağan açıklığına göre.
      const once = e.gecmis.filter((g) => t - g.t > 0.05);
      const olagan = once.length > 5 ? once.map((g) => g.aciklik).sort((a, b) => a - b)[once.length >> 1] : TUT_BASLA;
      const esik = Math.min(TUT_BIRAK[1], Math.max(TUT_BIRAK[0], olagan + 0.12));
      if (aciklik > esik) {
        // Parmaklar açılmaya başlamadan önceki son yer: karar verilene dek tel orada bekler.
        const g = once.filter((g) => g.aciklik < Math.max(TUT_BASLA, olagan) + 0.03).at(-1) || once.at(-1) || e.gecmis[0];
        e.acikBas ??= t;
        e.birak = g ? { x: g.x, y: g.y } : null;
        if (aciklik > esik + 0.16 || t - e.acikBas > 0.06) {
          e.tutVar = false;
          return;
        }
        if (g) {
          e.tx = g.x;
          e.ty = g.y;
        }
        return;
      }
      e.acikBas = null;
    }
    e.gecmis.push({ x, y, t, aciklik });
    if (e.gecmis.length > 24) e.gecmis.shift();
  }
}


// Elin uzaydaki yeri: metrik el modeli (dünya noktaları) görüntüdeki noktalara oturtulur.
// Yüz geometrisiyle aynı sanal kamera kullanıldığından el ile kafa aynı uzayda durur.
export class ElUzami {
  constructor() {
    this.s = [new BirEuro(2.2, 0.22), new BirEuro(2.2, 0.22), new BirEuro(0.9, 0.07)];
    this.q = null;
    this.yan = 0; // + ise q'nun z ekseni avuçtan dışarı bakar
  }
  coz(im, w, oran, dt) {
    const P = w.map((n) => [n.x * 100, -n.y * 100, -n.z * 100]);
    let sx = 0, sy = 0, s2 = 0, b1 = 0, b2 = 0, b3 = 0;
    const n = P.length;
    im.forEach((q, i) => {
      const rx = ((q.x * 2 - 1) * oran) / ODAK;
      const ry = (1 - q.y * 2) / ODAK;
      const a = -(P[i][0] + rx * P[i][2]);
      const b = -(P[i][1] + ry * P[i][2]);
      sx += rx;
      sy += ry;
      s2 += rx * rx + ry * ry;
      b1 += a;
      b2 += b;
      b3 += rx * a + ry * b;
    });
    let z = (b3 - (sx * b1 + sy * b2) / n) / (s2 - (sx * sx + sy * sy) / n);
    if (!Number.isFinite(z)) z = -50;
    z = this.s[2].suz(kis(z, -220, -12), dt);
    // Derinlik ağır süzülür; ekrandaki yer kaymasın diye yanal konum yeni derinlikle bulunur.
    const T = [(b1 - sx * z) / n, (b2 - sy * z) / n, z];
    T[0] = this.s[0].suz(T[0], dt);
    T[1] = this.s[1].suz(T[1], dt);
    const o = [0, 1, 2].map((e) => (P[0][e] + P[5][e] + P[9][e] + P[13][e] + P[17][e]) / 5);
    const y = bir(cik([0, 1, 2].map((e) => (P[5][e] + P[9][e] + P[13][e] + P[17][e]) / 4), P[0]));
    const nr = bir(capraz(cik(P[5], P[17]), y));
    const q = qEksenler(capraz(y, nr), y, nr);
    if (!this.q || dt > 0.3) this.q = q;
    else this.q = qKar(this.q, q, 1 / (1 + 1 / (2 * Math.PI * (1.6 + 1.5 * (qAci(this.q, q) / dt)) * dt)));
    // Parmaklar hep avuç yanına kıvrılır; sağ el mi sol el mi olduğuna bakmadan avucun yönünü verir.
    const kivrim = [5, 9, 13, 17].reduce((a, k) => a + ic(cik(P[k + 3], P[k]), nr) / 4, 0) + ic(cik(P[4], o), nr) * 0.5;
    this.yan += (kis(kivrim, -8, 8) - this.yan) * (this.yan ? 1 - Math.exp(-Math.min(dt, 0.1) / 0.5) : 1);
    const uc = [0, 1, 2].map((e) => (P[4][e] + P[8][e]) / 2);
    const d = elDuzlemi(P, qDon(this.q, [0, 0, 1]));
    this.dn = this.dn && dt < 0.3 && ic(this.dn, d.n) > 0 ? bir(vkar(this.dn, d.n, 1 - Math.exp(-dt / 0.09))) : d.n;
    return { avuc: ekle(o, T), tutam: ekle(uc, T), q: this.q, yan: this.yan, duzlem: { n: this.dn, c: ekle(d.c, T) } };
  }
}

// Yüz matrisinden kafa duruşu. Kişinin yüz eni ve boyu standart yüze göre ölçülür, kafatası ona uyar.
const OLCUM = { sol: 454, sag: 234, cene: 152, alin: 10 };
const STANDART = { sol: [7.664, 0.673, -2.436], sag: [-7.664, 0.673, -2.436], cene: [0, -9.403, 4.264], alin: [0, 8.262, 4.482] };
export class YuzIzleyici {
  constructor() {
    this.sifirla();
  }
  sifirla() {
    this.s = [new BirEuro(4, 9), new BirEuro(4, 9), new BirEuro(1.4, 0.12)];
    this.durus = null;
    this.olcek = [1, 1, 1];
    this.son = -9;
  }
  guncelle(yuz, oran, t) {
    if (!yuz) return null;
    const dt = Math.max(t - this.son, 1 / 240);
    if (dt > 0.6) this.durus = null;
    this.son = t;
    const h = ayir(yuz.matris);
    // Kişiye özel ölçü: yalnız yüz öne dönükken güvenilir.
    const duz = new Durus(h.p, h.q, h.s);
    const yan = Math.abs(duz.yon([0, 0, 1])[0]) + Math.abs(duz.yon([0, 0, 1])[1]);
    if (yan < 0.75) {
      const yer = {};
      for (const k in OLCUM) {
        const w = -duz.uygula(STANDART[k])[2];
        const n = yuz.nokta[OLCUM[k]];
        yer[k] = duz.geri([(((n.x * 2 - 1) * oran) / ODAK) * w, ((1 - n.y * 2) / ODAK) * w, -w]);
      }
      const en = kis((yer.sol[0] - yer.sag[0]) / 15.33, 0.86, 1.18);
      const bo = kis((yer.alin[1] - yer.cene[1]) / 17.67, 0.86, 1.18);
      const k = 1 - Math.exp(-dt / (this.durus ? 1.6 : 0.01));
      this.olcek = [kar(this.olcek[0], en, k), kar(this.olcek[1], bo, k), kar(this.olcek[2], (en + bo) / 2, k)];
    }
    const z = this.s[2].suz(h.p[2], dt);
    const rx = this.s[0].suz(h.p[0] / -h.p[2], dt);
    const ry = this.s[1].suz(h.p[1] / -h.p[2], dt);
    let q = h.q;
    if (this.durus) q = qKar(this.durus.q, q, 1 / (1 + 1 / (2 * Math.PI * (3.2 + 5 * (qAci(this.durus.q, q) / dt)) * dt)));
    this.durus = new Durus([rx * -z, ry * -z, z], q, h.s, this.olcek);
    return this.durus;
  }
}

// ------------------------------------------------------------------ yükleme

async function indir(ad, ilerleme) {
  const y = await fetch(new URL(ad, KOK));
  if (!y.ok) throw new Error(`${ad}: ${y.status}`);
  if (!y.body?.getReader) return y.arrayBuffer();
  const oku = y.body.getReader();
  const parcalar = [];
  let boy = 0;
  for (;;) {
    const { done, value } = await oku.read();
    if (done) break;
    parcalar.push(value);
    boy += value.length;
    ilerleme(value.length);
  }
  const hepsi = new Uint8Array(boy);
  let i = 0;
  for (const p of parcalar) {
    hepsi.set(p, i);
    i += p.length;
  }
  return hepsi.buffer;
}

// Model base64 metin olarak durur: kimi sunucular tanımadıkları ikili dosyaları sayfaya vermiyor.
function coz(tampon) {
  const metin = new TextDecoder('latin1').decode(tampon);
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(metin).buffer;
  const s = atob(metin);
  const u = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
  return u.buffer;
}

export const TOPLAM_BAYT = 9574032 + 10425476 + 5011464;

// SIMD'li WebAssembly desteği (2023 sonrası bütün tarayıcılarda var)
export const destekVar = () => {
  try {
    return WebAssembly.validate(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253, 15, 253, 98, 11]));
  } catch {
    return false;
  }
};

// Safari'de (iPhone'daki bütün tarayıcılarda) kare işçiye ham piksel olarak gider: WebKit'te
// ekran kartında duran ImageBitmap öteki iş parçacığına bozuk varabiliyor.
export const HAM_PIKSEL = /AppleWebKit/.test(navigator.userAgent) && !/Chrome|Chromium/.test(navigator.userAgent);

export class Takip {
  constructor({ sonuc }) {
    this.sonuc = sonuc;
    this.hazir = false;
    this.mesgul = false;
    this.sureEl = 0;
    this.sureYuz = 0;
    this._no = 0;
    this._say = 0;
  }
  // Bir karede eli ve yüzü birlikte aramanın süresi (ms)
  get sure() {
    return this.sureEl + this.sureYuz;
  }
  _olc(r) {
    if (++this._say < 3) return; // ilk iki kare ısınmayla geçer
    if (r.ne & 1) this.sureEl += (r.sureEl - this.sureEl) * (this.sureEl ? 0.1 : 1);
    if (r.ne & 2) this.sureYuz += (r.sureYuz - this.sureYuz) * (this.sureYuz ? 0.1 : 1);
  }

  async yukle(ilerleme = () => {}) {
    if (this.hazir) return;
    let inen = 0;
    const artir = (n) => ilerleme(Math.min(1, (inen += n) / TOPLAM_BAYT));
    const [wasm, elModeli, yuzModeli] = await Promise.all([
      indir('vision_wasm_internal.wasm', artir),
      indir('el-modeli.txt', artir).then(coz),
      indir('yuz-modeli.txt', artir).then(coz),
    ]);
    ilerleme(1);
    const parca = { wasm, elModeli, yuzModeli, yukleyici: new URL('vision_wasm_internal.js', KOK).href };
    try {
      await this._isciKur(parca);
    } catch (h) {
      console.warn('Takip işçisi açılamadı, ana iş parçacığında sürüyor:', h.message);
      await this._yerindeKur(parca);
    }
    this.hazir = true;
  }

  _isciKur(parca) {
    if (typeof OffscreenCanvas === 'undefined') return Promise.reject(new Error('OffscreenCanvas yok'));
    return new Promise((tamam, olmadi) => {
      const isci = new Worker(new URL('takip-isci.js', import.meta.url));
      const sinir = setTimeout(() => bitir(new Error('zaman aşımı')), 20000);
      const bitir = (h) => {
        clearTimeout(sinir);
        if (h) {
          isci.terminate();
          olmadi(h);
        } else tamam();
      };
      isci.onerror = (e) => bitir(new Error(e.message || 'işçi hatası'));
      isci.onmessage = ({ data: m }) => {
        if (m.tur === 'hazir') {
          this.isci = isci;
          isci.onerror = (e) => console.warn(e.message);
          bitir();
        } else if (m.tur === 'hata') {
          this.mesgul = false;
          if (!this.isci) bitir(new Error(m.ileti));
          else console.warn(m.ileti);
        } else if (m.tur === 'sonuc') {
          this.mesgul = false;
          this._olc(m);
          this.sonuc(m);
        }
      };
      isci.postMessage({ tur: 'kur', ...parca });
    });
  }

  async _yerindeKur(parca) {
    if (!self.exports?.HandLandmarker) {
      self.exports = {};
      await new Promise((tamam, olmadi) => {
        const s = document.createElement('script');
        s.src = new URL('vision_bundle.js', KOK).href;
        s.onload = tamam;
        s.onerror = () => olmadi(new Error('takip kitaplığı yüklenemedi'));
        document.head.append(s);
      });
    }
    const yer = { wasmLoaderPath: parca.yukleyici, wasmBinaryPath: 'vision_wasm_internal.wasm' };
    const taban = (model) => {
      self.Module = { wasmBinary: parca.wasm.slice(0) };
      return { baseOptions: { modelAssetBuffer: new Uint8Array(model), delegate: 'CPU' }, runningMode: 'VIDEO', canvas: document.createElement('canvas') };
    };
    const { HandLandmarker, FaceLandmarker } = self.exports;
    this.yerinde = {
      el: await HandLandmarker.createFromOptions(yer, { ...taban(parca.elModeli), numHands: 2, minHandDetectionConfidence: 0.4, minHandPresenceConfidence: 0.4, minTrackingConfidence: 0.4 }),
      yuz: await FaceLandmarker.createFromOptions(yer, { ...taban(parca.yuzModeli), numFaces: 1, outputFacialTransformationMatrixes: true }),
    };
    this._an = 0;
  }

  // kaynak: takip için küçültülmüş tuval. ne: 1 eller, 2 yüz, 3 ikisi. Sıra doluysa kare atlanır.
  gonder(kaynak, an, ne = 3) {
    if (!this.hazir || this.mesgul) return null;
    const no = ++this._no;
    this.mesgul = true;
    if (this.isci) {
      const yolla = (resim) => this.isci.postMessage({ tur: 'kare', no, an, ne, resim }, [resim.data?.buffer || resim]);
      if (HAM_PIKSEL) yolla(kaynak.getContext('2d').getImageData(0, 0, kaynak.width, kaynak.height));
      else if (kaynak.transferToImageBitmap) yolla(kaynak.transferToImageBitmap());
      else
        createImageBitmap(kaynak).then(yolla, () => {
          this.mesgul = false;
        });
    } else {
      queueMicrotask(() => {
        const bas = performance.now();
        try {
          this._an = Math.max(this._an + 1, an);
          const e = ne & 1 ? this.yerinde.el.detectForVideo(kaynak, this._an) : null;
          const ara = performance.now();
          const y = ne & 2 ? this.yerinde.yuz.detectForVideo(kaynak, this._an) : null;
          const m = y?.facialTransformationMatrixes?.[0];
          const r = {
            no,
            ne,
            isaret: e?.landmarks,
            dunya: e?.worldLandmarks,
            guven: e?.handedness.map((h) => h[0].score),
            yuz: y?.faceLandmarks[0] && m ? { nokta: y.faceLandmarks[0], matris: Array.from(m.data) } : null,
            sureEl: ara - bas,
            sureYuz: performance.now() - ara,
          };
          this.mesgul = false;
          this._olc(r);
          this.sonuc(r);
        } catch (h) {
          this.mesgul = false;
          console.warn(h);
        }
      });
    }
    return no;
  }
}
