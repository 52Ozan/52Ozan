// Giriş ekranındaki gösteri: alçı figür iki eliyle pencereyi açar.
// Görüntü önceden çizilmiş bir videodur, ellerin yeri eller.json'dadır. Pencere, renk ve iskelet
// çekimdeki kodla burada da canlı çizilir.

import { Pencere } from './pencere.js';
import { avucBoyu } from './takip.js';
import { dokuYeri, kapla } from './yerlesim.js';

const KOK = new URL('../gosteri/', import.meta.url);
const ODAK = { x: 0.7, y: 0.42 }; // figürün görüntüdeki yeri
const RENK_BASI = 7.6; // renk döngüsü maviden başlasın (sn)
const sakin = globalThis.matchMedia?.('(prefers-reduced-motion: reduce)') ?? {};

const al = async (ad) => {
  const y = await fetch(new URL(ad, KOK));
  if (!y.ok) throw new Error(`${ad}: ${y.status}`);
  return y;
};

// eller.json: { fps, vw, vh, ilk, kare: n, veri }. veri, kare başına 2 el x 21 nokta x (x, y);
// 0-65534 arası, görüntüye oranla. 65535: o karede el yok.
export function izCoz({ veri, ...iz }) {
  const s = atob(veri);
  const u = Uint8Array.from(s, (c) => c.charCodeAt(0));
  return { ...iz, nokta: new Uint16Array(u.buffer) };
}

export function izKaresi(iz, no) {
  const eller = [];
  for (let el = 0; el < 2; el++) {
    const b = (Math.min(iz.kare - 1, Math.max(0, no)) * 2 + el) * 42;
    if (iz.nokta[b] === 65535) continue;
    eller.push(Array.from({ length: 21 }, (_, i) => ({ x: iz.nokta[b + i * 2] / 65534, y: iz.nokta[b + i * 2 + 1] / 65534 })));
  }
  return eller;
}

export class Gosteri {
  constructor(sahne, tuval, video, baslik) {
    Object.assign(this, { sahne, tuval, video, baslik });
    this.pencere = new Pencere();
    this.eller = [];
    this.yer = null;
    this.no = 0;
    this.esneme = 0.5;
    this.gorunur = true;
  }

  async yukle() {
    const resim = new Image();
    resim.src = new URL('ilk.jpg', KOK);
    const [iz] = await Promise.all([al('eller.json').then((y) => y.json()), resim.decode()]);
    this.iz = izCoz(iz);
    this.resim = resim;
    this.no = this.iz.ilk;
    if (this.gorunur) this._goster(resim, this.no);
    document.body.classList.add('gosteride');
    if (sakin.matches || navigator.connection?.saveData) return;

    // Bir bütün olarak alınır: Safari videoyu parça parça ister, her sunucu bunu veremez.
    const dosya = await (await al('gosteri.mp4')).blob();
    const v = this.video;
    // Duran resmin kaldığı yerden sürer.
    v.addEventListener('loadedmetadata', () => (v.currentTime = (this.iz.ilk + 0.5) / this.iz.fps), { once: true });
    v.src = URL.createObjectURL(dosya);
    const kare = (_, { mediaTime }) => {
      this._kare(mediaTime);
      v.requestVideoFrameCallback(kare);
    };
    if (v.requestVideoFrameCallback) v.requestVideoFrameCallback(kare);
    this.hazir = true;
    this._oynat();
    // Güç tasarrufunda kendiliğinden başlamaz; ilk dokunuşta başlar.
    addEventListener('pointerdown', () => this._oynat());
    document.addEventListener('visibilitychange', () => this._oynat());
  }

  _oynat() {
    if (this.hazir && this.gorunur && !document.hidden && this.video.paused) this.video.play().catch(() => {});
  }

  basla() {
    this.gorunur = true;
    if (!this.iz) return;
    if (this.basladi && this.video.readyState > 1) this._goster(this.video, this.no);
    else this._goster(this.resim, this.iz.ilk);
    this._oynat();
  }

  dur() {
    this.gorunur = false;
    this.video.pause();
  }

  _kare(sn) {
    const no = Math.round(sn * this.iz.fps) % this.iz.kare;
    if (!this.basladi && no < this.iz.ilk) return; // sarma bitmeden gelen baştaki kareler
    this.basladi = true;
    if (this.gorunur && no !== this.no) this._goster(this.video, no);
  }

  _goster(kaynak, no) {
    this.no = no;
    this.sahne.kareYukle(kaynak);
    this._elleriKoy();
  }

  _elleriKoy() {
    if (!this.yer || !this.iz) return;
    const { vw, vh, s, kx, ky } = this.yer;
    this.eller = izKaresi(this.iz, this.no).map((el) => {
      const nokta = el.map((n) => ({ x: n.x * vw * s - kx, y: n.y * vh * s - ky }));
      return { nokta, boy: avucBoyu(nokta) };
    });
    this.pencere.guncelle(this.eller);
  }

  // Yatayda bütün ekranı, dikeyde yazının üstünde kalan yeri kaplar.
  boyutla(W, H, dpr) {
    const dik = matchMedia('(max-aspect-ratio: 5/4)').matches;
    const h = dik ? Math.min(H, Math.max(H * 0.3, this.baslik.getBoundingClientRect().top + 12)) : H;
    this.yer = kapla({ x: 0, y: 0, w: W, h }, 1152, 864, ODAK.x, ODAK.y);
    Object.assign(this.tuval.style, { left: 0, top: 0, width: `${W}px`, height: `${h}px` });
    this.sahne.boyutla(W, h, dpr);
    this._elleriKoy();
  }

  ciz(t, dt) {
    if (!this.yer || !this.iz) return;
    if (this.hazir && !this.video.requestVideoFrameCallback && this.video.currentTime) this._kare(this.video.currentTime - 0.5 / this.iz.fps);
    const { kose } = this.pencere.adim(dt);
    this.sahne.ciz({ yer: dokuYeri(this.yer), eller: this.eller, pencere: this.pencere, iskelet: true, t: RENK_BASI + (sakin.matches ? 1 : t) });

    // Başlığın harfleri pencereyle birlikte açılıp daralır.
    if (sakin.matches) return;
    const x = kose.map((k) => k.x);
    const en = this.pencere.hedef && x.length ? (Math.max(...x) - Math.min(...x)) / (this.yer.vw * this.yer.s) : 0.14;
    this.esneme += (Math.min(1, Math.max(0, (en - 0.1) / 0.32)) - this.esneme) * (1 - Math.exp(-dt * 7));
    this.baslik.style.fontStretch = `${(84 + 34 * this.esneme).toFixed(1)}%`;
  }
}
