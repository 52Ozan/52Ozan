/* Tümü sentezlenen ses: uğultu, rüzgâr, tahta hışırtısı, tüp yankısı, çarpma */
const Sound = (() => {
  let C, M, lp, n = {}, on = true;
  const loop = (buf, type, f, q) => { const s = C.createBufferSource(); s.buffer = buf; s.loop = true; const b = C.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q || .7; const g = C.createGain(); g.gain.value = 0; s.connect(b); b.connect(g); g.connect(lp); s.start(0, Math.random() * 3); return { b, g }; };
  function start() {
    if (C) { C.resume && C.resume(); return; }
    const A = window.AudioContext || window.webkitAudioContext; if (!A) return; C = new A();
    M = C.createGain(); M.gain.value = on ? .85 : 0; const co = C.createDynamicsCompressor(); lp = C.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 18000; lp.connect(co); co.connect(M); M.connect(C.destination);
    const len = C.sampleRate * 5, w = C.createBuffer(1, len, C.sampleRate), b = C.createBuffer(1, len, C.sampleRate), wd = w.getChannelData(0), bd = b.getChannelData(0); let l = 0;
    for (let i = 0; i < len; i++) { wd[i] = Math.random() * 2 - 1; l = (l + .02 * wd[i]) / 1.02; bd[i] = l * 3.5; }
    for (let i = 0; i < 4000; i++) { const t = i / 4000; bd[i] = bd[i] * t + bd[len - 4000 + i] * (1 - t); }
    n.roar = loop(b, 'lowpass', 160); n.mid = loop(b, 'bandpass', 420, .5); n.hiss = loop(w, 'bandpass', 2600, .4); n.wind = loop(w, 'bandpass', 600, 1.2); n.board = loop(w, 'bandpass', 1500, .8); n.tube = loop(b, 'bandpass', 210, 3);
    n.w = w; n.bn = b;
  }
  const set = (p, v, t) => p.setTargetAtTime(v, C.currentTime, t || .12);
  function update(o) {
    if (!C) return; const sz = Math.min(1.6, Math.sqrt(o.H / 18));
    set(n.roar.g.gain, (.35 + .75 * o.near) * sz); set(n.roar.b.frequency, 90 + 130 * o.near); set(n.mid.g.gain, .5 * o.near * sz); set(n.hiss.g.gain, .012 + .075 * o.near);
    set(n.wind.g.gain, .02 + .16 * o.speed * o.speed); set(n.wind.b.frequency, 350 + 700 * o.speed); set(n.board.g.gain, o.ride * (.02 + .22 * o.carve)); set(n.board.b.frequency, 1100 + 1500 * o.carve);
    set(n.tube.g.gain, 1.7 * o.tube); set(lp.frequency, o.under > .3 ? 230 : o.tube > .5 ? 5200 : 18000, .08);
  }
  function hit(f, v, d, type) { if (!C) return; const s = C.createBufferSource(); s.buffer = type === 'w' ? n.w : n.bn; const b = C.createBiquadFilter(); b.type = type === 'w' ? 'bandpass' : 'lowpass'; b.frequency.setValueAtTime(f * 2.4, C.currentTime); b.frequency.exponentialRampToValueAtTime(f, C.currentTime + d * .6); const g = C.createGain(); g.gain.setValueAtTime(0, C.currentTime); g.gain.linearRampToValueAtTime(v, C.currentTime + d * .06); g.gain.exponentialRampToValueAtTime(.001, C.currentTime + d); s.connect(b); b.connect(g); g.connect(lp); s.start(0, Math.random() * 3, d + .1); }
  function tone(k) { if (!C) return; [392, 587.3, 784].forEach((f, i) => { const o = C.createOscillator(), g = C.createGain(); o.type = 'sine'; o.frequency.value = f * Math.pow(2, Math.min(k, 11) / 12); const t = C.currentTime + i * .055; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(.055, t + .012); g.gain.exponentialRampToValueAtTime(.0005, t + .5); o.connect(g); g.connect(M); o.start(t); o.stop(t + .55); }); }
  function toggle() { on = !on; if (C) set(M.gain, on ? .85 : 0, .03); return on; }
  function pause(p) { if (C) p ? C.suspend() : C.resume(); }
  return { start, update, hit, tone, toggle, pause };
})();
