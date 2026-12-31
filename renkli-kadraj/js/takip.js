// El takibi: kitaplığı yükler, kareleri işçiye yollar, gelen ham noktaları
// kimlikli, süzülmüş ellere çevirir.

const KOK = new URL('../kutuphane/', import.meta.url);
const uzaklik = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);

// İskeletin kalınlığı avuca göre ayarlanır. El yan dönünce kısalan ölçü iskeleti inceltmesin diye en uzunu alınır.
export const avucBoyu = (p) => Math.max(uzaklik(p[0], p[9]), uzaklik(p[0], p[5]), uzaklik(p[5], p[17]) * 1.3);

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

const BEKLE = 0.16; // takip eli bir an yitirirse son yerinde bu kadar bekler (sn)
const UNUT = 0.45; // bu kadar sonra dönen el yeni bir el sayılır

export class ElIzleyici {
  constructor() {
    this.sifirla();
  }

  sifirla() {
    this.eller = [];
    this._id = 0;
  }

  // sonuc.isaret: her el için 21 nokta, görüntüye oranla 0-1.
  // yer: { vw, vh, s, kx, ky, ayna }, görüntünün tuvale yerleşimi. Döner: en çok iki el, sayfa pikseliyle.
  guncelle(sonuc, yer, t) {
    const boyut = yer.vh * yer.s;
    const adaylar = sonuc.isaret.map((nokta, i) => {
      const p = nokta.map((n) => ({
        x: (yer.ayna ? 1 - n.x : n.x) * yer.vw * yer.s - yer.kx,
        y: n.y * yer.vh * yer.s - yer.ky,
      }));
      const orta = { x: 0, y: 0 };
      for (const k of [0, 5, 9, 13, 17]) {
        orta.x += p[k].x / 5;
        orta.y += p[k].y / 5;
      }
      return { p, boy: avucBoyu(p), orta, guven: sonuc.guven?.[i] ?? 1 };
    });

    // Kitaplık bazen aynı eli iki kez bulur.
    adaylar.sort((a, b) => b.guven - a.guven);
    const secili = [];
    for (const a of adaylar) if (!secili.some((b) => uzaklik(a.orta, b.orta) < 0.4 * Math.max(a.boy, b.boy))) secili.push(a);

    this.eller = this.eller.filter((e) => t - e.son < UNUT);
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

    for (const a of secili) {
      let e = eslesen.get(a);
      if (!e) {
        e = { id: ++this._id, suzgec: Array.from({ length: 42 }, () => new BirEuro()), boy: a.boy, son: t };
        this.eller.push(e);
      }
      const dt = Math.max(t - e.son, 1 / 240);
      e.nokta = a.p.map((q, i) => ({ x: e.suzgec[i * 2].suz(q.x / boyut, dt) * boyut, y: e.suzgec[i * 2 + 1].suz(q.y / boyut, dt) * boyut }));
      e.boy += (a.boy - e.boy) * Math.min(1, dt * 8);
      e.orta = a.orta;
      e.son = t;
    }

    // Bir an yitirilen el, yerine başka bir el görülmediyse kısa süre sayılmaya devam eder.
    return this.eller
      .filter((e) => t - e.son < BEKLE && (e.son === t || !secili.some((a) => uzaklik(a.orta, e.orta) < a.boy)))
      .sort((a, b) => b.son - a.son)
      .slice(0, 2)
      .map(({ id, nokta, boy }) => ({ id, nokta, boy }));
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

export const TOPLAM_BAYT = 9574032 + 10425476;

// SIMD'li WebAssembly desteği (2023 sonrası bütün tarayıcılarda var)
export const destekVar = () => {
  try {
    return WebAssembly.validate(new Uint8Array([0, 97, 115, 109, 1, 0, 0, 0, 1, 5, 1, 96, 0, 1, 123, 3, 2, 1, 0, 10, 10, 1, 8, 0, 65, 0, 253, 15, 253, 98, 11]));
  } catch {
    return false;
  }
};

export class Takip {
  constructor({ sonuc }) {
    this.sonuc = sonuc;
    this.hazir = false;
    this.mesgul = false;
    this.sure = 0;
    this.motor = '';
    this._no = 0;
  }

  async yukle(ilerleme = () => {}) {
    if (this.hazir) return;
    let inen = 0;
    const artir = (n) => ilerleme(Math.min(1, (inen += n) / TOPLAM_BAYT));
    const [wasm, model] = await Promise.all([indir('vision_wasm_internal.wasm', artir), indir('el-modeli.txt', artir).then(coz)]);
    ilerleme(1);
    const parca = { wasm, model, yukleyici: new URL('vision_wasm_internal.js', KOK).href };
    try {
      await this._isciKur(parca);
    } catch (h) {
      console.warn('El takibi işçisi açılamadı, ana iş parçacığında sürüyor:', h.message);
      await this._yerindeKur(parca);
    }
    this.hazir = true;
  }

  _isciKur(parca) {
    if (typeof OffscreenCanvas === 'undefined') return Promise.reject(new Error('OffscreenCanvas yok'));
    return new Promise((tamam, olmadi) => {
      const isci = new Worker(new URL('takip-isci.js', import.meta.url));
      const sinir = setTimeout(() => bitir(new Error('zaman aşımı')), 25000);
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
          this.motor = m.motor;
          this.sure += (m.sure - this.sure) * (this.sure ? 0.1 : 1);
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
        s.onerror = () => olmadi(new Error('el takibi kitaplığı yüklenemedi'));
        document.head.append(s);
      });
    }
    self.Module = { wasmBinary: parca.wasm };
    this.yerinde = await self.exports.HandLandmarker.createFromOptions(
      { wasmLoaderPath: parca.yukleyici, wasmBinaryPath: 'vision_wasm_internal.wasm' },
      {
        baseOptions: { modelAssetBuffer: new Uint8Array(parca.model), delegate: 'CPU' },
        runningMode: 'VIDEO',
        numHands: 2,
        // Eli kolay ara, bulduğunu sıkı doğrula: L tutan el sıfırdan da yakalansın, gövde el sanılmasın.
        minHandDetectionConfidence: 0.12,
        minHandPresenceConfidence: 0.63,
        minTrackingConfidence: 0.4,
      },
    );
    this._an = 0;
  }

  // kaynak: takip için küçültülmüş tuval. Sıra doluysa kare atlanır.
  gonder(kaynak, an) {
    if (!this.hazir || this.mesgul) return null;
    const no = ++this._no;
    this.mesgul = true;
    if (this.isci) {
      const yolla = (resim) => this.isci.postMessage({ tur: 'kare', no, an, resim }, [resim]);
      if (kaynak.transferToImageBitmap) yolla(kaynak.transferToImageBitmap());
      else
        createImageBitmap(kaynak).then(yolla, () => {
          this.mesgul = false;
        });
    } else {
      queueMicrotask(() => {
        const bas = performance.now();
        try {
          this._an = Math.max(this._an + 1, an);
          const r = this.yerinde.detectForVideo(kaynak, this._an);
          const sure = performance.now() - bas;
          this.motor = 'CPU (yerinde)';
          this.sure += (sure - this.sure) * (this.sure ? 0.1 : 1);
          this.mesgul = false;
          this.sonuc({ no, sure, isaret: r.landmarks, dunya: r.worldLandmarks, guven: r.handedness.map((h) => h[0].score) });
        } catch (h) {
          this.mesgul = false;
          console.warn(h);
        }
      });
    }
    return no;
  }
}
