/* Sörf fiziği.
 *
 * Sörfçü dalganın yüzeyinde kayan bir kütledir; hareket dalgayla birlikte giden
 * çerçevede hesaplanır. Bu çerçevede su, dalganın yüzünden yukarı akar ve yana
 * doğru -Vp ile geçer. Kuvvetler: yerçekimi, tahtanın boyuna sürtünmesi, rayların
 * yanal tutuşu. Dalganın "itmesi" ayrıca yazılmadı: rayların yukarı akan suyu
 * tutmasından kendiliğinden çıkar.
 */
(function (root) {
  const W = typeof module !== 'undefined' ? require('./wave.js') : root.Wave;
  const { clamp, mix, smooth, sample } = W, G = 9.81;
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const len = a => Math.hypot(a[0], a[1], a[2]);
  const norm = a => { const l = len(a) || 1; a[0] /= l; a[1] /= l; a[2] /= l; return a; };
  const sub = (a, n, k) => { a[0] -= n[0] * k; a[1] -= n[1] * k; a[2] -= n[2] * k; return a; };
  const t0 = new Float64Array(7), t1 = new Float64Array(7), t2 = new Float64Array(7);

  class Ride {
    constructor(T, seed) {
      this.T = T; this.p = T.p; this.events = []; this.seed = seed || 1;
      this.H = this.p.H; this.time = 0; this.sec = 9; this.close = 0; this.landT = -9; this.warned = false; this.rnd = 1 + Math.floor(this.seed * 99991) % 2147483646; this.peel = 0; this.flow = 0;
      this.u = 118; this.sig = 1.75; this.lean = 0; this.tuck = 0; this.stall = 0;
      this.state = 'ride'; this.balance = 1; this.score = 0; this.combo = 1; this.comboT = 0;
      this.barrel = false; this.barrelT = 0; this.barrelOut = 0; this.airT = 0; this.g = 1; this.slip = 0; this.turn = 0;
      this.stats = { top: 0, tube: 0, tubeTotal: 0, tubes: 0, snaps: 0, airs: 0, maxH: this.H, dist: 0 };
      this.pos = [0, 0, 0]; this.n = [0, 1, 0]; this.detach = 0; this.lastUp = -9; this.lastDown = -9; this.spin = 0;
      this.frame();
      const c = Math.sqrt(G * this.H);
      // jet ski ipi bıraktı: yüzün üstünden çapraz iniş
      this.d = norm([0.55, -0.62, 0.55]); sub(this.d, this.n, dot(this.d, this.n)); norm(this.d);
      this.v = this.d.map(x => x * 0.5 * c); this.r = this.v.slice();
      this.speed = 0.8 * c; this.ground = c;
    }
    emit(type, data) { this.events.push(Object.assign({ type }, data)); }

    /* yüzeydeki konum, teğetler, normal */
    frame() {
      const { T, H } = this, u = this.u, s = this.sig;
      const u0 = Math.max(0, u - 0.6), u1 = Math.min(W.NU - 1.01, u + 0.6);
      sample(T, u, s, t0); this.foam = t0[3]; this.arc = t0[2];
      this.pos = [s * H, t0[1] * H, t0[0] * H];
      const bn = [t0[4], t0[5], t0[6]];
      sample(T, u0, s, t1); sample(T, u1, s, t2);
      this.Pu = [0, (t2[1] - t1[1]) * H / (u1 - u0), (t2[0] - t1[0]) * H / (u1 - u0)];
      sample(T, u, s - 0.03, t1); sample(T, u, s + 0.03, t2);
      this.Ps = [H, (t2[1] - t1[1]) * H / 0.06, (t2[0] - t1[0]) * H / 0.06];
      let n = cross(this.Pu, this.Ps); if (dot(n, bn) < 0) n = n.map(x => -x);
      this.n = len(n) > 1e-6 ? norm(n) : norm(bn);
      this.up = norm(this.Pu.slice());
    }

    vp() {
      // kırılma hızı nefes alır: bazı bölümler aniden kapanır
      const t = this.time * Math.sqrt(12 / this.H), a = this.seed;
      const surge = 0.5 * Math.sin(0.43 * t + a) + 0.3 * Math.sin(1.07 * t + 2.1 * a) + 0.2 * Math.sin(0.19 * t + a * 0.7);
      const ease = smooth(0, 6, this.time), hard = this.p.endless ? 1 + 0.0018 * this.time : 1;
      return this.p.vp * Math.sqrt(G * this.H) * hard * (mix(0.8, 1 + this.p.surge * surge, ease) + this.close);
    }

    /* Kapanan bölüm: önce uyarı, sonra dudak bir süre çok daha hızlı koşar */
    section(dt) {
      const ts = Math.sqrt(this.H / 12), q = this.sec -= dt / ts, amp = this.p.section * (this.p.endless ? 1 + this.time / 90 : 1);
      if (q < 0 && !this.warned) { this.warned = true; this.emit('section'); }
      const t = -q - 1; this.close = amp * smooth(0, 0.5, t) * (1 - smooth(1.9, 2.7, t));
      if (t > 2.7) { this.rnd = (this.rnd * 16807) % 2147483647; this.sec = 5 + 5 * this.rnd / 2147483647; this.warned = false; if (this.state === 'ride') this.trick('Bölümü geçtin', 260); }
    }

    step(dt, inp) {
      if (this.state === 'wipe' || this.state === 'out') return this.after(dt);
      const H = this.H, p = this.p, c = Math.sqrt(G * H);
      this.time += dt;
      if (p.endless) this.H += dt * 0.26 * (1 + this.time / 120);
      this.section(dt); const vp = this.Vp = this.vp(); this.peel += vp * dt; this.flow += c * dt * 0.75;
      this.lean += (clamp(inp.steer, -1, 1) - this.lean) * Math.min(1, dt * 9);
      this.tuck += ((inp.tuck ? 1 : 0) - this.tuck) * Math.min(1, dt * 7);
      this.stall += ((inp.stall ? 1 : 0) - this.stall) * Math.min(1, dt * 7);
      if (this.state === 'air') this.air(dt, inp); else this.surf(dt, c, vp, inp);
      if (this.state === 'wipe' || this.state === 'out') return;
      this.judge(dt, c, vp);
    }

    surf(dt, c, vp, inp) {
      const { H, p } = this; this.frame();
      const n = this.n, v = this.v, d = this.d;
      sub(d, n, dot(d, n)); norm(d);
      const y = this.pos[1] / H;
      // su akışı: yüzden yukarı, yana doğru geri
      const wUp = 0.42 * c * Math.sqrt(Math.max(0.08, 1 - 0.75 * y)) * smooth(9, 1.5, this.sig);
      const w = [this.up[0] * wUp - vp, this.up[1] * wUp, this.up[2] * wUp]; sub(w, n, dot(w, n));
      const r = [v[0] - w[0], v[1] - w[1], v[2] - w[2]]; this.r = r;
      const rf = dot(r, d), side = cross(n, d), rl = dot(r, side), rs = len(r); this.speed = rs;
      // dönüş: sol = dalgaya yukarı, sağ = aşağı. Girdi yoksa tahta hattını korur.
      const wMax = Math.min(2.7, 26 / Math.max(rs, 4)) * (1 - 0.25 * this.tuck);
      let om = -this.lean * wMax;
      if (Math.abs(inp.steer) < 0.08) {
        const climb = dot(v, this.up) / c, run = clamp((0.0 - d[0]) * 0.8, 0, 1);
        const sink = this.p.sink * smooth(0.12, 0.4, y), drop = smooth(0.8, 2.2, this.time * Math.sqrt(12 / H));   // eller boşken tahta yavaşça çukura süzülür
        om += clamp(-(climb + sink) * 3.4 - run * Math.sign(dot(d, this.up) || 1), -1.1, 1.1) * (1 - Math.abs(this.lean)) * drop;
      }
      // büyük dalgada geri dönüş yok: burun en çok dik yukarı ya da dik aşağı bakar
      if (side[0] * om < 0) om *= clamp((d[0] - (dot(d, this.up) > 0 ? p.climb : 0.2)) / 0.25, 0, 1); else if (d[0] < 0) om = (side[0] < 0 ? -1 : 1) * Math.max(Math.abs(om), 1.2);
      this.turn = om;
      const co = Math.cos(om * dt), si = Math.sin(om * dt);
      this.d = norm([d[0] * co + side[0] * si, d[1] * co + side[1] * si, d[2] * co + side[2] * si]);
      // kuvvetler
      const cd = 0.17 / H * (1 - 0.3 * this.tuck + 3.2 * this.stall + 1.2 * this.foam);
      const grip = 24 + 6 * this.tuck, hold = clamp(-rl * 5.5, -grip, grip);
      this.slip = Math.max(0, Math.abs(rl) - 5.5) / c;
      const a = [0, -G, 0]; sub(a, n, dot(a, n));
      // ray, akışı frenlemekten çok yönünü çevirir: yanal enerjinin çoğu ileri hıza döner (kaldırma)
      // sörfçü tırmanırken bacaklarıyla pompalar: yokuş yukarı ağırlığın bir kısmını taşır
      if (this.lean < 0 && dot(v, this.up) > 0) for (let k = 0; k < 3; k++) a[k] *= 1 + p.pump * this.lean * smooth(3, 9, rs);
      const lift = p.lift * Math.min(18, Math.abs(hold * rl) / Math.max(Math.abs(rf), 3)) * (1 - 0.8 * this.stall);
      const drag = -cd * Math.abs(rf) * rf - 0.12 * Math.sign(rf) + lift;
      for (let k = 0; k < 3; k++) v[k] += (a[k] + drag * d[k] + hold * side[k]) * dt;
      // köpüğün itişi
      if (this.foam > 0.2) v[2] += this.foam * 3 * dt;
      sub(v, n, dot(v, n));
      // ilerle: v = Pu*du + Ps*ds
      const { Pu, Ps } = this, A = dot(Pu, Pu) + 1e-6, B = dot(Pu, Ps), C = dot(Ps, Ps), e = dot(v, Pu), f = dot(v, Ps), D = A * C - B * B + 1e-9;
      const du = clamp((e * C - f * B) / D * dt, -3, 3), ds = (A * f - B * e) / D * dt;
      const prev = this.pos, sp = len(v), age = this.T.ph(this.sig).a;
      if ((this.u + du > 137 && age < 0.12) || this.u + du > W.TIP - 2) return this.launch(c);
      this.u = clamp(this.u + du, 1, W.TIP - 1); this.sig += ds;
      this.frame();
      const vn = dot(v, this.n), N = -vn / dt + G * this.n[1];        // yüzeyin tahtaya baskısı
      this.g = mix(this.g, N / G, Math.min(1, dt * 14));
      if (N < -1.5 && this.u > 70) this.detach += dt; else this.detach = 0;
      sub(v, this.n, vn); const s2 = len(v); if (s2 > 0.1) { const q = mix(1, sp / s2, 0.98); v[0] *= q; v[1] *= q; v[2] *= q; }
      if (this.detach > 0.05) return this.launch(c);
      // denge
      let loss = 0;
      loss += Math.max(0, this.foam - 0.3) * 1.5;
      loss += this.slip * (this.time - this.landT < 1.2 ? 0.5 : 2.2);
      loss += Math.max(0, Math.abs(this.g) - 4.6) * 0.5;
      loss *= 1 - 0.45 * this.tuck;
      this.shake = loss;
      this.balance = clamp(this.balance + (loss > 0.02 ? -loss : 0.22) * dt, 0, 1);
      if (this.balance <= 0) this.wipe(this.foam > 0.5 ? 'Köpük seni yuttu' : this.slip > 0.1 ? 'Raylar tutmadı' : 'Tahta burnunu gömdü');
    }

    launch(c) {
      this.state = 'air'; this.airT = 0; this.detach = 0; this.spin = 0; this.freeSpin = false;
      // dudak öne doğru fırlatır: sörfçü dalganın önüne düşer
      const v = this.v; v[1] = Math.min(v[1] + 0.04 * c, 0.6 * c); v[2] = Math.max(v[2], 0.24 * c); v[0] = Math.max(v[0], 0.1 * c);
      this.airTop = this.pos[1];
    }
    air(dt, inp) {
      const { H, v } = this; this.airT += dt; this.g = 0;
      v[1] -= G * dt;
      const q = 1 - 0.01 * dt; v[0] *= q; v[2] *= q;
      for (let k = 0; k < 3; k++) this.pos[k] += v[k] * dt;
      this.sig = this.pos[0] / H; this.airTop = Math.max(this.airTop, this.pos[1]);
      // havada dönüş için yön tuşuna yeniden bas; kalkıştan kalan basış dönüş saymaz
      if (Math.abs(inp.steer) < 0.15) this.freeSpin = true;
      const om = this.freeSpin ? -this.lean * 5.2 : 0; this.spin += om * dt; this.turn = om * 0.4;
      const co = Math.cos(om * dt), si = Math.sin(om * dt), s = cross(this.n, this.d);
      this.d = norm([0, 1, 2].map(k => this.d[k] * co + s[k] * si));
      // havada tahta yavaşça yatay düzleme döner
      const n = this.n, k = Math.min(1, dt * 1.6); n[0] += (0 - n[0]) * k; n[1] += (1 - n[1]) * k; n[2] += (0.35 - n[2]) * k; norm(n);
      sub(this.d, n, dot(this.d, n)); norm(this.d);
      this.speed = len([v[0] + this.Vp, v[1], v[2]]); this.r = [v[0] + this.Vp, v[1], v[2]];
      if (this.airT > 0.06 && W.inside(this.T, this.pos[2] / H, this.pos[1] / H, this.sig)) this.land();
      else if (this.airT > 9) this.wipe('Boşluğa düştün');
    }
    land() {
      const near = W.nearest(this.T, this.pos[2] / this.H, this.pos[1] / this.H, this.sig), c = Math.sqrt(G * this.H);
      if (near.u > W.TIP + 4) {
        if (this.sig < -0.2 && near.u < W.CREST) return this.wipe('Dudakla birlikte düştün');
        return this.finish('Dalganın arkasına çıktın');
      }
      this.u = clamp(near.u, 1, W.TIP - 3); this.state = 'ride'; this.frame();
      const hit = -dot(this.v, this.n) / c, lost = Math.max(0, hit - 0.75) * 0.9 * (1 - 0.4 * this.tuck);
      sub(this.v, this.n, dot(this.v, this.n));
      // tahta gidişe ters indiyse
      const r = [this.v[0] + this.Vp, this.v[1], this.v[2]]; sub(r, this.n, dot(r, this.n)); norm(r);
      const d = this.d.slice(); sub(d, this.n, dot(d, this.n)); norm(d);
      const off = 1 - dot(r, d);
      this.balance -= lost + Math.max(0, off - 0.5) * 0.6;
      this.d = norm([0, 1, 2].map(k => mix(r[k], d[k], 0.1))); this.landT = this.time;
      this.emit('land', { hit });
      if (this.balance <= 0) return this.wipe(off > 0.9 ? 'Dönüş tamamlanmadı' : 'İniş çok sertti');
      if (this.airT > 0.55) {
        this.stats.airs++; const turns = Math.round(Math.abs(this.spin) / Math.PI) * 180;
        this.trick(turns >= 180 ? turns + ' hava' : 'Hava', 350 * this.airT * (1 + turns / 180));
      }
    }

    trick(name, pts) {
      const got = Math.round(pts * this.combo * Math.sqrt(this.H / 10) / 10) * 10;
      this.score += got; this.combo = Math.min(12, this.combo + 1); this.comboT = 6;
      this.emit('trick', { name, pts: got, combo: this.combo });
    }

    judge(dt, c, vp) {
      const { H, stats: S } = this, y = this.pos[1] / H, z = this.pos[2] / H, sig = this.sig, ph = this.T.ph(sig);
      this.ground = Math.hypot(this.v[0] + vp, this.v[1], this.v[2] + c * 0.95); const kmh = this.ground * 3.6; S.top = Math.max(S.top, kmh); S.maxH = Math.max(S.maxH, H); S.dist += Math.max(0, this.v[0] + vp) * dt;
      this.score += dt * (this.speed * 0.6 + H * 0.5) * (this.barrel ? 0 : 1);
      if (this.comboT > 0 && !this.barrel) { this.comboT -= dt; if (this.comboT <= 0) this.combo = 1; }
      // dudağın konumu
      sample(this.T, W.TIP, sig, t1);
      const tipZ = t1[0], tipY = t1[1]; this.tip = [tipZ, tipY]; this.age = ph.a; this.depth = -sig / ph.Lb;
      const bz = z + this.n[2] * 1.0 / H, by = y + this.n[1] * 1.0 / H;
      if (ph.a > 0.45 && ph.col < 0.5 && this.state === 'ride') {
        const dz = bz - tipZ, dy = by - tipY;
        if (Math.hypot(dz * 1.3, dy) < 0.045 + 0.5 / H && ph.a < 0.98) return this.wipe('Dudak kafana indi');
        if (ph.a >= 0.9 && z > tipZ - 0.03 && z < tipZ + 0.3) return this.wipe('Dudak kafana indi');
      }
      if (ph.col > 0.2) return this.wipe('Köpük topu yakaladı');
      // tüp
      const inside = ph.a > 0.33 && z < tipZ - 0.02 && y < 0.93 && this.u < 160 && this.state === 'ride';
      if (inside) {
        if (!this.barrel) { this.barrel = true; this.barrelT = 0; this.emit('tubeIn'); }
        this.barrelOut = 0; this.barrelT += dt; S.tubeTotal += dt; S.tube = Math.max(S.tube, this.barrelT);
        this.comboT = 6; this.score += dt * 260 * this.combo * Math.sqrt(H / 10) * (0.6 + this.depth);
      } else if (this.barrel) {
        this.barrelOut += dt;
        if (this.barrelOut > 0.35) {
          this.barrel = false;
          if (this.barrelT > 0.8) { S.tubes++; this.trick('Tüp ' + this.barrelT.toFixed(1).replace('.', ',') + ' sn', 420 * this.barrelT + 200); this.emit('tubeOut', { t: this.barrelT }); }
        }
      }
      // dönüş hareketleri
      if (this.state === 'ride') {
        const climb = dot(this.v, this.up) / c, ts = Math.sqrt(H / 10);
        if (climb > 0.22 && y > 0.6) this.lastUp = this.time;
        if (climb < -0.2 && y > 0.45 && this.time - this.lastUp < 1.3 * ts) { this.lastUp = -9; S.snaps++; this.trick(y > 0.75 ? 'Dudak vuruşu' : 'Sert dönüş', y > 0.75 ? 420 : 220); this.emit('snap'); }
        if (climb < -0.35 && y < 0.35) this.lastDown = this.time;
        if (climb > 0.22 && y < 0.5 && this.time - this.lastDown < 2 * ts) { this.lastDown = -9; this.trick('Dip dönüşü', 150); }
        if (sig > this.p.shoulder * 1.75) return this.finish('Omuzdan çıktın');
      }
      if (!this.p.endless && this.time > this.p.length) return this.finish('Kanala ulaştın', true);
    }

    wipe(why) { this.state = 'wipe'; this.why = why; this.afterT = 0; this.tumble = this.v.slice(); this.fromAir = this.airT > 0 && this.v[1] < -6; this.emit('wipe', { why }); }
    finish(why, full) {
      this.state = 'out'; this.why = why; this.afterT = 0; const bonus = Math.round(this.score * (full ? 0.5 : 0.2) / 10) * 10; this.bonus = bonus; this.score += bonus;
      this.emit('out', { why, bonus });
    }
    after(dt) {
      this.afterT += dt; this.time += dt; const c = Math.sqrt(G * this.H); this.Vp = this.vp(); this.flow += c * dt * 0.75;
      this.peel += this.Vp * dt;
      if (this.state === 'wipe') {
        const v = this.v, k = Math.exp(-dt * 0.9);
        v[0] = v[0] * k - (1 - k) * this.Vp * 0.5; v[2] = v[2] * k + (1 - k) * c * 0.15; v[1] -= G * dt;
        for (let i = 0; i < 3; i++) this.pos[i] += v[i] * dt;
        this.sig = this.pos[0] / this.H;
        if (W.inside(this.T, this.pos[2] / this.H, this.pos[1] / this.H, this.sig)) {
          const near = W.nearest(this.T, this.pos[2] / this.H, this.pos[1] / this.H, this.sig); sample(this.T, near.u, this.sig, t0);
          this.pos[1] = t0[1] * this.H; this.pos[2] = t0[0] * this.H; const n = [t0[4], t0[5], t0[6]], vn = dot(v, n); if (vn < 0) sub(v, n, vn * 1.3);
        }
      } else {
        // arkada süzülerek yavaşla
        const v = this.v, k = Math.exp(-dt * 0.7); v[0] = (v[0] + this.Vp) * k - this.Vp * 0.55 * (1 - k) - this.Vp * k; v[2] *= k;
        this.pos[0] += v[0] * dt * 0.6; this.pos[2] += v[2] * dt * 0.4 - (this.pos[2] < 0 ? dt * 4 : 0); this.sig = this.pos[0] / this.H;
        const near = W.nearest(this.T, this.pos[2] / this.H, this.pos[1] / this.H, this.sig); sample(this.T, near.u, this.sig, t0);
        v[1] -= G * dt; this.pos[1] += v[1] * dt; const gy = t0[1] * this.H; if (this.pos[1] < gy) { this.pos[1] = gy; v[1] = 0; this.n = norm([t0[4], Math.abs(t0[5]) + 0.2, t0[6]]); }
        sub(this.d, this.n, dot(this.d, this.n)); norm(this.d); this.speed *= k; this.ground = this.speed;
      }
    }
  }

  /* Otomatik sörfçü: menü arkasında sürer, testlerde dalganın sürülebilirliğini kanıtlar */
  function bot(R, out, want) {
    const c = Math.sqrt(G * R.H), y = R.pos[1] / R.H, Lb = R.T.ph(0).Lb;
    const goal = want == null ? -0.55 * Lb : want;
    if (y > 0.3 && R.time > 2 * Math.sqrt(R.H / 10)) R.set = true;           // ilk dip dönüşü bitti
    const early = !R.set;
    let yT = R.sig > goal + 0.9 ? 0.3 : 0.23 + clamp((goal - R.sig) * 0.35, 0, 0.2);
    if (R.sig > goal + 1.6) yT = 0.6 + 0.22 * Math.sin(R.time * 1.5);
    const climb = (R.v[0] * R.up[0] + R.v[1] * R.up[1] + R.v[2] * R.up[2]) / c;
    let s = -((yT - y) * 3.2 - climb * 2.6);
    if (early) s = y < 0.2 ? -1 : y < 0.27 ? -0.5 : 0;
    out.steer = clamp(s, -1, 1); if (!early && Math.abs(out.steer) < 0.09) out.steer = 0.09 * Math.sign(s);
    out.tuck = R.sig < goal; out.stall = R.sig > goal + 0.35 && R.v[0] > 0 && !early;
    return out;
  }

  /* Dalgalar. sun: güneş yönü (x tepe boyunca, y yukarı, z kıyıya) */
  const base = { belly: 0.1, width: 1, throwW: 0.78, thick: 0.085, tube: 1.3, shoulder: 5, vp: 0.92, surge: 0.12, sink: 0.08, lift: 0.7, climb: 0.6, pump: 0.95, section: 0.34, length: 80, chop: 0.12 };
  const SPOTS = {
    resif: Object.assign({}, base, { id: 'resif', name: 'Teahupo’o', H: 8, belly: 0.17, throwW: 0.95, thick: 0.12, tube: 1.7, vp: 0.9, section: 0.44, sun: [0.42, 0.62, -0.66], chop: 0.05 }),
    derin: Object.assign({}, base, { id: 'derin', name: 'Jaws', H: 18, sun: [0.55, 0.3, -0.78], vp: 0.93, chop: 0.12 }),
    kanyon: Object.assign({}, base, { id: 'kanyon', name: 'Nazaré', H: 30, belly: 0.06, throwW: 0.7, thick: 0.1, vp: 0.95, surge: 0.15, section: 0.42, sun: [0.8, 0.13, -0.58], chop: 0.2, length: 95 }),
    sinirsiz: Object.assign({}, base, { id: 'sinirsiz', name: 'Sınırsız', H: 12, endless: true, vp: 0.92, surge: 0.15, sun: [0.66, 0.2, -0.72], chop: 0.16 })
  };
  const api = { Ride, bot, SPOTS, G, vec: { dot, cross, len, norm, sub } };
  if (typeof module !== 'undefined') module.exports = api; else root.Surf = api;
})(typeof window !== 'undefined' ? window : globalThis);
