// Smoke test: node tests/smoke.cjs http://127.0.0.1:8765/ OUT_DIR
const { chromium, devices } = require('playwright');
const url = process.argv[2], out = process.argv[3] || '.';
const assert = (c, m) => { if (!c) { console.error('FAIL', m); process.exitCode = 1; } else console.log('ok', m); };

async function run(name, ctxOpts, theme) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext(ctxOpts);
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(url);
  if (theme) await page.evaluate(t => document.documentElement.dataset.theme = t, theme);
  await page.waitForSelector('#load.hide', { state: 'attached', timeout: 30000 });
  await page.waitForTimeout(400);
  // canvas has drawn more than the sea colour
  const colours = await page.evaluate(() => {
    const c = document.querySelector('#cv'), x = c.getContext('2d').getImageData(0, 0, c.width, c.height).data, s = new Set();
    for (let i = 0; i < x.length; i += 4 * 997) s.add(x[i] + ',' + x[i + 1] + ',' + x[i + 2]);
    return s.size;
  });
  assert(colours > 8, `${name}: map drawn (${colours} colours sampled)`);
  await page.screenshot({ path: `${out}/${name}-1-start.png` });
  // search without diacritics
  await page.fill('#q', 'suleymaniye');
  const first = await page.textContent('#body .row .t');
  assert(first.startsWith('Süleymaniye Camii'), `${name}: search "suleymaniye" -> ${first.slice(0, 30)}`);
  await page.fill('#q', 'KAPALI CARSI');
  assert((await page.textContent('#body .row .t')).startsWith('Kapalıçarşı'), `${name}: search "KAPALI CARSI"`);
  await page.click('#body .row');
  await page.waitForTimeout(800);
  assert((await page.textContent('#body h2')) === 'Kapalıçarşı', `${name}: card opens`);
  await page.screenshot({ path: `${out}/${name}-2-card.png` });
  // drag moves the view
  const box = await page.locator('#cv').boundingBox();
  const before = await page.screenshot({ clip: { x: box.x, y: box.y + 80, width: 200, height: 200 } });
  await page.mouse.move(box.x + box.width / 2, box.y + 150);
  await page.mouse.down(); await page.mouse.move(box.x + box.width / 2 - 120, box.y + 200, { steps: 6 }); await page.mouse.up();
  await page.waitForTimeout(600);
  const after = await page.screenshot({ clip: { x: box.x, y: box.y + 80, width: 200, height: 200 } });
  assert(!before.equals(after), `${name}: drag pans the map`);
  // route
  await page.click('[data-act=close]');
  await page.fill('#q', '');
  await page.click('#t-rotalar');
  await page.click('[data-route=fener-balat]');
  await page.waitForTimeout(900);
  assert((await page.textContent('#body .donem')).includes('km'), `${name}: route shows distance`);
  await page.screenshot({ path: `${out}/${name}-3-route.png` });
  // zoom far in on Sultanahmet to check streets/buildings
  await page.click('[data-act=routes]');
  await page.click('#t-yerler');
  await page.fill('#q', 'yerebatan'); await page.click('#body .row');
  await page.waitForTimeout(700);
  for (let i = 0; i < 2; i++) { await page.click('#zin'); await page.waitForTimeout(400); }
  await page.screenshot({ path: `${out}/${name}-4-zoom.png` });
  // localStorage broken must not break the visited toggle
  await page.evaluate(() => { Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } }); });
  await page.click('[data-act=visit]');
  assert((await page.textContent('[data-act=visit]')).includes('Gittim'), `${name}: visited toggle without storage`);
  assert(errors.length === 0, `${name}: no console errors ${errors.join(' | ')}`);
  await browser.close();
}

(async () => {
  await run('phone', { ...devices['iPhone 13'] });
  await run('desktop', { viewport: { width: 1280, height: 800 } });
  await run('dark', { viewport: { width: 1280, height: 800 } }, 'dark');
})();
