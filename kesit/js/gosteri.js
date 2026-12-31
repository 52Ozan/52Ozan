// Gösteri: hayalet kullanıcı gerçek etkileşimi oynatır. Açılış ekranında döner, tanıtım klibinde de aynısı kullanılır.

import { Etkilesim } from './etkilesim.js';
import { Hayalet, SURE } from './hayalet.js';
import { Kamera, yum } from './mat.js';

export { SURE };

export class Gosteri {
  constructor({ yuzAgi, isimler, olay = () => {} }) {
    this.kam = new Kamera();
    this.kam.ayna = false;
    this.olay = olay;
    this.isimler = isimler;
    this.hayalet = new Hayalet(document.createElement('canvas'), yuzAgi);
    this.etk = new Etkilesim({ isimler, olay: (ad, b) => this.olay(ad, b) });
    this.t = 0;
    this.kareNo = 0;
  }

  // yer: { x, y } kafanın ekrandaki yeri (0-1), boy: kafanın ekran yüksekliğine payı, uiH: denetimlerin sığacağı yükseklik
  yerlestir(W, H, { x = 0.5, y = 0.42, boy = 0.44, uiH = H, pay = {}, don = -0.2, sol0 = 0, tasi = 0.3, alt0 = 0 } = {}) {
    this.kam.kur(W, H, W, H);
    const w = 23 / boy / 1.2256;
    const [a, b, z] = this.kam.ac(x * W, y * H, w);
    this.etk.yerlestir(W, uiH, { ...pay, dik: H > W });
    this.etk.ui.H = H;
    this.etk.ui.sol0 = sol0;
    if (alt0) this.etk.ui.alt0 = alt0;
    this.hayalet.kur(this.kam, { x: a, y: b - 2.2, z, don: -Math.atan2(a, w) + don, tasi }, this.etk);
  }

  sifirla() {
    this.t = 0;
    this.etk.sifirla('kamera');
    this.etk.gor = this.etk.gor0 = 0;
    this.etk.gec = 1;
  }

  // Bir adım ilerlet; sahne.ciz için paketi döndürür
  adim(dt, sahne) {
    if (this.t + dt >= SURE) this.sifirla();
    this.t += dt;
    const { eller, yuz } = this.hayalet.adim(this.t);
    this.etk.guncelle({ eller, yuz, kam: this.kam, t: this.t, dt });
    const g = yum(this.t, 0, 1.1) * (1 - yum(this.t, SURE - 0.9, SURE - 0.05));
    this.hayalet.ciz(g);
    sahne.kareYukle(this.hayalet.tuval, 'gosteri');
    sahne.kareSec('gosteri');
    const d = this.etk.sahneDurumu();
    d.kafalar[0].opak *= yum(this.t, 0.5, 1.5) * (1 - yum(this.t, SURE - 1.2, SURE - 0.3));
    return { kam: this.kam, ...d, varlik: 1, karar: 1.05, parla: 0.3, t: this.t };
  }
}
