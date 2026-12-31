// Ses çıkışı: örnekleri çalar, telin çınlamasını kaydırır, odaya yankı katar.
// AudioContext yerine OfflineAudioContext de verilebilir.

import { frekans } from './nota.js';
import { TINILAR, tiniYap } from './tini.js';

export { TINILAR };

const tohumlu = (a) => () => {
  a = (a + 0x6d2b79f5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

export class Ses {
  constructor(baglam) {
    this.c = baglam;
    this.tini = 'tel';
    this.tamponlar = new Map();
    this.sesler = new Map();
    this._cikis();
  }

  _cikis() {
    const c = this.c;
    this.ana = c.createGain();
    this.ana.gain.value = 0.85;
    const sinir = c.createDynamicsCompressor();
    sinir.threshold.value = -12;
    sinir.knee.value = 10;
    sinir.ratio.value = 5;
    sinir.attack.value = 0.003;
    sinir.release.value = 0.18;
    this.kuru = c.createGain();
    this.kuru.gain.value = 0.8;
    this.yankiGiris = c.createGain();
    this.yankiGiris.gain.value = 0.42;
    const yanki = c.createConvolver();
    yanki.buffer = this._oda(2.9);
    this.kuru.connect(this.ana);
    this.yankiGiris.connect(yanki).connect(this.ana);
    // Birçok tel bir anda çınlarsa tepeler çıtırdamadan yumuşasın. Eğri ±2 aralığını kapsar.
    const yari = c.createGain();
    yari.gain.value = 0.5;
    const yumusat = c.createWaveShaper();
    yumusat.curve = Float32Array.from({ length: 1025 }, (_, i) => {
      const x = (i / 512 - 1) * 2;
      const a = Math.abs(x);
      return Math.sign(x) * (a < 0.7 ? a : 0.7 + 0.28 * Math.tanh((a - 0.7) / 0.28));
    });
    this.ana.connect(sinir).connect(yari).connect(yumusat).connect(c.destination);
    this.cikis = yumusat;
  }

  // Yankı: zamanla koyulaşan, sönen gürültü
  _oda(sure) {
    const sr = this.c.sampleRate;
    const n = Math.floor(sr * sure);
    const b = this.c.createBuffer(2, n, sr);
    for (let k = 0; k < 2; k++) {
      const r = tohumlu(77 + k);
      const y = b.getChannelData(k);
      const gec = Math.floor(sr * 0.014);
      let s = 0;
      for (let i = gec; i < n; i++) {
        const z = (i - gec) / sr;
        s += (0.55 * Math.exp(-z * 1.7) + 0.05) * (r() * 2 - 1 - s);
        y[i] = s * Math.exp(-z / 0.52) * Math.min(1, z / 0.012 + 0.2);
      }
    }
    return b;
  }

  tampon(nota) {
    const b = this.tamponlar.get(this.tini + nota);
    return b || this._koy(this.tini, nota, tiniYap(this.tini, nota, this.c.sampleRate));
  }

  _koy(tini, nota, kanallar) {
    const b = this.c.createBuffer(2, kanallar[0].length, this.c.sampleRate);
    kanallar.forEach((y, k) => b.copyToChannel(y, k));
    this.tamponlar.set(tini + nota, b);
    // Bellek dolmasın: en eski örnekler gider, gerekirse yeniden hesaplanır.
    if (this.tamponlar.size > 48) this.tamponlar.delete(this.tamponlar.keys().next().value);
    return b;
  }

  // Tel kurulunca notası arka planda hazırlanır; çalarken bekleme olmaz.
  isit(notalar) {
    if (this.isci === undefined) {
      this.istenen = new Set();
      try {
        this.isci = new Worker(new URL('ses-isci.js', import.meta.url), { type: 'module' });
        this.isci.onmessage = ({ data: m }) => {
          this.istenen.delete(m.tini + m.nota);
          this._koy(m.tini, m.nota, m.kanallar);
        };
        this.isci.onerror = () => (this.isci = null);
      } catch {
        this.isci = null;
      }
    }
    for (const nota of notalar) {
      const ad = this.tini + nota;
      if (this.tamponlar.has(ad) || this.istenen.has(ad)) continue;
      if (!this.isci) {
        setTimeout(() => this.tampon(nota), 0);
        continue;
      }
      this.istenen.add(ad);
      this.isci.postMessage({ tini: this.tini, nota, sr: this.c.sampleRate });
    }
  }

  // Tel gerilirken notayı fısıldar.
  onizle(nota, pan = 0, an = this.c.currentTime) {
    const c = this.c;
    const g = c.createGain();
    g.gain.setValueAtTime(0, an);
    g.gain.linearRampToValueAtTime(0.085, an + 0.006);
    g.gain.setTargetAtTime(0, an + 0.01, 0.09);
    const o = c.createOscillator();
    o.type = 'triangle';
    o.frequency.value = frekans(nota);
    let son = g;
    o.connect(g);
    if (c.createStereoPanner) {
      son = c.createStereoPanner();
      son.pan.value = Math.max(-1, Math.min(1, pan)) * 0.55;
      g.connect(son);
    }
    son.connect(this.kuru);
    son.connect(this.yankiGiris);
    o.start(an);
    o.stop(an + 0.7);
    o.onended = () => son.disconnect();
  }

  cal({ tel, nota, siddet = 0.6, pan = 0, kisik = 1, an = this.c.currentTime }) {
    const c = this.c;
    const kaynak = c.createBufferSource();
    kaynak.buffer = this.tampon(nota);
    const suz = c.createBiquadFilter();
    suz.type = 'lowpass';
    suz.Q.value = 0.2;
    // Sert vuruş parlak, hafif vuruş yumuşak duyulur.
    suz.frequency.value = Math.min(c.sampleRate * 0.45, 700 + frekans(nota) * (1.6 + 9 * siddet));
    const g = c.createGain();
    g.gain.value = (0.16 + 0.84 * siddet ** 1.35) * kisik;
    kaynak.connect(suz).connect(g);
    let son = g;
    if (c.createStereoPanner) {
      son = c.createStereoPanner();
      son.pan.value = Math.max(-1, Math.min(1, pan)) * 0.55;
      g.connect(son);
    }
    son.connect(this.kuru);
    son.connect(this.yankiGiris);
    kaynak.start(an);

    const ses = { kaynak, g, nota, son };
    if (tel !== undefined) {
      this._sustur(this.sesler.get(tel), an, 0.05);
      this.sesler.set(tel, ses);
    }
    kaynak.onended = () => {
      son.disconnect();
      if (this.sesler.get(tel) === ses) this.sesler.delete(tel);
    };
    return ses;
  }

  _sustur(ses, an, tau) {
    if (!ses) return;
    ses.g.gain.setTargetAtTime(0, an, tau);
    try {
      ses.kaynak.stop(an + tau * 7);
    } catch {
      /* zaten bitmiş */
    }
  }

  // Çınlayan tel gerilir ya da gevşerse sesi de kayar.
  kaydir(tel, nota, an = this.c.currentTime) {
    const ses = this.sesler.get(tel);
    if (ses) ses.kaynak.playbackRate.setTargetAtTime(2 ** ((nota - ses.nota) / 12), an, 0.035);
  }

  sustur(tel, an = this.c.currentTime) {
    this._sustur(this.sesler.get(tel), an, 0.08);
    this.sesler.delete(tel);
  }

  duzey(x) {
    this.ana.gain.setTargetAtTime(x, this.c.currentTime, 0.02);
  }
}
