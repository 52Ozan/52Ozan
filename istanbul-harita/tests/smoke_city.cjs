// Smoke test for the city map: node tests/smoke_city.cjs http://127.0.0.1:8766/ OUT_DIR
const { chromium, devices } = require('playwright');
const url = process.argv[2], out = process.argv[3] || '.';
const assert = (c, m) => { if (!c) { console.error('FAIL', m); process.exitCode = 1; } else console.log('ok', m); };
const firstRow = page => page.textContent('#body .row .t');
const tilesIdle = page => page.waitForFunction(() => document.querySelector('#tl').hidden, null, { timeout: 30000 });

async function run(name, ctxOpts, theme) {
  const browser = await chromium.launch();
  const page = await (await browser.newContext(ctxOpts)).newPage();
  const errors = [], tileReq = [], satReq = [];
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', r => r.url().includes('/data/t/') && tileReq.push(r.url()));
  page.on('request', r => /\/data\/(s\d?\/|ring\.jpg)/.test(r.url()) && satReq.push(r.url()));   // ring.jpg: the far view
  await page.goto(url);
  if (theme) await page.evaluate(t => document.documentElement.dataset.theme = t, theme);
  await page.waitForSelector('#load.hide', { state: 'attached', timeout: 60000 });
  await page.waitForTimeout(400);
  assert(tileReq.length === 0, `${name}: no detail tiles at city view (${tileReq.length})`);
  await page.waitForTimeout(800);
  assert(satReq.length > 0, `${name}: satellite tiles requested on load (${satReq.length})`);
  await page.waitForSelector('#wx:not([hidden])', {timeout: 10000}).catch(() => {});
  assert(/\d°/.test(await page.textContent('#wx')), `${name}: weather badge shows a temperature`);
  await page.click('#wx'); await page.waitForTimeout(300);
  assert(await page.isVisible('#wxp .wxh'), `${name}: weather card opens with hours`);
  await page.click('#wx'); await page.waitForTimeout(250);
  if (name === 'phone') {
    const g = await page.$('#grab'), bb = await g.boundingBox(), x = bb.x + bb.width / 2, y = bb.y + 10;
    await page.mouse.move(x, y); await page.mouse.down();
    for (let i = 1; i <= 8; i++) await page.mouse.move(x, y + i * 15);
    await page.mouse.up(); await page.waitForTimeout(600);
    assert(await page.evaluate(() => document.documentElement.classList.contains('sheethide')), `${name}: swiping the panel down hides it`);
    const hb = await (await page.$('#panel')).boundingBox();
    assert(hb.height < 40, `${name}: hidden panel leaves a small handle (${Math.round(hb.height)} px)`);
    await page.mouse.click(hb.x + hb.width / 2, hb.y + hb.height / 2); await page.waitForTimeout(600);
    assert(!(await page.evaluate(() => document.documentElement.classList.contains('sheethide'))), `${name}: tapping the handle brings the panel back`);
  }
  await page.screenshot({ path: `${out}/${name}-1-start.png` });
  await page.waitForTimeout(1000);
  assert((await page.getAttribute('#mode [data-m=sat]', 'aria-pressed')) === 'true', `${name}: opens in satellite view`);
  await page.screenshot({ path: `${out}/${name}-1b-sat.png` });
  if (await page.isVisible('#mode')) await page.click('#mode [data-m=map]'); else await page.click('#zsat');
  await page.waitForTimeout(300);
  assert((await page.getAttribute('#mode [data-m=map]', 'aria-pressed')) === 'true', `${name}: switch to map view`);
  await page.fill('#q', 'kuzguncuk');
  assert((await firstRow(page)).startsWith('Kuzguncuk'), `${name}: search kuzguncuk`);
  await page.fill('#q', 'kiz kulesi');
  assert((await firstRow(page)).startsWith('Kız Kulesi'), `${name}: search "kiz kulesi"`);
  await page.click('#body .row');
  await page.waitForTimeout(900); await tilesIdle(page);
  assert((await page.textContent('#body h2')) === 'Kız Kulesi', `${name}: card opens`);
  const apple = await page.getAttribute('#body a[href*="maps.apple.com"]', 'href');
  assert(/daddr=41\.0\d+,29\.0\d+/.test(apple), `${name}: directions link has coordinates (${apple})`);
  assert(await page.$('#body a[href*="wikipedia.org"]') !== null, `${name}: Vikipedi link`);
  const img = await page.$('#body .hero img');
  if (img) {
    await page.waitForFunction(() => document.querySelector('#body .hero img').complete, null, { timeout: 15000 });
    assert(await img.evaluate(i => i.naturalWidth > 300), `${name}: photo loads`);
    assert((await page.textContent('#body .hero .cr')).includes('Fotoğraf:'), `${name}: photo credit shown`);
  } else console.log('note', name, 'no photo for this place');
  assert(tileReq.length > 0 && tileReq.length <= 12, `${name}: tiles loaded for the place (${tileReq.length})`);
  await page.screenshot({ path: `${out}/${name}-2-card.png` });
  // businesses: category search near the selected place, business card
  await page.click('[data-act=close]');
  await page.fill('#q', 'eczane');
  await page.waitForSelector('[data-biz]', { timeout: 20000 });
  assert((await page.textContent('#body .grp')).includes('eczane'), `${name}: nearby pharmacies listed`);
  await page.click('[data-biz]'); await page.waitForTimeout(900);
  assert((await page.textContent('#body .kat')).includes('Eczane'), `${name}: business card opens`);
  assert(await page.$('#body a[href*="google.com/maps/search"]') !== null, `${name}: business Google link`);
  await page.screenshot({ path: `${out}/${name}-2b-biz.png` });
  await page.click('[data-act=close]'); await page.fill('#q', ''); await page.focus('#q'); await page.waitForTimeout(300);
  assert(await page.$('.qbtn') !== null, `${name}: suggestions when search is focused`);
  // street search with lazy index
  await page.fill('#q', 'bagdat caddesi');
  await page.waitForSelector('[data-street]', { timeout: 20000 });
  await page.click('[data-street]');
  await page.waitForTimeout(2200); await tilesIdle(page);   // a long hop flies for up to 1.7 s
  await page.screenshot({ path: `${out}/${name}-3-street.png` });
  await page.fill('#q', 'moda');
  assert(await page.$('[data-area]') !== null, `${name}: semt result for moda`);
  // drag pans and does not request a burst of tiles
  const n0 = tileReq.length, box = await page.locator('#cv').boundingBox();
  const before = await page.screenshot({ clip: { x: box.x, y: box.y + 80, width: 200, height: 200 } });
  await page.mouse.move(box.x + box.width / 2, box.y + 150); await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 - 150, box.y + 220, { steps: 8 }); await page.mouse.up();
  await page.waitForTimeout(800);
  const after = await page.screenshot({ clip: { x: box.x, y: box.y + 80, width: 200, height: 200 } });
  assert(!before.equals(after), `${name}: drag pans the map`);
  assert(tileReq.length - n0 <= 8, `${name}: pan requests few tiles (${tileReq.length - n0})`);
  // route
  await page.fill('#q', ''); await page.click('#t-rotalar');
  await page.click('[data-route=bogaz-kiyisi]');
  await page.waitForTimeout(900); await tilesIdle(page);
  assert((await page.textContent('#body .donem')).includes('km'), `${name}: route shows distance`);
  await page.screenshot({ path: `${out}/${name}-4-route.png` });
  await page.click('[data-act=routes]'); await page.click('#t-yerler');
  await page.fill('#q', 'galata kulesi'); await page.click('#body .row');
  await page.waitForTimeout(700);
  for (let i = 0; i < 2; i++) { if (await page.isVisible('#zin')) await page.click('#zin'); else { await page.focus('#cv'); await page.keyboard.press('+'); } await page.waitForTimeout(400); }
  await tilesIdle(page);
  await page.screenshot({ path: `${out}/${name}-5-zoom.png` });
  await page.click('#zline'); await page.waitForTimeout(250);
  assert(await page.isVisible('#tmenu .tr[data-k="metro"]'), `${name}: transit menu opens`);
  assert((await page.$$('#tmenu .tr')).length === 5, `${name}: five transit types`);
  await page.click('#tmenu .tr[data-k="metro"]');
  assert((await page.getAttribute('#tmenu .tr[data-k="metro"]', 'aria-checked')) === 'false', `${name}: metro can be hidden`);
  assert((await page.getAttribute('#tmenu .tr[data-k="deniz"]', 'aria-checked')) === 'true', `${name}: ferry stays on`);
  assert(await page.evaluate(() => JSON.parse(localStorage.getItem('istanbul-harita:ulasim')).metro === false), `${name}: choice remembered`);
  await page.click('#tall');
  assert((await page.getAttribute('#zline', 'aria-pressed')) === 'true', `${name}: all types back on`);
  await page.click('#tall'); await page.waitForTimeout(100);
  assert((await page.getAttribute('#zline', 'aria-pressed')) === 'false', `${name}: all types off`);
  await page.click('#tall');
  await page.keyboard.press('Escape'); await page.waitForTimeout(250);
  assert(!(await page.isVisible('#tmenu .tr')), `${name}: transit menu closes`);
  await page.click('#z3d'); await page.waitForTimeout(1200);
  assert((await page.getAttribute('#z3d', 'aria-pressed')) === 'true', `${name}: 3D tilt on`);
  await page.screenshot({ path: `${out}/${name}-6-3d.png` });
  await page.click('#z3d'); await page.waitForTimeout(900);
  // rail lines
  await page.fill('#q', ''); await page.click('#t-hatlar');
  await page.click('[data-line=M2]'); await page.waitForTimeout(900);
  const m2 = await page.$$eval('#body .stops .row .t', els => els.map(e => e.textContent));
  assert(m2[0] === 'Yenikapı' && m2.includes('Taksim') && m2.length >= 15, `${name}: M2 stations in order (${m2.slice(0, 3).join(', ')}…)`);
  await page.screenshot({ path: `${out}/${name}-6-line.png` });
  await page.click('#body .stops [data-stop]'); await page.waitForTimeout(600);
  assert((await page.textContent('#body .back')).includes('M2 hattı'), `${name}: station card returns to line`);
  await page.click('[data-act=close]'); await page.click('[data-act=lines]');
  await page.fill('#q', 'marmaray');
  assert(await page.$('[data-line=Marmaray]') !== null, `${name}: search finds Marmaray line`);
  await page.fill('#q', 'taksim');
  await page.click('[data-stop]'); await page.waitForTimeout(600);
  const hat = await page.$$eval('#body [data-line]', els => els.map(e => e.dataset.line));
  assert(hat.length >= 1, `${name}: station card lists lines (${hat.join(', ')})`);
  await page.click('[data-act=close]'); await page.fill('#q', '');
  await page.click('#cmore'); await page.waitForTimeout(300);
  assert((await page.$$('#cmenu .ci')).length >= 11, `${name}: category menu lists categories and layers`);
  assert(await page.$('#cmenu [data-c="#t"]') === null, `${name}: no transit item in the category menu`);
  // nothing is on at first: no category and no businesses on the map until picked here
  assert((await page.$$('#cmenu .ci[aria-checked="true"]')).length === 0, `${name}: nothing picked at first`);
  await page.click('#cmenu [data-c="#b"]'); await page.waitForTimeout(300);
  assert((await page.getAttribute('#cmenu [data-c="#b"]', 'aria-checked')) === 'true', `${name}: businesses can be switched on`);
  await page.click('#cmenu [data-c="#b"]');
  await page.click('#cmenu [data-c="cami"]'); await page.waitForTimeout(200);
  assert(await page.isVisible('#chips .chip.on') || (await page.getAttribute('#cmore', 'class')).includes('act'), `${name}: active category is shown`);
  await page.click('#cmenu [data-c="*"]'); await page.waitForTimeout(200);
  assert((await page.$$('#cmenu .ci[data-c]:not([data-c="#b"])[aria-checked="false"]')).length === 0, `${name}: "Tümü" picks every category`);
  await page.click('#cmenu [data-c="*"]'); await page.waitForTimeout(200);
  assert((await page.$$('#cmenu .ci[aria-checked="true"]')).length === 0, `${name}: "Tümü" again clears them`);
  await page.keyboard.press('Escape'); await page.waitForTimeout(250);
  assert(!(await page.isVisible('#cmenu .ci')), `${name}: category menu closes`);
  await page.click('#t-yerler'); await page.fill('#q', 'galata kulesi'); await page.click('#body .row'); await page.waitForTimeout(500);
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
