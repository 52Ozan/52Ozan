/* Oyun türleri: serbest keşif, köprüaltı yarışı, hayalet donanma */
(() => {
  const B = BGZ, T = THREE, { sat } = B;
  const save = B.save = (() => { let d = { found: {}, best: 0, fleet: 0 }; try { d = Object.assign(d, JSON.parse(localStorage.getItem('bogaz-ejderhasi') || '{}')); } catch (e) { } return { d, put(k, v) { d[k] = v; try { localStorage.setItem('bogaz-ejderhasi', JSON.stringify(d)); } catch (e) { } } }; })();
  B.MODES = {
    serbest: { ad: 'Serbest uçuş', tx: '24 simge yapıyı keşfet, kulelere kon, suyu yalayarak uç.' },
    yaris: { ad: 'Köprüaltı yarışı', tx: 'Kız Kulesi’nden Kanlıca’ya, iki köprünün altından zamana karşı.' },
    donanma: { ad: 'Hayalet donanma', tx: 'Karadeniz’den inen sekiz lanetli kalyonu şehre varmadan yak.' }
  };
  const fmt = B.fmt = s => `${Math.floor(s / 60)}:${(s % 60).toFixed(1).padStart(4, '0').replace('.', ',')}`;
  const base = class { constructor(g) { this.g = g; this.t = 0; } start() { } update() { } end() { } info() { return ''; } target() { return null; } };
  const M = B.Modes = {};
  M.serbest = class extends base {
    start() { this.g.fl.reset(-4300, 150, 10750, -.98); this.g.ui.toast('Boğaz senin', 'Kız Kulesi sol önünde. Simge yapılara yaklaştıkça hikâyeleri açılır.'); }
    info() { const n = Object.keys(save.d.found).length; return `<b>${n} / ${B.PLACES.length}</b>keşfedilen yer`; }
  };
  M.yaris = class extends base {
    start() {
      const g = this.g, r = g.ships.R.kanal, S = []; let s0 = 0, best = 1e9; for (let s = 0; s < r.L; s += 40) { const [x, z] = g.ships.at(r, s), d = Math.hypot(x + 3750, z - 9500); if (d < best) { best = d; s0 = s; } } let s1 = 0; best = 1e9; for (let s = 0; s < r.L; s += 40) { const [x, z] = g.ships.at(r, s), d = Math.hypot(x - 1500, z - 500); if (d < best) { best = d; s1 = s; } }
      const N = 16; for (let i = 0; i <= N; i++) { const s = s0 + (s1 - s0) * i / N, a = g.ships.at(r, s - 60), b = g.ships.at(r, s + 60), h = Math.atan2(b[1] - a[1], b[0] - a[0]), off = 130 * Math.sin(i * 2.1); S.push({ x: (a[0] + b[0]) / 2 - Math.sin(h) * off, z: (a[1] + b[1]) / 2 + Math.cos(h) * off, y: 42 + 34 * Math.sin(i * 1.7 + .5) }); }
      for (const b of g.land.bridges.slice(0, 2)) { let k = 0, bd = 1e9; const m = (b.t0 + b.t1) / 2, X = b.A[0] + m * Math.cos(b.a), Z = b.A[1] + m * Math.sin(b.a); S.forEach((p, i) => { const d = Math.hypot(p.x - X, p.z - Z); if (d < bd) { bd = d; k = i; } }); S[k] = { x: X, y: 32, z: Z, kopru: true }; }
      this.rings = S; const geo = new T.TorusGeometry(27, 1.0, 10, 64); const mk = (r, g2, b) => new T.ShaderMaterial({ uniforms: { uTime: B.U.uTime, uE: { value: 1 }, k: { value: new T.Vector3(r, g2, b) } }, vertexShader: 'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec3 p;uniform vec3 k;uniform float uTime,uE;void main(){float a=atan(p.y,p.x);gl_FragColor=vec4(k*uE*(1.2+.8*sin(a*9.-uTime*5.)),1.);}' }); this.mat = mk(1, .55, .16); this.mat2 = mk(.22, .30, .32);
      this.G = new T.Group(); S.forEach((p, i) => { const m = p.m = new T.Mesh(geo, this.mat2), a = S[Math.max(0, i - 1)], b = S[Math.min(S.length - 1, i + 1)]; m.position.set(p.x, p.y, p.z); p.n = new T.Vector3(b.x - a.x, 0, b.z - a.z).normalize(); m.lookAt(p.x + p.n.x, p.y, p.z + p.n.z); this.G.add(m); }); g.scene.add(this.G); this.i = 0; this.on = false; const p = S[0], n = p.n, back = 430; g.fl.reset(p.x - n.x * back, 62, p.z - n.z * back, Math.atan2(-n.x, -n.z)); this.prev = g.fl.pos.clone(); g.ui.toast('Halkalardan geç', 'Süre ilk halkada başlar. Dalışta hız kazan, düzlükte kanat çırp.');
    }
    update(dt) {
      const g = this.g, p = g.fl.pos, e = 7 / Math.pow(g.sky.exposure * 4, .8); this.mat.uniforms.uE.value = e; this.mat2.uniforms.uE.value = e; if (this.on) this.t += dt; this.rings.forEach((q, i) => { q.m.material = i === this.i ? this.mat : this.mat2; q.m.visible = i >= this.i && i < this.i + 5; }); const q = this.rings[this.i]; if (!q) return; const a = (this.prev.x - q.x) * q.n.x + (this.prev.z - q.z) * q.n.z, b = (p.x - q.x) * q.n.x + (p.z - q.z) * q.n.z;
      if (a < 0 && b >= 0) { const u = -a / (b - a || 1), x = B.lerp(this.prev.x, p.x, u) - q.x, y = B.lerp(this.prev.y, p.y, u) - q.y, z = B.lerp(this.prev.z, p.z, u) - q.z; if (Math.hypot(x, y, z) < 30) { this.on = true; this.i++; g.au.chime(this.i === this.rings.length); g.fl.s.en = Math.min(1, g.fl.s.en + .22); g.fl.s.v = Math.min(120, g.fl.s.v + 5); if (this.i === this.rings.length) { const best = save.d.best, rec = !best || this.t < best; if (rec) save.put('best', this.t); g.finish(rec ? 'Yeni rekor' : 'Parkur tamam', `Süren ${fmt(this.t)}. ${rec ? 'Bundan sonra geçilecek derece bu.' : 'En iyi derecen ' + fmt(best) + '.'}`); } } else g.ui.hint('Halkayı kaçırdın, geri dön'); }
      this.prev.copy(p);
    }
    info() { return `<b>${fmt(this.t)}</b>${Math.min(this.i, this.rings.length)} / ${this.rings.length} halka${save.d.best ? '<br>En iyi ' + fmt(save.d.best) : ''}`; }
    target() { const q = this.rings[this.i]; return q && { x: q.x, y: q.y, z: q.z }; }
    end() { this.g.scene.remove(this.G); }
  };
  M.donanma = class extends base {
    start() {
      const g = this.g, r = g.ships.R.kanal; this.sh = []; this.orbs = []; this.hp = 1; this.n0 = 8; for (let i = 0; i < 8; i++) { const o = g.ships.add('kalyon', 'kanal', 0, 17, ((i % 3) - 1) * 95, true); o.dir = -1; o.off -= 95; o.s = r.L * .43 + i * 210; o.heat = 0; o.cd = 2 + Math.random() * 3; this.sh.push(o); } this.goal = r.L * .165; const [x, z] = g.ships.at(r, r.L * .335), [x2, z2] = g.ships.at(r, r.L * .36); g.fl.reset(x, 120, z, Math.atan2(-(x2 - x), -(z2 - z))); g.ui.toast('Kalyonlar Karadeniz’den iniyor', 'Yaklaş ve ateş püskürt. Yeşil güllelerden kaçın; Kız Kulesi’ne tek gemi bile ulaşmasın.');
    }
    update(dt) {
      const g = this.g, p = g.fl.pos, fx = g.fx, m = g.mouthPos, md = g.mouthDir, R = Math.random; this.t += dt; if (this.done) return;
      for (const o of [...this.sh]) { const y = 9, dx = o.x - m.x, dy = y - m.y, dz = o.z - m.z, d = Math.hypot(dx, dy, dz); if (o.dead) { o.dead += dt; o.y = -Math.pow(o.dead * .42, 2); o.roll = Math.min(.5, o.dead * .05); o.sp = Math.max(0, o.sp - dt * 3); if (o.dead > 11) { g.ships.remove(o); this.sh.splice(this.sh.indexOf(o), 1); } continue; }
        if (g.fl.firing && d < 95 && (dx * md.x + dy * md.y + dz * md.z) / d > .90) { o.heat += dt * (d < 50 ? 1 : .6); if (R() < dt * 9) o.fires = (o.fires || []).concat({ f: fx.fire(o.x, 5, o.z, 3 + R() * 2.5, 22), dx: (R() - .5) * 34, y: 6 + R() * 14, dz: (R() - .5) * 6 }); if (o.heat > 1.5) { o.dead = .01; for (let i = 0; i < 26; i++) fx.emit(o.x + (R() - .5) * 30, 6 + R() * 16, o.z + (R() - .5) * 10, (R() - .5) * 16, 8 + R() * 14, (R() - .5) * 16, 3 + R() * 3, 1 + R(), 0, 1, 5); g.au.thud(1); g.fl.shake = .5; const left = this.sh.filter(e => !e.dead).length; g.ui.toast(left ? `Kalyon battı, ${left} kaldı` : 'Donanma küle döndü', ''); } } else o.heat = Math.max(0, o.heat - dt * .05);
        (o.fires || []).forEach(q => { q.f.x = o.x + Math.cos(o.a) * q.dx; q.f.z = o.z + Math.sin(o.a) * q.dx; q.f.y = q.y + o.y; });
        o.cd -= dt; const D = Math.hypot(o.x - p.x, o.z - p.z, p.y); if (o.cd < 0 && D < 520 && D > 40) { o.cd = 2.6 + R() * 2.4; const v = 105, tt = D / v, s = g.fl.s, ax = p.x + g.fl.f.x * s.v * tt + (R() - .5) * 26, ay = p.y + g.fl.f.y * s.v * tt + (R() - .5) * 16, az = p.z + g.fl.f.z * s.v * tt + (R() - .5) * 26, L = Math.hypot(ax - o.x, ay - 8, az - o.z); this.orbs.push({ x: o.x, y: 8, z: o.z, vx: (ax - o.x) / L * v, vy: (ay - 8) / L * v, vz: (az - o.z) / L * v, t: 6 }); }
        if (o.s < this.goal) { this.done = true; return g.finish('Kalyonlar geçti', `Sekiz gemiden ${8 - this.sh.filter(e => !e.dead).length} tanesini batırdın. Öndekileri önce yakmak işe yarar.`); } }
      for (const q of this.orbs) { q.t -= dt; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; fx.emit(q.x, q.y, q.z, 0, 0, 0, 1.7, .32, 5, 1, -1, 0); if (q.t > 0 && Math.hypot(q.x - p.x, q.y - p.y, q.z - p.z) < 5.2) { q.t = 0; this.hp -= .14; g.fl.shake = .9; g.au.thud(.8); g.ui.blood(); if (this.hp <= 0) { this.done = true; return g.finish('Ejderhan yaralandı', `${8 - this.sh.filter(e => !e.dead).length} kalyon batırdın. Alçaktan ve yandan yaklaş, hızını koru.`); } } if (q.y < 0) q.t = 0; } this.orbs = this.orbs.filter(q => q.t > 0);
      this.hp = Math.min(1, this.hp + dt * .006); if (!this.sh.some(o => !o.dead)) { this.done = true; const s = Math.round(4000 * this.hp + Math.max(0, 420 - this.t) * 20), rec = s > save.d.fleet; if (rec) save.put('fleet', s); setTimeout(() => g.mode === this && g.finish('Boğaz kurtuldu', `Sekiz kalyonu ${fmt(this.t)} içinde yaktın. Puanın ${s.toLocaleString('tr-TR')}${rec ? ', yeni en iyi.' : '.'}`), 2600); }
    }
    info() { const l = this.sh.filter(o => !o.dead), f = l.length ? Math.min(...l.map(o => o.s)) : 0; return `<b>${l.length} kalyon</b>${l.length ? `öndeki Kız Kulesi’ne ${((f - this.goal) / 1000).toFixed(1).replace('.', ',')} km` : 'hepsi battı'}`; }
    target() { let b = null, d = 1e9; const p = this.g.fl.pos; for (const o of this.sh) if (!o.dead) { const q = Math.hypot(o.x - p.x, o.z - p.z); if (q < d) { d = q; b = o; } } return b && { x: b.x, y: 10, z: b.z }; }
    end() { for (const o of [...this.sh]) this.g.ships.remove(o); }
  };
})();
