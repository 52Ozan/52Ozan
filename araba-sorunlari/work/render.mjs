// node work/render.mjs <frames|stills> <liste|all> [işçi=3] [ölçek=1]  — her işçi ayrı Chromium
import { createRequire } from "module"; import http from "http"; import fs from "fs"; import path from "path";
const require = createRequire("/opt/node22/lib/node_modules/"); const { chromium } = require("playwright");
const [mode, list, wk = "3", scale = "1", outdir] = process.argv.slice(2), root = process.cwd(), out = path.join(root, outdir || mode); fs.mkdirSync(out, { recursive: true });
const mt = { ".js": "text/javascript", ".html": "text/html", ".json": "application/json", ".ttf": "font/ttf" };
const srv = http.createServer((q, r) => { const p = path.join(root, decodeURIComponent(q.url.split("?")[0])); fs.readFile(p, (e, d) => { r.writeHead(e ? 404 : 200, { "Content-Type": mt[path.extname(p)] || "application/octet-stream", "Cache-Control": "no-store" }); r.end(e ? "" : d); }); }).listen(0, "127.0.0.1", go);
const parse = (s, n) => s === "all" ? [...Array(n).keys()] : s.split(",").flatMap((p) => { const [a, b] = p.split("-").map(Number); return b === undefined ? [Math.min(a, n - 1)] : [...Array(Math.min(b, n - 1) - a + 1).keys()].map((i) => i + a); });
let todo = null, done = 0, t0, total; const fn = (f) => path.join(out, `f${String(f).padStart(5, "0")}.jpg`);
async function worker() {
  const b = await chromium.launch({ args: ["--ignore-gpu-blocklist", "--no-sandbox", "--disable-dev-shm-usage", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--use-gl=angle"] });
  const pg = await b.newPage({ viewport: { width: 540, height: 960 } }); let err = null; pg.on("pageerror", (e) => { err = e; }); pg.on("console", (m) => { if (m.type() === "error") console.log("[sayfa]", m.text()); });
  await pg.goto(`http://127.0.0.1:${srv.address().port}/engine/index.html?scale=${scale}`);
  await pg.waitForFunction("window.ready===true", null, { timeout: 120000 }).catch(() => { console.log("YÜKLENEMEDİ", err?.stack); process.exit(1); });
  if (!todo) { const m = await pg.evaluate("window.META"); todo = parse(list, m.frames).filter((f) => mode === "stills" || !fs.existsSync(fn(f))); total = todo.length; t0 = Date.now(); console.log("toplam kare", m.frames, "yapılacak", total); }
  while (todo.length) { const f = todo.shift(); const u = await pg.evaluate(`window.renderFrame(${f})`).catch((e) => { console.log("HATA kare", f, e.message); process.exit(1); }); fs.writeFileSync(fn(f) + ".tmp", Buffer.from(u.split(",")[1], "base64")); fs.renameSync(fn(f) + ".tmp", fn(f)); if (++done % 50 === 0 || done === total) { const s = (Date.now() - t0) / 1000; console.log(`${done}/${total} · ${(s / done).toFixed(2)} sn/kare · kalan ${((s / done) * (total - done) / 60).toFixed(1)} dk`); } }
  await b.close();
}
async function go() { const first = worker(); await new Promise((r) => { const i = setInterval(() => { if (todo) { clearInterval(i); r(); } }, 100); }); await Promise.all([first, ...Array(+wk - 1).fill(0).map(worker)]); srv.close(); process.exit(0); }
