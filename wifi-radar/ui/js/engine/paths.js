// One signal path: router <-> device. Keeps recent readings and answers one
// question: how much more does this path vary now than when nobody moves?

export const QUANT = 0.15;        // dB², keeps whole-decibel readings from producing log(0)
const KEEP_MS = 90_000;
const MAX_SPAN = 20_000;
export const LOOKBACK = { min: 4_000, fade: 0.35 };
const DEFAULT_SPREAD = 0.45;      // typical spread of log-variation on a quiet path
const AUTO_KEEP = 900;            // about 15 minutes of one-per-second quiet tracking

const median = (list) => {
  if (!list.length) return NaN;
  const s = [...list].sort((a, b) => a - b);
  return s[s.length >> 1];
};

export class Path {
  constructor(id, learned = null) {
    this.id = id;
    this.t = []; this.v = [];
    this.auto = []; this.autoAt = -Infinity;
    this.setLearned(learned);
    this.runStart = null;         // when the current unbroken run of one value began
    this.longestQuietRun = 0;
  }

  setLearned(learned) { this.learned = learned && Number.isFinite(learned.m) ? learned : null; }

  push(t, rssi) {
    if (!Number.isFinite(rssi) || rssi >= 0 || rssi < -110 || !Number.isFinite(t)) return false;
    if (this.t.length && t <= this.t[this.t.length - 1]) return false;
    if (!this.v.length || this.v[this.v.length - 1] !== rssi) this.runStart = t;
    this.t.push(t); this.v.push(rssi);
    while (this.t.length > 2 && t - this.t[0] > KEEP_MS) { this.t.shift(); this.v.shift(); }
    return true;
  }

  get last() { return this.v[this.v.length - 1]; }

  interval() {
    const n = this.t.length;
    if (n < 3) return 1000;
    const gaps = [];
    for (let i = Math.max(1, n - 30); i < n; i++) gaps.push(this.t[i] - this.t[i - 1]);
    return median(gaps);
  }

  /** Statistics of the most recent readings, or null when there are too few. */
  look(now) {
    const n = this.t.length;
    if (!n) return null;
    const step = this.interval();
    if (now - this.t[n - 1] > Math.max(3000, step * 4)) return null;
    const span = Math.min(MAX_SPAN, Math.max(LOOKBACK.min, step * 8));
    // Recent readings count more, which halves the delay of a plain window.
    const fade = span * LOOKBACK.fade;
    let i = n - 1, sum = 0, mass = 0, mass2 = 0;
    for (; i >= 0 && now - this.t[i] <= span; i--) {
      const w = Math.exp(-(now - this.t[i]) / fade);
      sum += w * this.v[i]; mass += w; mass2 += w * w;
    }
    if (n - 1 - i < 4) return null;
    const mean = sum / mass;
    let sq = 0;
    for (let k = i + 1; k < n; k++) sq += Math.exp(-(now - this.t[k]) / fade) * (this.v[k] - mean) ** 2;
    const variation = sq / (mass - mass2 / mass);
    return { mean, variation, log: Math.log(variation + QUANT), span, trust: this.#trust(now) };
  }

  // Some routers repeat a stored value for a long time. A frozen reading is not
  // evidence of stillness, so its weight fades once it has been frozen for
  // longer than this path ever was while being learned.
  #trust(now) {
    const frozen = now - (this.runStart ?? now);
    const normal = Math.max(20_000, (this.learned?.run || 0) * 2);
    return frozen <= normal ? 1 : Math.max(0, 1 - (frozen - normal) / normal);
  }

  /** Feed the slow quiet-level estimate. Call about once a second or faster. */
  watch(now, look) {
    if (!look || now - this.autoAt < 1000) return;
    this.autoAt = now;
    this.auto.push(look.log);
    if (this.auto.length > AUTO_KEEP) this.auto.shift();
  }

  /** Quiet level {m, s}: learned if there is one, nudged by what is seen over time. */
  quiet() {
    let seen = null;
    if (this.auto.length >= 8) {
      const s = [...this.auto].sort((a, b) => a - b);
      seen = s[Math.floor(s.length * 0.2)] + 0.5 * DEFAULT_SPREAD;
    }
    if (this.learned) {
      const { m, s } = this.learned;
      const drift = seen !== null && this.auto.length >= 300 ? Math.max(-0.7, Math.min(0.7, seen - m)) : 0;
      return { m: m + drift, s: Math.max(0.35, s) };
    }
    return seen === null ? null : { m: seen, s: DEFAULT_SPREAD };
  }
}
