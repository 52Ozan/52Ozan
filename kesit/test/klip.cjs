// Kullanım: node test/klip.cjs <çıkış klasörü> <W> <H> <fps> <parça no> <parça sayısı> [adım] | ... ses
// Playwright gerekir. Kareleri jpg, sesi ham pcm (s16le, 48 kHz, stereo) yazar.
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const KOK = path.join(__dirname, '..');
const TUR = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.webp': 'image/webp', '.txt': 'text/plain', '.woff2': 'font/woff2' };
(async () => {
  const [, , cik, W, H, fps, no, kac, adim = 1] = process.argv;
  fs.mkdirSync(cik, { recursive: true });
  const srv = http.createServer((q, r) => fs.readFile(path.join(KOK, decodeURIComponent(q.url.split('?')[0])), (e, b) => (e ? (r.writeHead(404), r.end()) : (r.writeHead(200, { 'content-type': TUR[path.extname(q.url.split('?')[0])] || 'application/octet-stream' }), r.end(b)))));
  await new Promise((r) => srv.listen(0, r));
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 400, height: 300 } });
  p.on('pageerror', (e) => console.log('HATA', e.message));
  await p.goto(`http://localhost:${srv.address().port}/test/klip.html?w=${W}&h=${H}&fps=${fps}`);
  await p.waitForFunction('window.hazir', null, { timeout: 40000, polling: 200 });
  const n = await p.evaluate('TOPLAM');
  if (no === 'ses') {
    const r = await p.evaluate('sesUret()');
    fs.writeFileSync(path.join(cik, 'ses.pcm'), Buffer.from(r.pcm, 'base64'));
    console.log('ses tepe', r.tepe.toFixed(2), JSON.stringify(r.olay));
  } else {
    const bas = Math.floor((n * no) / kac), son = Math.floor((n * (+no + 1)) / kac), t0 = Date.now();
    let say = 0;
    for (let i = bas; i < son; i += +adim) {
      const ad = path.join(cik, `k${String(i).padStart(5, '0')}.jpg`);
      if (fs.existsSync(ad)) continue;
      const u = await p.evaluate((i) => (kareyeGit(i), kareCiz()), i);
      fs.writeFileSync(ad + '.y', Buffer.from(u.split(',')[1], 'base64'));
      fs.renameSync(ad + '.y', ad);
      say++;
    }
    console.log(`parça ${no}: ${say} kare, ${((Date.now() - t0) / Math.max(1, say)).toFixed(0)} ms/kare, toplam ${n}`);
  }
  await b.close();
  srv.close();
})();
