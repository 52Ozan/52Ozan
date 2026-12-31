// Sesler: hepsi kodla üretilir (WebAudio). Altta tomografi odası uğultusu ve hızlı mıknatıs
// vuruşları; kesim ilerledikçe süzgeç açılır, isimler tiz bir bip ile belirir.

const f32 = (n, f) => Float32Array.from({ length: n }, (_, i) => f(i, n));

export class Ses {
  // baglam: AudioContext ya da OfflineAudioContext
  constructor(baglam) {
    const c = (this.c = baglam);
    this.sesli = true;
    this.duzey = 0.85;
    this.ana = c.createGain();
    this.ana.gain.value = this.duzey;
    const sinir = c.createDynamicsCompressor();
    sinir.threshold.value = -6;
    sinir.knee.value = 8;
    sinir.ratio.value = 12;
    sinir.attack.value = 0.003;
    sinir.release.value = 0.18;
    this.ana.connect(sinir).connect(c.destination);

    // yankı: kısa, koyu bir oda
    const n = Math.round(c.sampleRate * 2.4);
    const oda = c.createBuffer(2, n, c.sampleRate);
    let tohum = 7;
    const rast = () => ((tohum = (tohum * 16807) % 2147483647) / 1073741823.5 - 1);
    for (let k = 0; k < 2; k++) {
      const d = oda.getChannelData(k);
      let y = 0;
      for (let i = 0; i < n; i++) {
        const t = i / n;
        y += (rast() - y) * (0.55 - 0.45 * t);
        d[i] = y * (1 - t) ** 3.2 * (i < 300 ? i / 300 : 1);
      }
    }
    this.yanki = c.createConvolver();
    this.yanki.buffer = oda;
    const yk = c.createGain();
    yk.gain.value = 0.5;
    this.yanki.connect(yk).connect(this.ana);

    // gürültü
    const g = c.createBuffer(1, c.sampleRate * 2, c.sampleRate);
    const gd = g.getChannelData(0);
    for (let i = 0; i < gd.length; i++) gd[i] = rast();
    this.gurultu = g;
    this._dip();
    this.etiketNo = 0;
    this.sonEtiket = -9;
  }

  _osc(tur, f, ayar = 0) {
    const o = this.c.createOscillator();
    o.type = tur;
    o.frequency.value = f;
    o.detune.value = ayar;
    o.start();
    return o;
  }
  _kazanc(v) {
    const g = this.c.createGain();
    g.gain.value = v;
    return g;
  }

  // Sürekli katman
  _dip() {
    const c = this.c;
    this.dip = this._kazanc(0);
    this.dip.connect(this.ana);
    const suz = (this.suz = c.createBiquadFilter());
    suz.type = 'lowpass';
    suz.frequency.value = 190;
    suz.Q.value = 0.9;
    suz.connect(this.dip);
    suz.connect(this.yanki);
    for (const [tur, f, a, v] of [['sawtooth', 43.65, -5, 0.17], ['sawtooth', 43.65, 6, 0.17], ['sawtooth', 130.81, 3, 0.15], ['sawtooth', 174.61, -4, 0.12], ['square', 87.31, 2, 0.1]]) this._osc(tur, f, a).connect(this._kazanc(v)).connect(suz);
    // mıknatıs vuruşları: iki hızlı darbe dizisi üst üste
    this.vurus = this._kazanc(0);
    const bp = (this.vurusSuz = c.createBiquadFilter());
    bp.type = 'bandpass';
    bp.frequency.value = 320;
    bp.Q.value = 0.8;
    this.vurus.connect(bp);
    bp.connect(this.dip);
    const s = c.sampleRate;
    const olcu = 0.75; // saniye; kalıp başa dönünce duyulmasın diye tam bölünür
    const b = c.createBuffer(1, Math.round(s * olcu * 2), s);
    const d = b.getChannelData(0);
    const darbe = (t, f, v, son) => {
      const i0 = Math.round(t * s);
      for (let i = 0; i < s * 0.055 && i0 + i < d.length; i++) {
        const u = i / s;
        const kare = Math.sin(2 * Math.PI * f * u) + 0.5 * Math.sin(2 * Math.PI * f * 2.01 * u) + 0.33 * Math.sin(2 * Math.PI * f * 3.02 * u);
        d[i0 + i] += kare * v * Math.exp(-u * son) * Math.min(1, i / 40);
      }
    };
    for (let i = 0; i < 24; i++) darbe((i * olcu) / 12, i % 12 < 8 ? 262 : 233, i % 4 === 0 ? 0.5 : 0.28, 62);
    for (let i = 0; i < 12; i++) darbe((i * olcu) / 6 + olcu / 24, 524, 0.1, 90);
    this.vurusK = c.createBufferSource();
    this.vurusK.buffer = b;
    this.vurusK.loop = true;
    this.vurusK.connect(this.vurus);
    this.vurusK.start();
    // kesimin sürtünmesi
    this.surtme = this._kazanc(0);
    this.surtmeSuz = c.createBiquadFilter();
    this.surtmeSuz.type = 'bandpass';
    this.surtmeSuz.frequency.value = 1200;
    this.surtmeSuz.Q.value = 2.2;
    const gk = c.createBufferSource();
    gk.buffer = this.gurultu;
    gk.loop = true;
    gk.connect(this.surtmeSuz).connect(this.surtme);
    this.surtme.connect(this.ana);
    this.surtme.connect(this.yanki);
    gk.start();
    // tarama düzleminin sesi: yüksek, ince iki ton
    this.tarama = this._kazanc(0);
    this.taramaO = [this._osc('sine', 1318.5), this._osc('sine', 1975.5)];
    this.taramaO.forEach((o, i) => o.connect(this._kazanc(i ? 0.35 : 1)).connect(this.tarama));
    const tl = this._osc('sine', 11.5);
    const tg = this._kazanc(0.5);
    const tt = this._kazanc(0.5);
    tl.connect(tg).connect(tt.gain);
    this.tarama.connect(tt);
    tt.connect(this.ana);
    tt.connect(this.yanki);
  }

  // Her karede: kesim hızı (cm/sn), tarama 0-1, açıklık 0-1, yer 0-1
  surekli({ acik = 0, kesim = 0, kesik = 0, tarama = 0, yer = 0.5 }, z = this.c.currentTime) {
    const k = Math.min(1, kesim / 9);
    const h = (p, v, ts) => p.setTargetAtTime(v, z, ts);
    // Telefon hoparlörü 150 Hz'in altını duyurmaz: gövde orta frekanslarda kurulur.
    h(this.dip.gain, acik * (0.17 + 0.27 * kesik + 0.14 * k), kesik ? 0.08 : 0.35);
    h(this.suz.frequency, 205 + kesik * 330 + k * 1500, k > 0.05 ? 0.09 : 0.4);
    h(this.vurus.gain, acik * (0.36 + 0.44 * kesik + 0.5 * k), 0.12);
    h(this.vurusSuz.frequency, 300 + 800 * k + 170 * kesik, 0.15);
    h(this.surtme.gain, 0.05 * k * k + 0.03 * k, 0.05);
    h(this.surtmeSuz.frequency, 700 + 2600 * yer, 0.08);
    h(this.tarama.gain, 0.022 * tarama, 0.09);
    this.taramaO.forEach((o, i) => h(o.frequency, (i ? 1975.5 : 1318.5) * 2 ** ((yer - 0.5) * 1.1), 0.06));
  }

  _ton({ tur = 'sine', f, f2 = f, sure, v, z, yan = 0, yk = 0.3, giris = 0.003 }) {
    const c = this.c;
    const o = c.createOscillator();
    o.type = tur;
    o.frequency.setValueAtTime(f, z);
    if (f2 !== f) o.frequency.exponentialRampToValueAtTime(f2, z + sure);
    const g = c.createGain();
    g.gain.setValueAtTime(0, z);
    g.gain.linearRampToValueAtTime(v, z + giris);
    g.gain.exponentialRampToValueAtTime(1e-4, z + sure);
    const p = c.createStereoPanner();
    p.pan.value = yan;
    o.connect(g).connect(p);
    p.connect(this.ana);
    if (yk) p.connect(this._kazanc(yk)).connect(this.yanki);
    o.start(z);
    o.stop(z + sure + 0.05);
  }
  _his({ f0, f1, sure, v, z, q = 1.2, yan = 0, yk = 0.4, tepe = 0.4 }) {
    const c = this.c;
    const k = c.createBufferSource();
    k.buffer = this.gurultu;
    k.loop = true;
    const s = c.createBiquadFilter();
    s.type = 'bandpass';
    s.Q.value = q;
    s.frequency.setValueAtTime(f0, z);
    s.frequency.exponentialRampToValueAtTime(f1, z + sure);
    const g = c.createGain();
    g.gain.setValueCurveAtTime(f32(48, (i, n) => {
      const u = i / (n - 1);
      return v * (u < tepe ? (u / tepe) ** 2 : (1 - (u - tepe) / (1 - tepe)) ** 2);
    }), z, sure);
    const p = c.createStereoPanner();
    p.pan.value = yan;
    k.connect(s).connect(g).connect(p);
    p.connect(this.ana);
    if (yk) p.connect(this._kazanc(yk)).connect(this.yanki);
    k.start(z, (z * 0.37) % 1.5);
    k.stop(z + sure + 0.02);
  }
  _vur(z, v = 1, f = 46) {
    this._ton({ f: f * 2.6, f2: f, sure: 0.95, v: 0.75 * v, z, yk: 0.35, giris: 0.004 });
    this._ton({ tur: 'triangle', f: f * 7, f2: f * 2.2, sure: 0.32, v: 0.5 * v, z, yk: 0.35 });
    this._his({ f0: 900, f1: 120, sure: 0.35, v: 0.35 * v, z, q: 0.7, tepe: 0.04 });
  }

  // Tek seferlik olaylar
  olay(ad, bilgi = {}, z = this.c.currentTime + 0.005) {
    switch (ad) {
      case 'yuz':
        this._his({ f0: 300, f1: 3800, sure: 0.9, v: 0.18, z, tepe: 0.7 });
        this._ton({ f: 1046.5, sure: 0.5, v: 0.05, z: z + 0.45 });
        this._ton({ f: 1568, sure: 0.7, v: 0.045, z: z + 0.57 });
        break;
      case 'cerceve':
        this._his({ f0: 500, f1: 7200, sure: 0.42, v: 0.3, z, yan: -0.3 });
        this._his({ f0: 800, f1: 5200, sure: 0.5, v: 0.22, z: z + 0.06, yan: 0.35 });
        for (let i = 0; i < 6; i++) this._ton({ tur: 'square', f: 2600 + i * 380, sure: 0.03, v: 0.018, z: z + 0.1 + i * 0.045, yan: i % 2 ? 0.4 : -0.4 });
        break;
      case 'cerceveKapandi':
        this._his({ f0: 5200, f1: 380, sure: 0.4, v: 0.26, z, tepe: 0.2 });
        break;
      case 'bas':
        this._ton({ f: 2350, f2: 1850, sure: 0.05, v: 0.09, z, yan: 0.4 });
        this._ton({ tur: 'triangle', f: 340, f2: 210, sure: 0.09, v: 0.16, z, yan: 0.3 });
        break;
      case 'kesim':
        this._vur(z, 1.5);
        break;
      case 'palet': {
        const l = [[523.25, 784, 1174.7], [659.25, 987.8, 1480], [440, 659.25, 880], [587.3, 880, 1318.5]][bilgi.gor ?? 0];
        l.forEach((f, i) => this._ton({ f, sure: 0.5, v: 0.07, z: z + i * 0.07, yan: (i - 1) * 0.4 }));
        this._his({ f0: 6000, f1: 700, sure: 0.6, v: 0.13, z, tepe: 0.25 });
        break;
      }
      case 'eksen':
        this._ton({ f: 880, sure: 0.12, v: 0.08, z });
        this._ton({ f: 1318.5, sure: 0.18, v: 0.07, z: z + 0.07 });
        break;
      case 'etiket': {
        // Üst üste binmesin; her isim ayrı bir tiz
        const s = Math.max(z, this.sonEtiket + 0.055);
        if (s - z > 0.35) break;
        this.sonEtiket = s;
        const f = [2637, 3520, 2960, 4186, 3322, 4699][this.etiketNo++ % 6];
        const yan = (bilgi.yan || 0) * 0.65;
        // ince, elektronik bir bip: üç tiz birlikte
        for (const [k, v] of [[1, 0.055], [1.5, 0.034], [2.67, 0.024]]) this._ton({ f: f * k, sure: 0.07, v, z: s, yan, yk: 0.35 });
        this._ton({ f: f * 2, sure: 0.04, v: 0.03, z: s + 0.05, yan, yk: 0.35 });
        break;
      }
      case 'alindi':
        this._vur(z, 0.7, 55);
        this._his({ f0: 260, f1: 2400, sure: 0.75, v: 0.34, z, tepe: 0.55 });
        this._ton({ tur: 'triangle', f: 196, f2: 392, sure: 0.6, v: 0.1, z, giris: 0.12 });
        break;
      case 'tarama':
        this._his({ f0: 1600, f1: 6400, sure: 0.35, v: 0.12, z });
        break;
      case 'kutu':
        if (bilgi.acik) {
          this._his({ f0: 200, f1: 3000, sure: 0.55, v: 0.3, z, tepe: 0.6 });
          for (let i = 0; i < 12; i++) this._ton({ tur: 'square', f: 1400 + i * 210, sure: 0.028, v: 0.02, z: z + i * 0.034, yan: Math.sin(i * 2) * 0.6 });
          this._vur(z + 0.42, 0.5, 58);
        } else this._his({ f0: 3400, f1: 220, sure: 0.45, v: 0.28, z, tepe: 0.2 });
        break;
      case 'yuzey':
        this._ton({ tur: 'triangle', f: 520, f2: 390, sure: 0.12, v: 0.16, z });
        this._ton({ f: 3100, sure: 0.05, v: 0.05, z });
        break;
      case 'takildi':
        this._his({ f0: 2600, f1: 300, sure: 0.3, v: 0.3, z, tepe: 0.8 });
        break;
      case 'birakildi':
        this._his({ f0: 1800, f1: 320, sure: 0.65, v: 0.24, z, tepe: 0.7 });
        break;
      case 'oturdu':
        this._vur(z, 1.15, 41);
        [392, 587.3, 784].forEach((f) => this._ton({ f, sure: 1.6, v: 0.045, z: z + 0.02, yk: 0.8 }));
        break;
    }
  }

  sessiz(evet) {
    this.sesli = !evet;
    this.ana.gain.setTargetAtTime(evet ? 0 : this.duzey, this.c.currentTime, 0.04);
  }
  async ac() {
    if (this.c.state !== 'running') await this.c.resume?.();
  }
  dur() {
    this.surekli({});
  }
}
