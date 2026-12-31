// Kafa verisini indirir ve ekran kartına yükler:
// kesit dilimleri (WebP yaprakları), bölge etiketleri ve kafatası ağı.

const KOK = new URL('../veri/', import.meta.url);
export const VERI_BAYT = 10.67e6;

async function al(ad, artir) {
  const y = await fetch(new URL(ad, KOK));
  if (!y.ok) throw new Error(`${ad}: ${y.status}`);
  const b = await y.arrayBuffer();
  artir(b.byteLength);
  return b;
}

// gzip + base64 metin -> bayt. Kimi sunucular tanımadıkları ikili dosyaları sayfaya vermiyor.
async function ac(tampon) {
  const metin = new TextDecoder('latin1').decode(tampon);
  let u;
  if (Uint8Array.fromBase64) u = Uint8Array.fromBase64(metin);
  else {
    const s = atob(metin);
    u = new Uint8Array(s.length);
    for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i);
  }
  const akis = new Blob([u]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(akis).arrayBuffer());
}

function agCoz(b) {
  const g = new DataView(b.buffer, b.byteOffset);
  const nk = g.getUint32(0, true);
  const nu = g.getUint32(4, true);
  const alt = [0, 1, 2].map((i) => g.getFloat32(8 + i * 4, true));
  const ust = [0, 1, 2].map((i) => g.getFloat32(20 + i * 4, true));
  let o = 32;
  const P = new Float32Array(nk * 3);
  for (let e = 0; e < 3; e++) {
    let v = 0;
    const k = (ust[e] - alt[e]) / 65535;
    for (let i = 0; i < nk; i++) {
      v = (v + b[o + i] + (b[o + nk + i] << 8)) & 65535;
      P[i * 3 + e] = alt[e] + v * k;
    }
    o += nk * 2;
  }
  const egri = b.slice(o, o + nk);
  const kapali = b.slice(o + nk, o + nk * 2);
  const tur = b.slice(o + nk * 2, o + nk * 3);
  o += nk * 3;
  const n = nu * 3;
  const F = new Uint32Array(n);
  let v = 0;
  for (let i = 0; i < n; i++) {
    const z = (b[o + i] | (b[o + n + i] << 8) | (b[o + 2 * n + i] << 16) | (b[o + 3 * n + i] << 24)) >>> 0;
    v += (z >>> 1) ^ -(z & 1);
    F[i] = v;
  }
  // alan ağırlıklı köşe normalleri
  const N = new Float32Array(nk * 3);
  for (let i = 0; i < n; i += 3) {
    const a = F[i] * 3;
    const c = F[i + 1] * 3;
    const d = F[i + 2] * 3;
    const ux = P[c] - P[a], uy = P[c + 1] - P[a + 1], uz = P[c + 2] - P[a + 2];
    const wx = P[d] - P[a], wy = P[d + 1] - P[a + 1], wz = P[d + 2] - P[a + 2];
    const x = uy * wz - uz * wy, y = uz * wx - ux * wz, z = ux * wy - uy * wx;
    for (const k of [a, c, d]) {
      N[k] += x;
      N[k + 1] += y;
      N[k + 2] += z;
    }
  }
  // tek arabellek: konum (3 float), normal (3 i8 + dolgu), eğrilik (i8), kapalılık (u8), tür (u8), dolgu
  const veri = new ArrayBuffer(nk * 20);
  const f = new Float32Array(veri);
  const i8 = new Int8Array(veri);
  const u8 = new Uint8Array(veri);
  for (let i = 0; i < nk; i++) {
    const x = N[i * 3], y = N[i * 3 + 1], z = N[i * 3 + 2];
    const l = 127 / (Math.hypot(x, y, z) || 1);
    f.set([P[i * 3], P[i * 3 + 1], P[i * 3 + 2]], i * 5);
    i8[i * 20 + 12] = x * l;
    i8[i * 20 + 13] = y * l;
    i8[i * 20 + 14] = z * l;
    u8[i * 20 + 16] = egri[i];
    u8[i * 20 + 17] = kapali[i];
    u8[i * 20 + 18] = tur[i];
  }
  return { veri, F };
}

const nefes = () => new Promise((r) => setTimeout(r));

// Etiketler yarı çözünürlükte ve basamaklı. Derinin ve beynin kenarı düzgün görünsün diye
// ikisinin yumuşatılmış maskesi çıkarılır (R: doku, G: kafatası içi ya da göz).
function maske(e, X, Y, Z) {
  const m = new Uint8Array(X * Y * Z * 2);
  for (let i = 0; i < e.length; i++) {
    if (e[i]) m[i * 2] = 255;
    if (e[i] && e[i] < 22) m[i * 2 + 1] = 255;
  }
  const satir = new Uint8Array(Math.max(X, Y, Z) + 2);
  const suz = (n, adim, bas) => {
    for (let i = 0, k = bas; i < n; i++, k += adim) satir[i + 1] = m[k];
    satir[0] = satir[1];
    satir[n + 1] = satir[n];
    for (let i = 0, k = bas; i < n; i++, k += adim) m[k] = (satir[i] + 2 * satir[i + 1] + satir[i + 2] + 2) >> 2;
  };
  for (let k = 0; k < 2; k++) {
    for (let z = 0; z < Z; z++) for (let y = 0; y < Y; y++) suz(X, 2, (z * Y + y) * X * 2 + k);
    for (let z = 0; z < Z; z++) for (let x = 0; x < X; x++) suz(Y, X * 2, (z * Y * X + x) * 2 + k);
    for (let y = 0; y < Y; y++) for (let x = 0; x < X; x++) suz(Z, X * Y * 2, (y * X + x) * 2 + k);
  }
  return m;
}

// gl: WebGL2 bağlamı, hafif: telefonlar için renk dokusunu yarı çözünürlükte tut
export async function kafaYukle(gl, { hafif = false, ilerleme = () => {} } = {}) {
  let inen = 0;
  const artir = (n) => ilerleme(Math.min(0.97, (inen += n) / VERI_BAYT));
  const meta = JSON.parse(new TextDecoder().decode(await al('meta.json', artir)));
  const [Nx, Ny, Nz] = meta.N;
  const doku = (ic, w, h, d, suz) => {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_3D, t);
    gl.texStorage3D(gl.TEXTURE_3D, 1, ic, w, h, d);
    for (const e of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, e, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, suz);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, suz);
    return t;
  };
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  const b = hafif ? 2 : 1;
  const [Rx, Ry, Rz] = [Math.floor(Nx / b), Math.floor(Ny / b), Math.floor(Nz / b)];
  const gri = doku(gl.RG8, Nx, Ny, Nz, gl.LINEAR); // R: MR görünümü, G: kemik
  const renk = doku(gl.RGBA8, Rx, Ry, Rz, gl.LINEAR);

  const tuval = document.createElement('canvas');
  tuval.width = Nx * meta.sutun;
  tuval.height = Ny * meta.satir;
  const cz = tuval.getContext('2d', { willReadFrequently: true });
  const resim = async (tampon) => {
    const url = URL.createObjectURL(new Blob([tampon], { type: 'image/webp' }));
    try {
      const im = new Image();
      im.src = url;
      await im.decode();
      cz.drawImage(im, 0, 0);
    } finally {
      URL.revokeObjectURL(url);
    }
    return cz.getImageData(0, 0, tuval.width, tuval.height).data;
  };
  const dilim = meta.sutun * meta.satir;
  const en = tuval.width;
  const [ag, etiket, isimler] = await Promise.all([
    al('kafatasi.txt', artir).then(ac).then(agCoz),
    al('etiket.txt', artir).then(ac),
    al('isimler.json', artir).then((x) => JSON.parse(new TextDecoder().decode(x))),
  ]);
  const inecek = [];
  for (let i = 0; i < meta.yaprak; i++) inecek.push(['mr', 'kemik', 'renk'].map((a) => al(`${a}${i}.webp`, artir)));
  inecek.flat().forEach((p) => p.catch(() => {}));
  const iki = new Uint8Array(Nx * Ny * 2);
  const dort = new Uint8Array(Rx * Ry * 4);
  for (let i = 0; i < meta.yaprak; i++) {
    const [mr, kemik, rnk] = inecek[i];
    const M = await resim(await mr);
    const K = await resim(await kemik);
    gl.bindTexture(gl.TEXTURE_3D, gri);
    for (let j = 0; j < dilim; j++) {
      const z = i * dilim + j;
      if (z >= Nz) break;
      const x0 = (j % meta.sutun) * Nx;
      const y0 = Math.floor(j / meta.sutun) * Ny;
      for (let y = 0, k = 0; y < Ny; y++)
        for (let x = 0, s = ((y0 + y) * en + x0) * 4; x < Nx; x++, s += 4) {
          iki[k++] = M[s + 1];
          iki[k++] = K[s + 1];
        }
      gl.texSubImage3D(gl.TEXTURE_3D, 0, 0, 0, z, Nx, Ny, 1, gl.RG, gl.UNSIGNED_BYTE, iki);
    }
    await nefes();
    const R = await resim(await rnk);
    gl.bindTexture(gl.TEXTURE_3D, renk);
    for (let j = 0; j < dilim; j += b) {
      const z = (i * dilim + j) / b;
      if (z >= Rz) break;
      const x0 = (j % meta.sutun) * Nx;
      const y0 = Math.floor(j / meta.sutun) * Ny;
      for (let y = 0, k = 0; y < Ry; y++)
        for (let x = 0; x < Rx; x++, k += 4) {
          const s = ((y0 + y * b) * en + x0 + x * b) * 4;
          dort[k] = R[s];
          dort[k + 1] = R[s + 1];
          dort[k + 2] = R[s + 2];
          dort[k + 3] = 255;
        }
      gl.texSubImage3D(gl.TEXTURE_3D, 0, 0, 0, z, Rx, Ry, 1, gl.RGBA, gl.UNSIGNED_BYTE, dort);
    }
    await nefes();
  }
  const [Lx, Ly, Lz] = [Nx, Ny, Nz].map((n) => (n + 1) >> 1);
  const bolge = doku(gl.R8UI, Lx, Ly, Lz, gl.NEAREST);
  gl.texSubImage3D(gl.TEXTURE_3D, 0, 0, 0, 0, Lx, Ly, Lz, gl.RED_INTEGER, gl.UNSIGNED_BYTE, etiket);
  const yumusak = doku(gl.RG8, Lx, Ly, Lz, gl.LINEAR);
  gl.texSubImage3D(gl.TEXTURE_3D, 0, 0, 0, 0, Lx, Ly, Lz, gl.RG, gl.UNSIGNED_BYTE, maske(etiket, Lx, Ly, Lz));
  tuval.width = tuval.height = 0;
  ilerleme(1);
  return {
    gri,
    renk,
    bolge,
    yumusak,
    ag,
    alt: meta.X0,
    olcu: [Nx * meta.H, Ny * meta.H, Nz * meta.H],
    izgara: [Lx, Ly, Lz],
    isimler: isimler.map(([ad, aciklama, onem, tur, n]) => {
      const nokta = [];
      for (let i = 0; i < n.length; i += 3) nokta.push([n[i] / 10, n[i + 1] / 10, n[i + 2] / 10]);
      return { ad, aciklama, onem, tur, nokta };
    }),
  };
}
