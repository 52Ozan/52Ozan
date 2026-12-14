// history notes button: place, card, closing, "Haritada gör", the other city
const {chromium, devices} = require('playwright');
// node tests/smoke_history.cjs http://127.0.0.1:8766/ OUT_DIR
const [url = 'http://127.0.0.1:8766/', out = '.'] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(); let bad = 0;
  const ok = (c, m) => { console.log((c ? 'ok ' : 'FAIL ') + m); if (!c) bad++; };
  const runs = [['desk', {viewport: {width: 1440, height: 900}}], ['phone', devices['iPhone 13']], ['dark', {viewport: {width: 1440, height: 900}, colorScheme: 'dark'}]];
  for (const [name, opt] of runs) {
    const ctx = await b.newContext(opt), p = await ctx.newPage(), errs = [];
    p.on('pageerror', e => errs.push(e.message)); p.on('console', m => m.type() === 'error' && errs.push(m.text()));
    await p.goto(url); await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(4500);
    const bb = n => p.$eval(n, e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top]; });
    const wx = await bb('#wx'), hi = await bb('#hist'), mo = await bb('#mode');
    ok(wx[1] < hi[0] && hi[1] < mo[0] && Math.abs(wx[2] - hi[2]) < 2, `${name} button between weather and map/satellite ${JSON.stringify([wx, hi, mo].map(r => r.map(Math.round)))}`);
    await p.click('#hist'); await p.waitForTimeout(350);
    ok(await p.isVisible('#histp') && (await p.$$('#histp .hi')).length === 13, name + ' card opens with 13 İstanbul notes');
    await p.screenshot({path: `${out}/hist-${name}-ist.png`});
    await p.mouse.click(opt.viewport ? 900 : 200, opt.viewport ? 500 : 300); await p.waitForTimeout(300);
    ok(await p.$eval('#histp', e => e.hidden), name + ' tapping the map closes it');
    await p.click('#hist'); await p.waitForTimeout(300);
    await p.click('#histp [data-poi="galata-kulesi"]'); await p.waitForTimeout(2500);
    ok((await p.textContent('#body h2')).includes('Galata Kulesi'), name + ' "Haritada gör" opens Galata Kulesi');
    await p.click('[data-act=close]'); await p.waitForTimeout(300);
    await p.click('#city'); await p.waitForTimeout(300); await p.click('#citym [data-city="london"]');
    await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(3500);
    await p.click('#hist'); await p.waitForTimeout(350);
    ok((await p.textContent('#histp .hh b')) === 'Londra' && (await p.$$('#histp .hi')).length === 13, name + ' London has its own notes');
    await p.screenshot({path: `${out}/hist-${name}-lon.png`});
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    await p.click('#city'); await p.waitForTimeout(300); await p.click('#citym [data-city="paris"]');
    await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(3500);
    await p.click('#hist'); await p.waitForTimeout(350);
    ok((await p.textContent('#histp .hh b')) === 'Paris' && (await p.$$('#histp .hi')).length === 14, name + ' Paris has its own notes');
    await p.screenshot({path: `${out}/hist-${name}-par.png`});
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    await p.click('#city'); await p.waitForTimeout(300); await p.click('#citym [data-city="barcelona"]');
    await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(3500);
    await p.click('#hist'); await p.waitForTimeout(350);
    ok((await p.textContent('#histp .hh b')) === 'Barselona' && (await p.$$('#histp .hi')).length === 14, name + ' Barcelona has its own notes');
    await p.screenshot({path: `${out}/hist-${name}-bcn.png`});
    await p.keyboard.press('Escape'); await p.waitForTimeout(200);
    await p.click('#city'); await p.waitForTimeout(300); await p.click('#citym [data-city="newyork"]');
    await p.waitForSelector('#load.hide', {state: 'attached', timeout: 60000}); await p.waitForTimeout(3500);
    await p.click('#hist'); await p.waitForTimeout(350);
    ok((await p.textContent('#histp .hh b')) === 'New York' && (await p.$$('#histp .hi')).length === 14, name + ' New York has its own notes');
    await p.screenshot({path: `${out}/hist-${name}-nyc.png`});
    ok(errs.length === 0, name + ' no errors ' + errs.slice(0, 3).join(' | '));
    await ctx.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
