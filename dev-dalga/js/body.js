/* Sörfçü, tahta ve jet ski: işaretli uzaklık alanlarından tek parça ağ üretilir, iskeletle bükülür. */
const Body = (() => {
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * 0.25; };
  // iki yarıçaplı kapsül
  function cone(p, a, b, r1, r2, fl) {
    const bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], px = p[0] - a[0], py = p[1] - a[1], pz = (p[2] - a[2]) * (fl || 1);
    const t = Math.min(1, Math.max(0, (px * bx + py * by + pz * bz) / (bx * bx + by * by + bz * bz + 1e-9)));
    return Math.hypot(px - bx * t, py - by * t, pz - bz * t) - (r1 + (r2 - r1) * t);
  }
  const ell = (p, c, r) => { const x = (p[0] - c[0]) / r[0], y = (p[1] - c[1]) / r[1], z = (p[2] - c[2]) / r[2], k = Math.hypot(x, y, z); return (k - 1) * Math.min(r[0], r[1], r[2]); };

  /* yüzey ağları (surface nets) */
  function mesh(f, lo, hi, h) {
    const n = [0, 1, 2].map(i => Math.ceil((hi[i] - lo[i]) / h) + 1), N = n[0] * n[1] * n[2], F = new Float32Array(N), id = new Int32Array(N).fill(-1), pos = [], idx = [];
    const at = (x, y, z) => x + n[0] * (y + n[1] * z), p = [0, 0, 0];
    for (let z = 0; z < n[2]; z++) for (let y = 0; y < n[1]; y++) for (let x = 0; x < n[0]; x++) { p[0] = lo[0] + x * h; p[1] = lo[1] + y * h; p[2] = lo[2] + z * h; F[at(x, y, z)] = f(p); }
    const E = []; for (let a = 0; a < 8; a++) for (let b = 0; b < 3; b++) if (!(a >> b & 1)) E.push([a, a | 1 << b]);
    for (let z = 0; z < n[2] - 1; z++) for (let y = 0; y < n[1] - 1; y++) for (let x = 0; x < n[0] - 1; x++) {
      const v = []; let m = 0; for (let c = 0; c < 8; c++) { v[c] = F[at(x + (c & 1), y + (c >> 1 & 1), z + (c >> 2))]; if (v[c] < 0) m |= 1 << c; }
      if (!m || m === 255) continue;
      let sx = 0, sy = 0, sz = 0, k = 0;
      for (const [a, b] of E) if ((v[a] < 0) !== (v[b] < 0)) { const t = v[a] / (v[a] - v[b]); sx += (a & 1) + ((b & 1) - (a & 1)) * t; sy += (a >> 1 & 1) + ((b >> 1 & 1) - (a >> 1 & 1)) * t; sz += (a >> 2) + ((b >> 2) - (a >> 2)) * t; k++; }
      id[at(x, y, z)] = pos.length / 3; pos.push(lo[0] + (x + sx / k) * h, lo[1] + (y + sy / k) * h, lo[2] + (z + sz / k) * h);
    }
    const S = [1, n[0], n[0] * n[1]];
    for (let z = 1; z < n[2] - 1; z++) for (let y = 1; y < n[1] - 1; y++) for (let x = 1; x < n[0] - 1; x++) {
      const o = at(x, y, z), s = F[o] < 0;
      for (let a = 0; a < 3; a++) {
        if (s === F[o + S[a]] < 0) continue; const u = S[(a + 1) % 3], v = S[(a + 2) % 3], q = [id[o], id[o - u], id[o - u - v], id[o - v]];
        if (q.some(i => i < 0)) continue; if (s) idx.push(q[0], q[1], q[2], q[0], q[2], q[3]); else idx.push(q[0], q[2], q[1], q[0], q[3], q[2]);
      }
    }
    const nor = [], e = h * 0.6;
    for (let i = 0; i < pos.length; i += 3) {
      const g = [0, 1, 2].map(a => { const q = [pos[i], pos[i + 1], pos[i + 2]]; q[a] += e; const b = f(q); q[a] -= 2 * e; return b - f(q); }), l = Math.hypot(...g) || 1; nor.push(g[0] / l, g[1] / l, g[2] / l);
    }
    const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); G.setIndex(idx); return G;
  }

  // dinlenme duruşu: T
  const REST = [
    [[0, .95, 0], [0, 1.14, 0]], [[0, 1.14, 0], [0, 1.48, 0]], [[0, 1.48, 0], [0, 1.78, 0]],
    [[.19, 1.43, 0], [.47, 1.43, 0]], [[-.19, 1.43, 0], [-.47, 1.43, 0]], [[.47, 1.43, 0], [.73, 1.43, 0]], [[-.47, 1.43, 0], [-.73, 1.43, 0]],
    [[.73, 1.43, 0], [.9, 1.43, 0]], [[-.73, 1.43, 0], [-.9, 1.43, 0]],
    [[.1, .92, 0], [.15, .49, .0]], [[-.1, .92, 0], [-.15, .49, .0]], [[.15, .49, 0], [.18, .08, 0]], [[-.15, .49, 0], [-.18, .08, 0]],
    [[.18, .08, 0], [.19, .03, .17]], [[-.18, .08, 0], [-.19, .03, .17]]];
  const LEN = { thigh: .433, shin: .411, arm: .28, fore: .26 };

  function bodySDF(p) {
    const q = [Math.abs(p[0]), p[1], p[2]];
    let d = cone(p, [0, .96, -.005], [0, 1.13, 0], .118, .108, 1.12);
    d = smin(d, cone(p, [-.055, 1.2, 0], [.055, 1.2, 0], .118, .118, 1.08), .09);
    d = smin(d, cone(p, [-.085, 1.34, .0], [.085, 1.34, .0], .125, .125, 1.02), .08);
    d = smin(d, cone(q, [.06, 1.4, -.01], [.185, 1.425, -.005], .085, .068), .06);
    d = smin(d, cone(p, [0, 1.42, -.01], [0, 1.56, .005], .062, .054), .05);
    // baş
    let h = ell(p, [0, 1.69, -.005], [.078, .105, .098]); h = smin(h, ell(p, [0, 1.625, .025], [.058, .06, .066]), .04);
    h = smin(h, cone(p, [0, 1.675, .088], [0, 1.642, .108], .009, .014), .018); h = smin(h, ell(q, [.079, 1.665, -.005], [.012, .03, .02]), .012);
    d = smin(d, h, .03);
    // kollar
    d = smin(d, cone(q, [.19, 1.425, 0], [.30, 1.43, 0], .064, .055), .04); d = smin(d, cone(q, [.30, 1.43, 0], [.47, 1.43, 0], .055, .042), .02);
    d = smin(d, cone(q, [.47, 1.43, 0], [.56, 1.43, .0], .042, .044), .02); d = smin(d, cone(q, [.56, 1.43, 0], [.74, 1.43, 0], .044, .028), .02);
    d = smin(d, ell(q, [.80, 1.43, .002], [.062, .017, .044]), .025);
    for (let i = 0; i < 4; i++) d = smin(d, cone(q, [.835, 1.43, -.03 + i * .021], [.905 - Math.abs(i - 1.6) * .012, 1.424, -.036 + i * .025], .0105, .0085), .008);
    d = smin(d, cone(q, [.775, 1.426, .035], [.835, 1.415, .07], .013, .0095), .012);
    // bacaklar
    d = smin(d, cone(q, [.085, .93, -.012], [.118, .76, 0], .098, .087), .045); d = smin(d, cone(q, [.118, .76, 0], [.15, .5, .004], .087, .056), .03);
    d = smin(d, cone(q, [.15, .5, 0], [.162, .36, -.014], .055, .06), .03); d = smin(d, cone(q, [.162, .36, -.014], [.18, .1, 0], .058, .036), .03);
    d = smin(d, cone(q, [.18, .055, -.03], [.187, .038, .10], .04, .034), .03); d = smin(d, cone(q, [.187, .034, .09], [.192, .026, .175], .036, .022), .02);
    return d;
  }

  function surfer(h) {
    const g = mesh(bodySDF, [-.96, -.03, -.17], [.96, 1.83, .24], h), P = g.attributes.position, n = P.count, J = new Float32Array(n * 4), Wt = new Float32Array(n * 4);
    const rad = [.13, .14, .1, .06, .06, .045, .045, .03, .03, .09, .09, .055, .055, .04, .04];
    for (let i = 0; i < n; i++) {
      const p = [P.getX(i), P.getY(i), P.getZ(i)], w = REST.map(([a, b], k) => { if (k > 2 && (a[0] > 0) !== (p[0] > 0)) return [0, k]; const d = Math.max(0, cone(p, a, b, 0, 0)) / rad[k]; return [Math.exp(-d * d * 1.1 - d * 2.2), k]; });
      w.sort((a, b) => b[0] - a[0]); const s = w[0][0] + w[1][0] + w[2][0] + w[3][0];
      for (let k = 0; k < 4; k++) { J[i * 4 + k] = w[k][1]; Wt[i * 4 + k] = w[k][0] / s; }
    }
    g.setAttribute('aJ', new THREE.BufferAttribute(J, 4)); g.setAttribute('aW', new THREE.BufferAttribute(Wt, 4)); return g;
  }

  const basis = (o, dir, pole) => { const y = dir.clone().normalize(), z = pole.clone().addScaledVector(y, -pole.dot(y)).normalize(), x = V().crossVectors(y, z); return new THREE.Matrix4().makeBasis(x, y, z).setPosition(o); };
  const INV = REST.map(([a, b], k) => { const A = V(...a), B = V(...b); return basis(A, B.sub(A), k > 12 ? V(0, 1, 0) : V(0, 0, 1)).invert(); });
  function ik(a, t, l1, l2, pole) {
    const d = t.clone().sub(a); let L = d.length(); const mx = (l1 + l2) * .995; if (L > mx) { d.multiplyScalar(mx / L); t = a.clone().add(d); L = mx; } if (L < .12) L = .12;
    d.normalize(); const c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), s = Math.sqrt(Math.max(0, 1 - c * c)), p = pole.clone().addScaledVector(d, -pole.dot(d)).normalize();
    return { m: a.clone().addScaledVector(d, l1 * c).addScaledVector(p, l1 * s), e: t };
  }

  /* s: {O,F,U,R} tahta güvertesi; crouch, lean, drag (dalgaya değen el), t, flail, sit */
  function pose(s, out) {
    const { O, F, U, R } = s, A = s.A || U, cr = s.crouch, ln = s.lean, t = s.t, fl = s.flail || 0, sit = s.sit;
    const add = (o, ...a) => { const v = o.clone(); for (let i = 0; i < a.length; i += 2) v.addScaledVector(a[i], a[i + 1]); return v; };
    const Z = V(0, 0, 0), wob = k => Math.sin(t * k + k * 3) * (.03 + .1 * (s.shake || 0));
    let fc = add(Z, R, -.75, F, .62).normalize(), hipH = .84 - .36 * cr;
    let aR = add(O, F, .33, U, .10), aL = add(O, F, -.42, U, .10);
    let pel = add(O, F, -.05 + wob(1.3) * .4, U, hipH * .45, A, hipH * .55, R, ln * .2 + .11 * cr + wob(1.7) * .4);
    let tor = add(Z, A, 1 - .35 * cr, fc, .3 + .62 * cr, F, .16, R, ln * .34).normalize();
    if (sit) { fc = F.clone(); aR = add(O, R, .3, U, .02, F, .25); aL = add(O, R, -.3, U, .02, F, .25); pel = add(O, U, .55, F, -.2); tor = add(Z, U, .9, F, .38).normalize(); }
    if (fl) { fc.applyAxisAngle(U, Math.sin(t * 2) * fl); tor.addScaledVector(R, Math.sin(t * 5.1) * .5 * fl).addScaledVector(fc, Math.cos(t * 4.3) * .5 * fl).normalize(); aR = add(pel, U, -.7 + .3 * Math.sin(t * 7), F, .3 * Math.sin(t * 6), R, .35); aL = add(pel, U, -.7 + .3 * Math.cos(t * 6.3), F, -.3 * Math.cos(t * 5), R, -.35); }
    const f2 = fc.clone().addScaledVector(tor, -fc.dot(tor)).normalize(), left = V().crossVectors(tor, f2), pl = V().crossVectors(add(Z, U, 1, tor, .4).normalize(), fc).normalize();
    const sp = add(pel, tor, .19), nk = add(pel, tor, .53), chL = add(pel, tor, .48, left, .19), chR = add(pel, tor, .48, left, -.19);
    const look = (sit ? F.clone() : add(Z, F, 1, fc, .15 + .2 * ln, U, .04)).normalize(), hd = add(Z, tor, .55, A, .75).normalize();
    const hpL = add(pel, pl, .1, U, -.03), hpR = add(pel, pl, -.1, U, -.03);
    const kp = sit ? add(Z, F, 1, U, .8) : null, lL = ik(hpL, aL, LEN.thigh, LEN.shin, kp || add(Z, fc, 1, F, -.25, U, .3)), lR = ik(hpR, aR, LEN.thigh, LEN.shin, kp || add(Z, fc, .8, F, .55, U, .3));
    const dr = s.drag || 0;
    let hR = add(chR, F, .40, U, .06 + wob(2.1) + .14 * Math.abs(ln), fc, .20, R, .1 * ln), hL = add(chL, F, -.34, U, .16 + wob(2.6) + .18 * Math.max(0, ln), fc, .12, R, .22 - .1 * ln);
    if (sit) { hR = add(chR, F, .42, U, -.22, R, -.02); hL = add(chL, F, .42, U, -.22, R, .02); }
    if (dr) hL.lerp(add(chL, R, -.46, U, -.16, F, -.12), dr);
    if (s.grab) hR.lerp(add(O, F, .25, R, .22, U, .05), s.grab);
    if (fl) { hR = add(chR, F, .4 * Math.sin(t * 8), U, .4 * Math.cos(t * 7), R, .2); hL = add(chL, F, -.4 * Math.cos(t * 7.4), U, .4 * Math.sin(t * 9), R, -.2); }
    const eD = add(Z, U, -.8, fc, -.5), eL = ik(chL, hL, LEN.arm, LEN.fore, eD), eR = ik(chR, hR, LEN.arm, LEN.fore, eD);
    const S = (i, a, b, pole) => out[i].multiplyMatrices(basis(a, b.clone().sub(a), pole), INV[i]);
    S(0, pel, sp, add(Z, fc, 1)); S(1, sp, nk, f2); S(2, nk, add(nk, hd, .3), look);
    [[3, 5, 7, chL, eL], [4, 6, 8, chR, eR]].forEach(([a, b, c, sh, e]) => { const fo = e.e.clone().sub(e.m), ua = sh.clone().sub(e.m); S(a, sh, e.m, fo); S(b, e.m, e.e, ua); S(c, e.e, e.e.clone().add(fo.clone().normalize()), ua); });
    const tl = sit ? F : add(Z, fc, 1, F, -.35), tr = sit ? F : add(Z, fc, 1, F, .35);
    [[9, 11, 13, hpL, lL, tl], [10, 12, 14, hpR, lR, tr]].forEach(([a, b, c, hp, k, to]) => { const sh = k.e.clone().sub(k.m).negate(), th = hp.clone().sub(k.m).negate(); S(a, hp, k.m, sh); S(b, k.m, k.e, th); S(c, k.e, add(k.e, to, .17, U, -.05), U); });
    return nk.addScaledVector(hd, .2);
  }

  function board() {
    const NX = 60, NA = 20, pos = [], idx = [], L = 1.42;
    for (let i = 0; i <= NX; i++) {
      const q = -1 + 2 * i / NX, x = q * L, sh = q > 0 ? Math.pow(1 - Math.pow(q, 1.9), .72) : Math.pow(Math.max(0, 1 - Math.pow(-q, 3.4)), .5) * (1 - .22 * q * q);
      const w = .262 * sh + .002, th = .034 * Math.pow(Math.max(0, 1 - Math.pow(Math.abs(q), 4)), .5) + .004, ro = q > 0 ? .19 * Math.pow(q, 2.6) : .07 * q * q;
      for (let j = 0; j <= NA; j++) { const a = j / NA * Math.PI * 2, c = Math.cos(a), s = Math.sin(a); pos.push(x, ro + Math.sign(s) * Math.pow(Math.abs(s), .75) * th, Math.sign(c) * Math.pow(Math.abs(c), .7) * w); }
    }
    for (let i = 0; i < NX; i++) for (let j = 0; j < NA; j++) { const a = i * (NA + 1) + j, b = a + NA + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); }
    const fin = (x, z, h, tilt) => { const o = pos.length / 3; for (const [u, v] of [[.1, 0], [.03, -.5], [-.07, -1], [-.10, -.92], [-.05, -.45], [-.05, 0]]) pos.push(x + u * h / .13, -.02 + v * h, z - v * tilt); for (let k = 1; k < 5; k++) idx.push(o, o + k, o + k + 1); };
    fin(-1.16, 0, .15, 0); fin(-.98, .15, .12, .02); fin(-.98, -.15, .12, -.02);
    // ayak bantları
    for (const x of [.34, -.42]) { const o = pos.length / 3, K = 10; for (let k = 0; k <= K; k++) { const a = Math.PI * k / K; for (const e of [-.03, .03]) pos.push(x + e, .03 + .085 * Math.sin(a), Math.cos(a) * .11); } for (let k = 0; k < K; k++) { const a = o + k * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  function ski(h) {
    const f = p => {
      const q = [p[0], p[1], Math.abs(p[2])];
      let d = cone(q, [-1.35, .28, .22], [.6, .26, .22], .28, .27); d = smin(d, cone(p, [.5, .3, 0], [1.6, .5, 0], .42, .1), .2); d = Math.max(d, -(p[1] - .05));
      d = smin(d, cone(p, [-1.2, .62, 0], [.15, .66, 0], .17, .16), .1); d = smin(d, cone(p, [.35, .62, 0], [.95, .55, 0], .26, .12), .12);
      d = smin(d, cone(p, [.3, .7, 0], [.18, .98, 0], .11, .07), .06); return Math.min(d, cone(q, [.16, 1.0, 0], [.08, 1.0, .36], .022, .025));
    }; return mesh(f, [-1.75, -.02, -.62], [1.8, 1.2, .62], h);
  }
  return { surfer, board, ski, pose, V };
})();
