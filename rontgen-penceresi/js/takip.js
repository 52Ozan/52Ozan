// Takip: kitaplığı yükler, her kareyi el ve yüz işçilerine birlikte yollar,
// gelen ham noktaları kimlikli, süzülmüş ellere çevirir.

import { BirEuro } from './suzgec.js';

const KOK = new URL('../kutuphane/', import.meta.url);
const uzaklik = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);

// ------------------------------------------------------------------ eller

// Başparmak-işaret ucu arası / avuç boyu. Birleşikken 0,03-0,21; gevşek açık elde 0,36 ve üstü.
const TUT_BASLA = 0.25;
const TUT_BIRAK = [0.28, 0.5]; // bırakma eşiğinin alt ve üst sınırı
const TUT_HIZ = 3.5; // avuç boyu/sn: hızla savrulan el tutmaya başlamaz
const YOLDA = 1.3; // avuç boyu/sn: el bundan hızlı giderken açılmış görünen parmaklar çoğu kez takip şaşmasıdır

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
    const adaylar = sonuc.map(({ n, w, taraf, guven }) => {
      const p = n.map((q) => ({
        x: (yer.ayna ? 1 - q.x : q.x) * yer.vw * yer.s + yer.ox,
        y: q.y * yer.vh * yer.s + yer.oy,
        z: q.z * yer.vw * yer.s,
      }));
      const boy = Math.max(uzaklik(p[0], p[9]), uzaklik(p[0], p[5]), uzaklik(p[5], p[17]) * 1.3);
      const orta = { x: 0, y: 0 };
      for (const k of [0, 5, 9, 13, 17]) {
        orta.x += p[k].x / 5;
        orta.y += p[k].y / 5;
      }
      const w3 = (a, b) => Math.hypot(w[a].x - w[b].x, w[a].y - w[b].y, w[a].z - w[b].z);
      // Ekranda üst üste duran ama derinlikte epey ayrı parmaklar kıstırma sayılmasın.
      // Derinlik kestirimi gürültülü olduğundan payı düşük.
      const acik2 = uzaklik(p[4], p[8]) / boy;
      const acik3 = w ? w3(4, 8) / Math.max(w3(0, 9), 0.05) : acik2;
      return { p, boy, orta, taraf, guven: guven ?? 1, aciklik: Math.max(acik2, acik3 * 0.45) };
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
        e = { id: ++this._id, suzgec: Array.from({ length: 63 }, (_, i) => (i % 3 === 2 ? new BirEuro(1.1, 6) : new BirEuro())), boy: a.boy, son: t, ilk: t, tutVar: false, say: 0, gecmis: [], sol: 0 };
        this.eller.push(e);
      }
      const dt = Math.max(t - e.son, 1 / 240);
      const suz = (v, i) => e.suzgec[i].suz(v / yer.H, dt) * yer.H;
      e.nokta = a.p.map((q, i) => ({ x: suz(q.x, i * 3), y: suz(q.y, i * 3 + 1), z: suz(q.z, i * 3 + 2) }));
      e.boy += (a.boy - e.boy) * Math.min(1, dt * 8);
      e.orta = a.orta;
      e.son = t;
      // Sol mu sağ mı: kareden kareye oylanır, tek bir şaşmada kemikler ters dönmesin.
      e.sol = Math.max(-1, Math.min(1, e.sol + (a.taraf === 'Left' ? 1 : -1) * a.guven * (e.sol === 0 ? 0.4 : 0.12)));
      this._tutma(e, a.aciklik, t, dt);
      sonuclar.push({ id: e.id, boy: e.boy, nokta: e.nokta, orta: a.orta, sol: e.sol > 0, tut: { var: e.tutVar, x: e.tx, y: e.ty, birak: e.birak }, aciklik: a.aciklik, guven: a.guven, ilk: e.ilk, t });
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
      e.yolda = false;
      e.gecmis = [];
      e.birak = null;
    } else {
      // Yandan görünen el kapalıyken de biraz açık ölçülür: eşik, elin olağan açıklığına göre.
      const once = e.gecmis.filter((g) => t - g.t > 0.05);
      const olagan = once.length > 5 ? once.map((g) => g.aciklik).sort((a, b) => a - b)[once.length >> 1] : TUT_BASLA;
      const esik = Math.min(TUT_BIRAK[1], Math.max(TUT_BIRAK[0], olagan + 0.12));
      if (aciklik > esik) {
        // Parmaklar açılmaya başlamadan önceki son yer: karar verilene dek pencere orada bekler.
        const g = once.filter((g) => g.aciklik < Math.max(TUT_BASLA, olagan) + 0.03).at(-1) || once.at(-1) || e.gecmis[0];
        e.acikBas ??= t;
        e.birak = g ? { x: g.x, y: g.y } : null;
        // Tek karelik şaşma pencereyi düşürmesin: en az iki kare üst üste açık görülmeli, el yoldaysa daha uzun.
        const eski = e.gecmis.find((q) => t - q.t < 0.15);
        const yolda = eski && Math.hypot(e.orta.x - eski.ox, e.orta.y - eski.oy) / Math.max(t - eski.t, 1 / 60) / e.boy > YOLDA;
        const sure = t - e.acikBas;
        if (yolda || e.yolda ? sure > 0.24 : sure > 0 && (aciklik > esik + 0.16 || sure > 0.06)) {
          e.tutVar = false;
          return;
        }
        e.yolda ||= yolda;
        if (g) {
          // Bekleme sırasında pencere durmaz, avuçla birlikte gider.
          e.tx = g.x + (e.yolda ? e.orta.x - g.ox : 0);
          e.ty = g.y + (e.yolda ? e.orta.y - g.oy : 0);
        }
        return;
      }
      e.acikBas = null;
      e.yolda = false;
    }
    e.gecmis.push({ x, y, t, aciklik, ox: e.orta.x, oy: e.orta.y });
    if (e.gecmis.length > 24) e.gecmis.shift();
  }
}

// ------------------------------------------------------------------ yükleme

export async function indir(ad, ilerleme = () => {}, kok = KOK) {
  const y = await fetch(new URL(ad, kok));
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

// Modeller base64 metin olarak durur: kimi sunucular tanımadıkları ikili dosyaları sayfaya vermiyor.
export function coz(tampon) {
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

const AYAR = {
  el: { numHands: 2, minHandDetectionConfidence: 0.4, minHandPresenceConfidence: 0.4, minTrackingConfidence: 0.4 },
  yuz: { numFaces: 1, outputFacialTransformationMatrixes: true, outputFaceBlendshapes: false, minFaceDetectionConfidence: 0.5, minFacePresenceConfidence: 0.5, minTrackingConfidence: 0.5 },
};

const ortanca = (d) => [...d].sort((a, b) => a - b)[d.length >> 1];
const YAVAS = 34; // ms: işlemci bundan uzun sürerse ekran kartı da denenir

// Tek bir takip (el ya da yüz): işçide, olmazsa sayfanın kendisinde
export class Kol {
  constructor(ne, kart = false) {
    this.ne = ne;
    this.kart = kart; // ekran kartı denenebilir mi
    this.kazanc = 0.8; // ekran kartına geçmek için süre en az bu orana inmeli
    this.sure = 0;
    this.sureler = [];
    this.motor = '';
    this.bekleyen = null;
    this.aday = null;
  }

  async kur(parca) {
    this.parca = parca;
    try {
      if (typeof OffscreenCanvas === 'undefined') throw new Error('OffscreenCanvas yok');
      this._bagla(await this._ac('CPU'), 'CPU');
    } catch (h) {
      console.warn(`${this.ne} takibi işçisi açılamadı, ana iş parçacığında sürüyor:`, h.message);
      await this._yerinde(parca);
    }
  }

  // Yeni bir işçi açar; ilk kareyi çalıştırabildiğinde hazır sayılır.
  _ac(delege) {
    return new Promise((tamam, olmadi) => {
      const isci = new Worker(new URL('takip-isci.js', import.meta.url));
      const bitir = (h) => {
        clearTimeout(sinir);
        isci.onmessage = isci.onerror = null;
        if (!h) return tamam(isci);
        isci.terminate();
        olmadi(h);
      };
      const sinir = setTimeout(() => bitir(new Error('zaman aşımı')), 30000);
      isci.onerror = (e) => bitir(new Error(e.message || 'işçi hatası'));
      isci.onmessage = ({ data: m }) => bitir(m.tur === 'hazir' ? null : new Error(m.ileti));
      isci.postMessage({ tur: 'kur', ne: this.ne, delege, ayar: AYAR[this.ne], ...this.parca });
    });
  }

  _bagla(isci, motor) {
    this.isci = isci;
    this.motor = motor;
    isci.onerror = (e) => console.warn(e.message);
    isci.onmessage = ({ data: m }) => {
      if (m.tur === 'sonuc') this._olc(m.sure);
      else console.warn(m.ileti);
      this._bitti(m.no, m.r ?? null);
    };
  }

  // İşlemci yavaş kalırsa ekran kartı ayrı bir işçide, arka planda denenir; takip bu sırada durmaz.
  // Belirgin hızlıysa iş ona geçer, değilse kapanır.
  async _kartiDene(once) {
    const aday = await this._ac('GPU').catch(() => null);
    if (!aday) return;
    const sureler = [];
    let sinir;
    const hizli = await new Promise((tamam) => {
      sinir = setTimeout(tamam, 20000, false);
      aday.onerror = () => tamam(false);
      aday.onmessage = ({ data: m }) => {
        if (m.tur !== 'sonuc') return tamam(false);
        this.adayBos = true;
        sureler.push(m.sure);
        const o = ortanca(sureler.slice(3)); // ilk kareler gölgelendirici derlemesiyle geçer
        if (sureler.length >= 15) tamam(o < once * this.kazanc);
        else if (sureler.length > 6 && o > once * this.kazanc * 2) tamam(false);
      };
      this.aday = aday;
      this.adayBos = true;
    });
    clearTimeout(sinir);
    this.aday = null;
    if (!hizli) return aday.terminate();
    const eski = this.isci;
    this._bagla(aday, 'GPU');
    this.sure = 0;
    // Yoldaki kare eskisinde biter, sonra kapanır.
    if (this.bekleyen) this.bekleyen.sonra = () => eski.terminate();
    else eski.terminate();
  }

  // kopya: () => o anki takip karesi
  async adayaVer(kopya, an) {
    if (!this.aday || !this.adayBos) return;
    this.adayBos = false;
    const resim = await kopya();
    if (this.aday) this.aday.postMessage({ tur: 'kare', no: 0, an, resim }, [resim]);
    else resim.close?.();
  }

  async _yerinde(parca) {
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
    self.Module = { wasmBinary: parca.wasm.slice(0) };
    const Tur = this.ne === 'yuz' ? self.exports.FaceLandmarker : self.exports.HandLandmarker;
    this.yerinde = await Tur.createFromOptions(
      { wasmLoaderPath: parca.yukleyici, wasmBinaryPath: 'vision_wasm_internal.wasm' },
      { baseOptions: { modelAssetBuffer: new Uint8Array(parca.model.slice(0)), delegate: 'CPU' }, runningMode: 'VIDEO', ...AYAR[this.ne] },
    );
    this._an = 0;
  }

  _olc(ms) {
    this.sure += (ms - this.sure) * (this.sure ? 0.1 : 1);
    if (!this.kart || !this.isci) return;
    this.sureler.push(ms);
    if (this.sureler.length < 25) return;
    const once = ortanca(this.sureler);
    this.sureler.length = 0;
    if (once < YAVAS) return;
    this.kart = false; // yalnız bir kez denenir
    this._kartiDene(once);
  }
  _bitti(no, r) {
    if (this.bekleyen?.no !== no) return;
    const b = this.bekleyen;
    this.bekleyen = null;
    b.sonra?.();
    b.tamam(r);
  }

  izle(resim, no, an) {
    return new Promise((tamam) => {
      this.bekleyen = { no, tamam };
      if (this.isci) return this.isci.postMessage({ tur: 'kare', no, an, resim }, [resim]);
      const bas = performance.now();
      let r = null;
      try {
        this._an = Math.max(this._an + 1, an);
        const s = this.yerinde.detectForVideo(resim, this._an);
        r =
          this.ne === 'yuz'
            ? s.faceLandmarks.length && s.facialTransformationMatrixes.length
              ? { n: s.faceLandmarks[0], matris: Array.from(s.facialTransformationMatrixes[0].data) }
              : null
            : s.landmarks.map((n, i) => ({ n, w: s.worldLandmarks[i], taraf: s.handedness[i][0].categoryName, guven: s.handedness[i][0].score }));
      } catch (h) {
        console.warn(h);
      }
      resim.close?.();
      this.motor = 'CPU (sayfada)';
      this._olc(performance.now() - bas);
      this._bitti(no, r);
    });
  }
}

export class Takip {
  constructor({ sonuc, kart = false }) {
    this.sonuc = sonuc;
    this.hazir = false;
    this.mesgul = false;
    this.el = new Kol('el', kart);
    this.yuz = new Kol('yuz', kart);
    this._no = 0;
  }

  get sure() {
    return Math.max(this.el.sure, this.yuz.sure);
  }

  async yukle(ilerleme = () => {}) {
    if (this.hazir) return;
    let inen = 0;
    const artir = (n) => ilerleme(Math.min(1, (inen += n) / TOPLAM_BAYT));
    const [wasm, el, yuz] = await Promise.all([indir('vision_wasm_internal.wasm', artir), indir('el-modeli.txt', artir).then(coz), indir('yuz-modeli.txt', artir).then(coz)]);
    ilerleme(1);
    const yukleyici = new URL('vision_wasm_internal.js', KOK).href;
    await Promise.all([this.el.kur({ wasm, model: el, yukleyici }), this.yuz.kur({ wasm, model: yuz, yukleyici })]);
    this.hazir = true;
  }

  // ciz(c, w, h): takip karesini verilen tuvale çizer; her takip kendi kopyasını alır.
  gonder(tuval, ciz, an) {
    if (!this.hazir || this.mesgul) return null;
    const no = ++this._no;
    this.mesgul = true;
    const kopya = () => {
      ciz();
      return tuval.transferToImageBitmap ? tuval.transferToImageBitmap() : createImageBitmap(tuval);
    };
    const bas = performance.now();
    this.el.adayaVer(kopya, an);
    this.yuz.adayaVer(kopya, an);
    Promise.all([kopya(), kopya()])
      .then(([a, b]) => Promise.all([this.el.izle(a, no, an), this.yuz.izle(b, no, an)]))
      .then(
        ([el, yuz]) => {
          if (no !== this._no) return;
          this.mesgul = false;
          this.gidis = performance.now() - bas;
          this.sonuc({ no, el: el || [], yuz });
        },
        (h) => {
          console.warn(h);
          if (no === this._no) this.mesgul = false;
        },
      );
    return no;
  }
}
