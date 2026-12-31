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
