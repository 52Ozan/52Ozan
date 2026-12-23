/* Uçuş: enerji korunumlu süzülme, çırpma itkisi, yatışla dönüş, tutunma kaybı, konma */
(() => {
  const B = BGZ, T = THREE, { clamp, lerp, damp, sat } = B, G = 9.81, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  /* saf fizik adımı: test edilebilir, sahneden bağımsız. s: {v, yaw, pit, rol, ws, en}; c: {x, y, flap, dive} */
  B.flightStep = (s, c, dt) => {
    const fl = c.flap && s.en > .02 ? 1 : 0; s.rol = damp(s.rol, clamp(c.x, -1, 1) * 1.18, 3.4, dt); s.pitR = damp(s.pitR || 0, c.y * lerp(1.25, .85, sat(s.v / 120)), 5, dt); s.pit += s.pitR * dt; if (Math.abs(c.y) < .05) s.pit = damp(s.pit, c.dive ? -.6 : fl ? .10 : -.045, .55, dt); s.pit = clamp(s.pit, -1.35, 1.22);
    s.yawR = -Math.tan(s.rol) * G * 1.75 / Math.max(s.v, 17); s.yawR = clamp(s.yawR, -1.5, 1.5); s.yaw = wrap(s.yaw + s.yawR * dt);
    const drag = (c.dive ? 2.0e-4 : 3.04e-4) * (1 + .55 * Math.abs(s.rol)), cruise = s.v < 36 && s.pit < .35 && !c.dive ? (36 - s.v) * .16 : 0, thrust = fl * 15 * Math.max(0, 1 - s.v / 105) + cruise; s.auto = cruise > .5 ? sat(cruise / 4) : 0;
    s.v += (-G * .92 * Math.sin(s.pit) + thrust - drag * s.v * s.v) * dt; s.v = clamp(s.v, 3, 175);
    const lift = sat(Math.pow(s.v / 19, 2)), sink = -(1 - lift) * 15 * (1 - .92 * fl) + fl * (1 - sat(s.v / 40)) * 6.5; s.ws = damp(s.ws, sink, 2.2, dt); if (lift < .6 && !fl && s.pit > .15) s.pit = damp(s.pit, -.25, 1.6, dt);
    s.en = clamp(s.en + (fl ? -.055 : .075) * dt, 0, 1); s.fl = fl; return s;
  };
  B.Flight = class {
    constructor(w) { this.w = w; this.pos = new T.Vector3(); this.f = new T.Vector3(); this.q = new T.Quaternion(); this.e = new T.Euler(0, 0, 0, 'YXZ'); this.mode = 'fly'; this.fire = 1; this.shake = 0; this.skim = 0; this.reset(-4400, 170, 10700, -.95); }
    reset(x, y, z, yaw) { this.s = { v: 46, yaw, pit: 0, rol: 0, ws: 0, en: 1, yawR: 0, pitR: 0 }; this.pos.set(x, y, z); this.mode = 'fly'; this.f.set(-Math.sin(yaw), 0, -Math.cos(yaw)); this.e.set(0, yaw, 0); this.q.setFromEuler(this.e); this.safe = null; }
    /* altındaki yüzey: {y, tür} */
    ground(x, z, r = 2.5) { const w = this.w, t = w.ter.height(x, z); let y = Math.max(0, t), k = t > .5 ? 'yer' : 'su'; const a = w.city.roof(x, z, r), b = w.land.solid(x, z, r); if (a > y) { y = a; k = 'çatı'; } if (b > y) { y = b; k = 'yapı'; } return { y, k }; }
    land() { /* E: yakın tüneğe ya da ilerideki zemine kon */
      if (this.mode === 'perch') return this.takeoff(); if (this.mode !== 'fly') return null; const p = this.pos; let best = null, bd = 190; for (const q of this.w.land.perch) { const d = Math.hypot(q.x - p.x, q.y - p.y, q.z - p.z); if (d < bd) { bd = d; best = q; } }
      if (!best) { const d = clamp(this.s.v * 1.5, 25, 80), x = p.x + this.f.x * d, z = p.z + this.f.z * d, g = this.ground(x, z, .5), h = p.y - g.y; if (g.k === 'su') return 'su'; if (h > 130 || h < -10) return 'uzak'; if (this.w.land.deck(x, z)) return 'uzak'; best = { ad: null, x, y: g.y, z }; }
      this.tgt = best; this.mode = 'land'; this.lt = 0; this.p0 = p.clone(); this.v0 = this.f.clone().multiplyScalar(this.s.v); this.ld = clamp(p.distanceTo(new T.Vector3(best.x, best.y + 3, best.z)) / 26, 2.2, 6.5); return best; }
    takeoff() { this.mode = 'fly'; this.s.v = 17; this.s.pit = .45; this.s.rol = 0; this.s.ws = 9; this.boost = 1.6; this.pos.y += 2.5; return null; }
    step(dt, c) {
      const s = this.s, p = this.pos, w = this.w; this.firing = c.fire && this.fire > .02 && !this.lock; if (this.firing) this.fire = Math.max(0, this.fire - dt * .20); else { this.fire = Math.min(1, this.fire + dt * .14); } if (this.fire < .02) this.lock = true; if (this.fire > .22 || !c.fire) this.lock = false; this.shake = Math.max(0, this.shake - dt * 1.8); this.skim = damp(this.skim, 0, 4, dt); this.hitEv = null;
      if (this.mode === 'land') { this.lt += dt; const u = sat(this.lt / this.ld), t = this.tgt, e = u * u * (3 - 2 * u), T3 = new T.Vector3(t.x, t.y + 2.95, t.z), a = this.p0.clone().addScaledVector(this.v0, this.ld * .38 * u * (1 - u * .55)), up = Math.sin(u * Math.PI) * 9; const n = a.lerp(T3, e); n.y += up * (1 - u); const mv = n.clone().sub(p); p.copy(n); s.v = damp(s.v, lerp(28, 2, u), 3, dt); if (mv.lengthSq() > 1e-5 && u < .8) s.yaw += wrap(Math.atan2(-mv.x, -mv.z) - s.yaw) * Math.min(1, dt * 2.2); s.pit = damp(s.pit, .55 * Math.sin(u * Math.PI), 4, dt); s.rol = damp(s.rol, 0, 4, dt); s.yawR = 0; s.pitR = 0; s.fl = 1; if (u >= 1) { this.mode = 'perch'; this.shake = .35; this.hitEv = 'kondu'; } }
      else if (this.mode === 'perch') { s.v = 0; s.pit = damp(s.pit, .10, 3, dt); s.rol = damp(s.rol, 0, 3, dt); s.yawR = -c.x * .7; s.yaw += s.yawR * dt; s.pitR = 0; s.fl = 0; s.en = Math.min(1, s.en + dt * .3); p.y = this.tgt.y + 2.95; if (c.flap) this.takeoff(); }
      else {
        if (this.boost > 0) { this.boost -= dt; c = { ...c, flap: true }; s.en = Math.max(s.en, .1); } B.flightStep(s, c, dt); const px = p.x, pz = p.z, cp = Math.cos(s.pit); this.f.set(-Math.sin(s.yaw) * cp, Math.sin(s.pit), -Math.cos(s.yaw) * cp); p.addScaledVector(this.f, s.v * dt); p.y += s.ws * dt;
        const g = this.ground(p.x, p.z), mn = g.k === 'su' ? 2.3 : 3.1; if (p.y < g.y + mn) { const dy = g.y + mn - p.y, imp = Math.max(0, -this.f.y * s.v);
          if (g.k === 'su') { p.y = mn; if (imp > 26) { s.v *= .55; this.shake = 1; this.hitEv = 'dalış'; } s.pit = Math.max(s.pit, damp(s.pit, .10, 7, dt)); s.v -= s.v * .10 * dt; this.skim = 1; s.ws = Math.max(s.ws, 0); }
          else if (dy < 5 + imp * dt * 1.5) { p.y = g.y + mn; if (imp > 16) { this.shake = .8; this.hitEv = 'çarptı'; s.v *= .8; } s.pit = Math.max(s.pit, damp(s.pit, .14, 8, dt)); s.v *= 1 - .22 * dt; s.ws = 0; }
          else { p.x = px; p.z = pz; p.y += Math.min(dy, 34 * dt); if (s.v > 24) { this.shake = 1; this.hitEv = 'çarptı'; } s.v = Math.max(10, s.v * .5); s.pit = damp(s.pit, .9, 9, dt); s.ws = 8; } }
        const d = w.land.deck(p.x, p.z); if (d && p.y > d[0] - 3 && p.y < d[1] + 3.1) { const m = (d[0] + d[1]) / 2; if (p.y < m) { p.y = d[0] - 3; s.pit = Math.min(s.pit, -.05); } else { p.y = d[1] + 3.1; s.pit = Math.max(s.pit, .04); } if (Math.abs(this.f.y) * s.v > 12) { this.shake = .9; this.hitEv = 'çarptı'; s.v *= .75; } }
        const X = 13200, Z = 15900; this.edge = Math.abs(p.x) > X - 500 || Math.abs(p.z) > Z - 500; if (Math.abs(p.x) > X || Math.abs(p.z) > Z) { const a = Math.atan2(p.x, p.z), da = wrap(a - s.yaw); s.yaw += clamp(da, -1, 1) * dt * 1.6; } if (p.y > 2700) { p.y = 2700; s.pit = Math.min(s.pit, 0); } this.agl = p.y - g.y; this.gk = g.k;
      }
      const cp = Math.cos(s.pit); this.f.set(-Math.sin(s.yaw) * cp, Math.sin(s.pit), -Math.cos(s.yaw) * cp); this.e.set(s.pit + (this.mode === 'fly' ? sat(1 - s.v / 26) * .30 : 0), s.yaw, -s.rol); this.q.setFromEuler(this.e);
    }
  };
})();
