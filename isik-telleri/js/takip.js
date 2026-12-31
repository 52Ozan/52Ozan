// El takibi: kitaplığı yükler, kareleri işçiye yollar, gelen ham noktaları
// kimlikli, süzülmüş ellere çevirir.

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
      return { p, boy, orta, guven: sonuc.guven?.[i] ?? 1, aciklik: Math.max(acik2, acik3 * 0.45), kapali: kapaliParmaklar(w || p) };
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
        e = { id: ++this._id, suzgec: Array.from({ length: 42 }, () => new BirEuro()), boy: a.boy, son: t, tutVar: false, say: 0, gecmis: [], sasma: -9 };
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
      sonuclar.push({
        id: e.id,
        boy: e.boy,
        nokta: e.nokta,
        uclar: [4, 8, 12, 16, 20].map((k) => e.nokta[k]),
        kapali: a.kapali,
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
        minHandDetectionConfidence: 0.4,
        minHandPresenceConfidence: 0.4,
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
