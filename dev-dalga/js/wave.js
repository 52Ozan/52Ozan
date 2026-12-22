/* Dalga geometrisi.
 *
 * Her şey dalganın kendi çerçevesinde ve dalga yüksekliğine (H) bölünmüş birimlerde:
 *   sigma : tepe hattı boyunca konum. 0 = dudağın atmaya başladığı yer,
 *           + = henüz kırılmamış omuz, - = tüp, sonra çöken köpük.
 *   z     : kıyıya doğru, y : yukarı.
 * Kesit tek bir kesintisiz eğridir:
 *   ön düzlük > çukur > yüz > dudağın altı > dudak ucu > dudağın üstü > tepe > arka
 * Eğri bir tabloya yazılır; aynı tabloyu hem fizik hem köşe gölgelendiricisi okur,
 * bu yüzden gördüğün dalga ile üstünde kaydığın dalga aynıdır.
 */
(function (root) {
  const NU = 240, NS = 448, SMIN = -8, SMAX = 10;
  const FACE0 = 40, FACE1 = 139, TIP = 170, CREST = 195;
  const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
  const mix = (a, b, t) => a + (b - a) * t;
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  /* Kesitin sigma'ya bağlı durumu */
  function phase(sig, p) {
    const Lb = p.vp * Math.SQRT2;            // dudağın düşerken kat ettiği yol: Vp * sqrt(2H/g) / H
    return {
      Lb,
      k: Math.pow(smooth(p.shoulder, -0.05, sig), 2.1),
      h: mix(0.3, 1, smooth(p.shoulder * 1.9, 0.5, sig)),
      a: clamp(-sig / Lb, 0, 1),
      col: smooth(Lb + p.tube, Lb + p.tube + 1.5, -sig)
    };
  }

  function profile(sig, p, Z, Y) {
    const { k, h, a, col, Lb } = phase(sig, p);
    const bz = p.belly, zT = 0.72 * p.width;                 // tüpün en derin noktası ve çukur
    const cz = 0.2 * k, cy = mix(h, 0.97, k);                // tepe
    const trough = -0.05 * k;
    // yüz
    for (let i = FACE0; i <= FACE1; i++) {
      const t = (i - FACE0) / (FACE1 - FACE0);
      const sz = 2.5 * (1 - t), sy = h * 0.5 * (1 - Math.cos(Math.PI * t));
      let qz, qy;
      if (t < 0.6) {
        const w = t / 0.6 * Math.PI / 2;
        qz = zT - (zT + bz) * Math.sin(w); qy = trough + (0.45 - trough) * (1 - Math.cos(w));
      } else {
        const w = (t - 0.6) / 0.4 * Math.PI / 2;
        qz = -bz + (0.2 + bz) * (1 - Math.cos(w)); qy = 0.45 + 0.52 * Math.sin(w);
      }
      Z[i] = mix(sz, qz, k); Y[i] = mix(sy, qy, k);
    }
    // ön düzlük
    const z0 = Z[FACE0], y0 = Y[FACE0];
    for (let i = 0; i < FACE0; i++) {
      const t = 1 - i / FACE0;
      Z[i] = z0 + 0.03 * t * FACE0 * 0.6 + 7 * t * t * t; Y[i] = y0 * (1 - smooth(0, 0.8, t));
    }
    // dudak: tepeden yatay atılan suyun balistik yolu
    const th0 = p.thick * smooth(0, 0.35, a);
    const lipZ = r => cz + p.throwW * r, lipY = r => cy - (cy + 0.03) * r * r;
    for (let i = FACE1 + 1; i <= TIP; i++) {
      const r = a * (i - FACE1) / (TIP - FACE1); Z[i] = lipZ(r); Y[i] = lipY(r);
    }
    for (let i = TIP + 1; i <= CREST; i++) {
      const f = (CREST - i) / (CREST - TIP), r = a * f;
      let nx = 2 * (cy + 0.03) * r, ny = p.throwW; const l = Math.hypot(nx, ny);
      const th = th0 * (1 - 0.82 * f * f);
      Z[i] = lipZ(r) + nx / l * th; Y[i] = lipY(r) + ny / l * th;
    }
    // arka
    const zc = Z[CREST], yc = Y[CREST];
    for (let i = CREST + 1; i < NU; i++) {
      const t = (i - CREST) / (NU - 1 - CREST), q = Math.pow(t, 1.5);
      Z[i] = zc - 4.6 * q; Y[i] = yc * (0.5 + 0.5 * Math.cos(Math.PI * Math.pow(q, 0.8)));
    }
    // çöküş: köpük yığını
    if (col > 0) {
      const far = smooth(0, 5, -sig - Lb - p.tube), top = mix(0.66, 0.34, far), toe = 1.5 + 0.3 * far;
      for (let i = 0; i < NU; i++) {
        let z, y;
        if (i < FACE0) { const t = 1 - i / FACE0; z = toe + 0.7 * t + 7 * t * t * t; y = 0; }
        else if (i <= FACE1) {
          const w = (i - FACE0) / (FACE1 - FACE0) * Math.PI / 2;
          z = toe - 0.95 * (1 - Math.cos(w)); y = top * Math.pow(Math.sin(w), 0.8);
        } else if (i <= CREST) {
          const t = (i - FACE1) / (CREST - FACE1); z = toe - 0.95 - 0.65 * t; y = top * (1 - 0.06 * t);
        } else {
          const t = Math.pow((i - CREST) / (NU - 1 - CREST), 1.5);
          z = toe - 1.6 - 4.4 * t; y = top * 0.94 * (0.5 + 0.5 * Math.cos(Math.PI * t));
        }
        Z[i] = mix(Z[i], z, col); Y[i] = mix(Y[i], y, col);
      }
    }
    // eklem yerlerindeki eğrilik sıçramalarını yumuşat (dudak ucu keskin kalsın)
    for (let n = 0; n < 6; n++) {
      let pz = Z[0], py = Y[0];
      for (let i = 1; i < NU - 1; i++) {
        const oz = Z[i], oy = Y[i];
        if (Math.abs(i - TIP) > 3) { Z[i] = 0.25 * pz + 0.5 * oz + 0.25 * Z[i + 1]; Y[i] = 0.25 * py + 0.5 * oy + 0.25 * Y[i + 1]; }
        pz = oz; py = oy;
      }
    }
  }

  function foamAt(i, sig, z, y, ph, p, tipZ) {
    const s = -sig;
    let f = ph.col * 1.0;
    if (i < FACE1) f = Math.max(f, smooth(ph.Lb + p.tube - 0.55, ph.Lb + p.tube + 0.5, s));
    // dudağın düştüğü yer ve önüne saçılan köpük
    const land = smooth(ph.Lb * 0.86, ph.Lb * 1.02, s);
    if (i < FACE0 + 40) {
      const reach = 0.25 + 0.9 * smooth(0, 1.5, s - ph.Lb * 0.86);
      f = Math.max(f, land * smooth(tipZ - 0.2, tipZ - 0.02, z) * (1 - smooth(tipZ + reach * 0.5, tipZ + reach + 0.2, z)));
    }
    // dudak: uca ve zamana doğru beyazlar
    if (i > FACE1 && i <= CREST) {
      const e = 1 - Math.abs(i - TIP) / (i <= TIP ? TIP - FACE1 : CREST - TIP);
      f = Math.max(f, ph.a > 0 ? smooth(0.35, 1.05, e * (0.62 + 0.5 * ph.a)) * smooth(0, 0.12, ph.a) : 0);
      if (i > TIP) f = Math.max(f, 0.6 * smooth(0.0, 0.5, ph.a));
    }
    if (i > CREST) f = Math.max(f, 0.75 * smooth(-0.1, 0.6, s) * (1 - smooth(0.3, 2.6, -(z - 0.2))));
    return clamp(f, 0, 1);
  }

  function build(p) {
    const A = new Float32Array(NU * NS * 4), B = new Float32Array(NU * NS * 4), C = new Float32Array(NU * NS * 4);
    const Z = new Float32Array(NU), Y = new Float32Array(NU);
    for (let j = 0; j < NS; j++) {
      const sig = SMIN + (SMAX - SMIN) * j / (NS - 1), ph = phase(sig, p);
      profile(sig, p, Z, Y);
      // yay uzunluğu: çukurda 0; dudağın üstünde ve arkada tepeden uzaklık olarak sürer
      const arc = new Float32Array(NU);
      for (let i = FACE0 + 1; i <= TIP; i++) arc[i] = arc[i - 1] + Math.hypot(Z[i] - Z[i - 1], Y[i] - Y[i - 1]);
      for (let i = FACE0 - 1; i >= 0; i--) arc[i] = arc[i + 1] - Math.hypot(Z[i] - Z[i + 1], Y[i] - Y[i + 1]);
      arc[CREST] = arc[FACE1];
      for (let i = CREST - 1; i > TIP; i--) arc[i] = arc[i + 1] + Math.hypot(Z[i] - Z[i + 1], Y[i] - Y[i + 1]);
      for (let i = CREST + 1; i < NU; i++) arc[i] = arc[i - 1] + Math.hypot(Z[i] - Z[i - 1], Y[i] - Y[i - 1]);
      for (let i = 0; i < NU; i++) {
        const o = (j * NU + i) * 4;
        A[o] = Z[i]; A[o + 1] = Y[i]; A[o + 2] = arc[i]; A[o + 3] = foamAt(i, sig, Z[i], Y[i], ph, p, Z[TIP]);
      }
    }
    // normaller (dejenere noktalarda komşuya bakarak)
    const ds = (SMAX - SMIN) / (NS - 1);
    for (let j = 0; j < NS; j++) for (let i = 0; i < NU; i++) {
      let l = 1, tz = 0, ty = 0;
      for (; l < 40; l++) {
        const a = Math.max(0, i - l), b = Math.min(NU - 1, i + l);
        tz = A[(j * NU + b) * 4] - A[(j * NU + a) * 4]; ty = A[(j * NU + b) * 4 + 1] - A[(j * NU + a) * 4 + 1];
        if (tz * tz + ty * ty > 4e-5) break;
      }
      const j0 = Math.max(0, j - 1), j1 = Math.min(NS - 1, j + 1), dd = (j1 - j0) * ds;
      const sz = (A[(j1 * NU + i) * 4] - A[(j0 * NU + i) * 4]) / dd, sy = (A[(j1 * NU + i) * 4 + 1] - A[(j0 * NU + i) * 4 + 1]) / dd;
      // n = Pu x Ps ; Pu=(0,ty,tz) Ps=(1,sy,sz)
      let nx = ty * sz - tz * sy, ny = tz, nz = -ty;
      ny = -ny; nz = -nz; nx = -nx;           // su yüzeyinden havaya
      const L = Math.hypot(nx, ny, nz) || 1, o = (j * NU + i) * 4;
      B[o] = nx / L; B[o + 1] = ny / L; B[o + 2] = nz / L;
    }
    light(p, A, B, C);
    return { p, A, B, C, ph: s => phase(s, p) };
  }

  /* Işık: her noktadan güneşe ve gökyüzüne kesit düzleminde ışın at.
     C = (güneş görünürlüğü, gök açıklığı, güneş yönünde su kalınlığı) */
  function light(p, A, B, C) {
    const DU = 3, DS = 4, gu = Math.ceil((NU - 1) / DU) + 1, gs = Math.ceil((NS - 1) / DS) + 1;
    const G = new Float32Array(gu * gs * 3);
    const sun = p.sun, sl = Math.hypot(sun[1], sun[2]), sz = sun[2] / sl, sy = sun[1] / sl;
    const dirs = []; for (let n = 0; n < 9; n++) { const w = Math.PI * (n + 0.5) / 9; dirs.push([Math.cos(w), Math.sin(w)]); }
    const hits = [];
    const cast = (j, z, y, dz, dy) => {
      hits.length = 0;
      let c0 = 0, k0 = 0;
      for (let i = 0; i < NU; i += 2) {
        const o = (j * NU + i) * 4, rz = A[o] - z, ry = A[o + 1] - y, c = rz * dy - ry * dz, k = rz * dz + ry * dy;
        if (i && (c > 0) !== (c0 > 0)) { const f = c0 / (c0 - c), t = k0 + (k - k0) * f; if (t > 0) hits.push(t); }
        c0 = c; k0 = k;
      }
      return hits;
    };
    for (let gj = 0; gj < gs; gj++) for (let gi = 0; gi < gu; gi++) {
      const j = Math.min(NS - 1, gj * DS), i = Math.min(NU - 1, gi * DU), o = (j * NU + i) * 4;
      const z = A[o], y = A[o + 1], ny = B[o + 1], nz = B[o + 2], e = 0.012;
      let h = cast(j, z + nz * e, y + ny * e, sz, sy).length;
      const g = (gj * gu + gi) * 3;
      G[g] = h === 0 && ny * sy + nz * sz > 0 ? 1 : 0;
      let op = 0, wt = 0;
      for (const d of dirs) {
        const c = Math.max(0, d[0] * nz + d[1] * ny); if (!c) continue;
        wt += 1; if (!cast(j, z + nz * e, y + ny * e, d[0], d[1]).length) op += c;
      }
      G[g + 1] = clamp(op / 5.7, 0, 1);
      const hh = cast(j, z - nz * e, y - ny * e, sz, sy).slice().sort((a, b) => a - b);
      let inside = true, last = 0, len = 0;
      for (const t of hh) { if (inside) len += t - last; last = t; inside = !inside; }
      G[g + 2] = Math.min(len + 0.02, 3);
    }
    // bulanıklaştır, yay
    for (let n = 0; n < 2; n++) {
      const S = G.slice();
      for (let gj = 0; gj < gs; gj++) for (let gi = 0; gi < gu; gi++) for (let c = 0; c < 3; c++) {
        let s = 0, w = 0;
        for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) {
          const y = gj + a, x = gi + b; if (y < 0 || x < 0 || y >= gs || x >= gu) continue;
          const q = (a ? 1 : 2) * (b ? 1 : 2); s += S[(y * gu + x) * 3 + c] * q; w += q;
        }
        G[(gj * gu + gi) * 3 + c] = s / w;
      }
    }
    for (let j = 0; j < NS; j++) for (let i = 0; i < NU; i++) {
      const fu = i / DU, fs = j / DS, a = Math.min(gu - 2, fu | 0), b = Math.min(gs - 2, fs | 0), u = fu - a, v = fs - b, o = (j * NU + i) * 4;
      for (let c = 0; c < 3; c++) {
        const q = (y, x) => G[(y * gu + x) * 3 + c];
        C[o + c] = mix(mix(q(b, a), q(b, a + 1), u), mix(q(b + 1, a), q(b + 1, a + 1), u), v);
      }
    }
  }

  /* Tablodan okuma. out: [z, y, arc, foam, nx, ny, nz] */
  function sample(T, u, sig, out) {
    u = clamp(u, 0, NU - 1.001);
    const v = clamp((sig - SMIN) / (SMAX - SMIN) * (NS - 1), 0, NS - 1.001), i = u | 0, j = v | 0, a = u - i, b = v - j;
    const o = (j * NU + i) * 4, w0 = (1 - a) * (1 - b), w1 = a * (1 - b), w2 = (1 - a) * b, w3 = a * b, r = NU * 4;
    for (let c = 0; c < 4; c++) out[c] = T.A[o + c] * w0 + T.A[o + 4 + c] * w1 + T.A[o + r + c] * w2 + T.A[o + r + 4 + c] * w3;
    for (let c = 0; c < 3; c++) out[4 + c] = T.B[o + c] * w0 + T.B[o + 4 + c] * w1 + T.B[o + r + c] * w2 + T.B[o + r + 4 + c] * w3;
    return out;
  }

  /* Nokta suyun içinde mi? Yukarı ışın eğriyi tek sayıda keserse içindedir. */
  const q0 = new Float64Array(7), q1 = new Float64Array(7);
  function inside(T, z, y, sig) {
    let n = 0; sample(T, 0, sig, q0);
    if (z > q0[0]) return y < 0;
    for (let i = 1; i < NU; i++) {
      sample(T, i, sig, q1);
      if ((q0[0] > z) !== (q1[0] > z)) { const f = (z - q0[0]) / (q1[0] - q0[0]); if (q0[1] + (q1[1] - q0[1]) * f > y) n++; }
      q0[0] = q1[0]; q0[1] = q1[1];
    }
    if (z < q0[0]) return y < 0;
    return (n & 1) === 1;
  }
  function nearest(T, z, y, sig) {
    let best = 1e9, bi = 0;
    for (let i = 0; i < NU; i++) {
      sample(T, i, sig, q1); const d = (q1[0] - z) ** 2 + (q1[1] - y) ** 2;
      if (d < best) { best = d; bi = i; }
    }
    return { u: bi, d: Math.sqrt(best) };
  }

  /* Metre cinsinden çırpıntı: gölgelendiricideki eşi ile birebir aynı */
  function chop(x, m, amp) {
    return amp * (Math.sin(0.31 * x + 0.17 * m) + 0.7 * Math.sin(0.23 * x - 0.41 * m + 1.3) + 0.5 * Math.sin(0.67 * x + 0.53 * m + 4.1) + 0.35 * Math.sin(1.07 * m - 0.45 * x + 2.2));
  }

  const Wave = { NU, NS, SMIN, SMAX, FACE0, FACE1, TIP, CREST, build, sample, inside, nearest, phase, chop, clamp, mix, smooth };
  if (typeof module !== 'undefined') module.exports = Wave; else root.Wave = Wave;
})(typeof window !== 'undefined' ? window : globalThis);
