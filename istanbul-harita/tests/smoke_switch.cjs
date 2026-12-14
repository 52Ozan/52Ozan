// Switching cities inside the page: node tests/smoke_switch.cjs http://127.0.0.1:8766/ OUT_DIR
const {chromium, devices} = require('playwright');
const [url, out = '.'] = process.argv.slice(2);
let bad = 0;
const ok = (c, m) => { console.log((c ? 'ok ' : 'FAIL ') + m); if (!c) bad++; };
(async () => {
  const b = await chromium.launch();
  for (const [name, opt] of [['desktop', {viewport: {width: 1440, height: 900}}], ['phone', devices['iPhone 13']]]) {
    const ctx = await b.newContext(opt), p = await ctx.newPage(), errs = [], urls = [];
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    p.on('response', r => { if (r.status() >= 400) errs.push(r.status() + ' ' + r.url()); urls.push(r.url()); });
    await p.goto(url); await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(4500);
    ok((await p.textContent('#cityn')) === 'İstanbul', name + ' starts in İstanbul');
    const search = async (q, want) => {
      await p.fill('#q', q); await p.waitForTimeout(400); await p.keyboard.press('Enter'); await p.waitForTimeout(3500);
      const h = await p.textContent('#body h2').catch(() => '');
      ok(h.includes(want), `${name} search "${q}" -> ${h}`);
      await p.fill('#q', ''); await p.keyboard.press('Escape');
    };
    const go = async (city, ad) => {
      await p.click('#city'); await p.waitForTimeout(300);
      await p.click(`#citym [data-city="${city}"]`);
      await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(5000);
      ok((await p.textContent('#cityn')) === ad, `${name} switched to ${ad}`);
      ok(/\d°/.test(await p.textContent('#wx')), `${name} ${ad} weather`);
    };
    await go('london', 'Londra');
    await p.screenshot({path: `${out}/switch-${name}-london.png`});
    await search('british museum', 'British Museum');
    ok(urls.some(u => u.includes('/lon/data/t/')), name + ' London detail tiles load');
    await p.screenshot({path: `${out}/switch-${name}-london-card.png`});
    await go('paris', 'Paris');
    await search('eyfel', 'Eyfel Kulesi');
    ok(urls.some(u => u.includes('/par/data/t/')), name + ' Paris detail tiles load');
    await p.screenshot({path: `${out}/switch-${name}-paris.png`});
    await go('barcelona', 'Barselona');
    await search('sagrada', 'Sagrada Família');
    ok(urls.some(u => u.includes('/bcn/data/t/')), name + ' Barcelona detail tiles load');
    await p.screenshot({path: `${out}/switch-${name}-barcelona.png`});
    await go('newyork', 'New York');
    await search('empire', 'Empire State Binası');
    ok(urls.some(u => u.includes('/nyc/data/t/')), name + ' New York detail tiles load');
    await p.screenshot({path: `${out}/switch-${name}-newyork.png`});
    await go('istanbul', 'İstanbul');
    await search('ayasofya', 'Ayasofya');
    await p.screenshot({path: `${out}/switch-${name}-istanbul.png`});
    // the last city is remembered on the next visit
    await go('london', 'Londra');
    await p.reload(); await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(2000);
    ok((await p.textContent('#cityn')) === 'Londra', name + ' remembers Londra after reload');
    ok(errs.length === 0, name + ' no errors ' + errs.slice(0, 4).join(' | '));
    await ctx.close();
  }
  await b.close();
  process.exit(bad ? 1 : 0);
})();
