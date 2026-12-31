// Arayüz sesleri: hepsi burada üretilir. Pencere gerilirken alçak bir uğultu, açılınca tıkırtı.

export class Ses {
  constructor(baglam) {
    this.c = baglam;
    this.cikis = baglam.createGain();
    this.cikis.gain.value = 0.5;
    const sikis = baglam.createDynamicsCompressor();
    this.cikis.connect(sikis);
    sikis.connect(baglam.destination);
    this.kayit = null; // kayıt sürerken ses buraya da gider
    this.son = sikis;
    const n = baglam.sampleRate;
    this.gurultu = baglam.createBuffer(1, n, n);
    const d = this.gurultu.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    this.acik = true;
    this.ugultular = new Map();
  }

  sustur(evet) {
    this.acik = !evet;
    this.cikis.gain.setTargetAtTime(evet ? 0 : 0.5, this.c.currentTime, 0.02);
  }

  kaydaBagla(evet) {
    if (evet) {
      this.kayit = this.c.createMediaStreamDestination();
      this.son.connect(this.kayit);
      return this.kayit.stream;
    }
    if (this.kayit) this.son.disconnect(this.kayit);
    this.kayit = null;
    return null;
  }

  _zarf(g, t, tepe, sure, giris = 0.003) {
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(tepe, t + giris);
    g.gain.exponentialRampToValueAtTime(0.0001, t + sure);
  }

  _ton(f0, f1, sure, tepe, tur = 'sine', gecikme = 0) {
    const t = this.c.currentTime + gecikme;
    const o = this.c.createOscillator();
    const g = this.c.createGain();
    o.type = tur;
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(f1, t + sure);
    this._zarf(g, t, tepe, sure);
    o.connect(g).connect(this.cikis);
    o.start(t);
    o.stop(t + sure + 0.02);
  }

  _hisirti(f0, f1, q, sure, tepe, gecikme = 0) {
    const t = this.c.currentTime + gecikme;
    const s = this.c.createBufferSource();
    s.buffer = this.gurultu;
    const b = this.c.createBiquadFilter();
    b.type = 'bandpass';
    b.Q.value = q;
    b.frequency.setValueAtTime(f0, t);
    b.frequency.exponentialRampToValueAtTime(f1, t + sure);
    const g = this.c.createGain();
    this._zarf(g, t, tepe, sure);
    s.connect(b).connect(g).connect(this.cikis);
    s.start(t, Math.random() * 0.5);
    s.stop(t + sure + 0.02);
  }

  // Pencere gerilirken: röntgen tüpünün uğultusu, pencere büyüdükçe açılır
  ger(id, oran) {
    const t = this.c.currentTime;
    let u = this.ugultular.get(id);
    if (!u) {
      const g = this.c.createGain();
      const s = this.c.createBiquadFilter();
      s.type = 'lowpass';
      s.Q.value = 4;
      s.frequency.value = 160;
      g.gain.value = 0;
      const o = [100, 200.6, 50.2].map((f, i) => {
        const x = this.c.createOscillator();
        x.type = i ? 'sawtooth' : 'triangle';
        x.frequency.value = f;
        x.connect(s);
        x.start();
        return x;
      });
      s.connect(g).connect(this.cikis);
      this.ugultular.set(id, (u = { g, s, o }));
      this._ton(1500, 2100, 0.05, 0.09);
    }
    u.g.gain.setTargetAtTime(0.03 + 0.07 * oran, t, 0.06);
    u.s.frequency.setTargetAtTime(170 + 900 * oran, t, 0.06);
  }

  _gerilmeBitti(id) {
    const u = this.ugultular.get(id);
    if (!u) return;
    this.ugultular.delete(id);
    const t = this.c.currentTime;
    u.g.gain.setTargetAtTime(0, t, 0.05);
    for (const o of u.o) o.stop(t + 0.4);
  }

  // Yarım kalan bütün pencereler (ekran kapandı, hepsi silindi)
  uguldama() {
    for (const id of [...this.ugultular.keys()]) this._gerilmeBitti(id);
  }

  acildi(id) {
    this._gerilmeBitti(id);
    this._hisirti(2600, 900, 1.4, 0.07, 0.5);
    this._ton(190, 70, 0.12, 0.42, 'triangle');
    this._hisirti(1400, 3600, 2.5, 0.42, 0.11, 0.05); // tarama
    this._ton(620, 1240, 0.4, 0.035, 'sine', 0.05);
  }
  vazgecti(id) {
    this._gerilmeBitti(id);
    this._ton(420, 240, 0.09, 0.09);
  }
  tutuldu() {
    this._ton(900, 1250, 0.045, 0.12);
  }
  birakildi(id) {
    this._gerilmeBitti(id);
    this._ton(520, 300, 0.07, 0.16, 'triangle');
    this._hisirti(1800, 1100, 2, 0.04, 0.16);
  }
  silindi(id) {
    this._gerilmeBitti(id);
    this._hisirti(2400, 260, 1.2, 0.26, 0.34);
    this._ton(330, 90, 0.24, 0.12, 'triangle');
  }
  cekildi() {
    this._hisirti(5200, 2400, 1.2, 0.035, 0.5);
    this._hisirti(3000, 1200, 1.2, 0.06, 0.42, 0.085);
    this._ton(140, 80, 0.09, 0.3, 'triangle', 0.085);
  }
}
