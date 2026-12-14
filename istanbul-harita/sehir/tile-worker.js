// Reads detail-tile packs (data/t) and business packs (data/p) away from the page's main thread:
// fetch, JSON, the packed numbers (tools/merge_packs.py pack_nums) turned into coordinate arrays,
// and the search keys of business names. The arrays go back to the page without being copied, so
// opening up a new part of the map no longer stalls a zoom or a pan.
const B64 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_', B64I = new Uint8Array(128);
for (let i = 0; i < 64; i++) B64I[B64.charCodeAt(i)] = i;
const GEOM = ['build', 'sacred', 'green', 'cem', 'plaza', 'water'];
// the same as fold() in index.html
const fold = s => String(s).toLocaleLowerCase('tr').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/ı/g, 'i').replace(/[^a-z0-9]/g, '');
function unpack(s) {
  const out = []; let v = 0, sh = 0;
  for (let i = 0; i < s.length; i++) { const c = B64I[s.charCodeAt(i)]; v += (c & 31) * 2 ** sh; if (c & 32) sh += 5; else { out.push(v % 2 ? -(v + 1) / 2 : v / 2); v = 0; sh = 0; } }
  return out;
}
// deltas (packed text or a number list) -> absolute x, y appended to out
function coords(a, out) {
  if (typeof a === 'string') a = unpack(a);
  let x = 0, y = 0;
  for (let i = 0; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; out.push(x, y); }
}
// a layer of polygons as three flat arrays (few, large objects cross to the page far faster than
// thousands of small ones): xy all coordinates; re where each ring ends (in numbers); pe where each
// polygon ends (in rings)
function flatPolys(g, bufs) {
  const xy = [], re = [], pe = [];
  for (const rings of g) { for (const ring of rings) { coords(ring, xy); re.push(xy.length); } pe.push(re.length); }
  const o = {xy: new Float32Array(xy), re: new Uint32Array(re), pe: new Uint32Array(pe)};
  bufs.push(o.xy.buffer, o.re.buffer, o.pe.buffer);
  return o;
}
// roads the same way: xy, re where each road ends, c the class letters, n the name numbers (-1: none)
function flatRoads(rs, bufs) {
  const xy = [], re = [], n = new Int32Array(rs.length);
  let c = '';
  rs.forEach((r, i) => { coords(r.p, xy); re.push(xy.length); c += r.c; n[i] = r.n == null ? -1 : r.n; });
  const o = {xy: new Float32Array(xy), re: new Uint32Array(re), c, n};
  bufs.push(o.xy.buffer, o.re.buffer, n.buffer);
  return o;
}
onmessage = async ({data: {id, url, kind}}) => {
  try {
    const r = await fetch(url);
    if (!r.ok) throw new Error(url + ' ' + r.status);
    const d = await r.json(), bufs = [];
    if (kind === 't') for (const k in d) {
      const t = d[k];
      for (const g of GEOM) if (t[g]) t[g] = flatPolys(t[g], bufs);
      if (t.road) t.road = flatRoads(t.road, bufs);
    } else if (kind === 'p') for (const k in d) {
      const t = d[k], p = Float32Array.from(t.p);
      t.p = p; bufs.push(p.buffer); t.keys = t.n.map(fold);
    }
    postMessage({id, d}, bufs);
  } catch (e) { postMessage({id, err: String(e && e.message || e)}); }
};
