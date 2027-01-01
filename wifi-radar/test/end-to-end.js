// The whole path: pretend router -> the real program -> a real browser.
// Needs Playwright. Run with: npm run e2e (about 5 minutes), or with QUICK=1 to
// leave out the walk-through (about 2 minutes).
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, statSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
import { startRouter, macOf } from './pretend-router.js';

const { chromium } = createRequire('/')('playwright');
const quick = !!process.env.QUICK, shots = process.env.SHOTS, dir = mkdtempSync(join(tmpdir(), 'radar-')), exe = join(dir, 'wifi-radar'), port = 18737, url = `http://127.0.0.1:${port}/`;
const step = (t) => console.log(`${((Date.now() - began) / 1000).toFixed(0).padStart(4)} s  ${t}`), began = Date.now();
execFileSync('go', ['build', '-o', exe, '.'], { cwd: new URL('..', import.meta.url).pathname });
const start = () => spawn(exe, ['-no-browser', '-port', String(port), '-data', join(dir, 'data')], { stdio: 'inherit' });
let program = start(); const router = await startRouter();
await new Promise((ok) => setTimeout(ok, 700));
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 780 } }); const errors = [];
page.on('pageerror', (e) => errors.push(e.message)); page.on('console', (m) => { if (m.type() === 'error' && !/ERR_CONNECTION|403|ERR_INCOMPLETE|ERR_EMPTY/.test(m.text())) errors.push(m.text()); });
const shot = (n) => shots && page.screenshot({ path: join(shots, `${n}.png`) });
const until = (f, arg, ms = 20000) => page.waitForFunction(f, arg, { timeout: ms });
try {
  // Nobody else can read it.
  assert.equal((await fetch(`${url}api/home`)).status, 403);
  await page.goto(`${url}?still`); await page.waitForSelector('#r-address'); await shot('router'); step('first start opens the router step');

  const fill = async (pass) => { await page.fill('#r-address', `127.0.0.1:${router.port}`); await page.fill('#r-user', 'admin'); await page.fill('#r-password', pass); await page.click('#setup-side button[type=submit]'); };
  await fill('wrong'); await until(() => /refused/.test(document.getElementById('setup-side').textContent)); step('a wrong password is explained');
  await fill('pretend'); await until(() => /Connected to your Keenetic/.test(document.getElementById('setup-main').textContent)); step('router make found and connected');

  await page.click('.primary'); await page.click('.starters button:nth-of-type(2)'); await until(() => document.querySelectorAll('#setup svg .room').length === 6); await shot('rooms');
  // The pretend signals belong to the demo home, so use its exact plan from here on.
  const home = structuredClone(router.home); home.router = null; home.devices = [];
  await page.evaluate(async (h) => { const s = radarApp.setup; s.home.rooms = h.rooms; s.home.doors = h.doors; s.editor.draw(); }, home);
  await page.click('.primary'); await until(() => document.querySelectorAll('.dev').length >= 8); step('the router\'s devices are listed');
  const put = async (d) => { const p = await page.evaluate(([x, y]) => { const s = document.querySelector('#setup svg'), q = new DOMPoint(x, y).matrixTransform(s.getScreenCTM()); return [q.x, q.y]; }, [d.x, d.y]); await page.mouse.click(...p); };
  await put(router.home.router);
  for (const d of router.home.devices) { await page.locator('.dev', { hasText: d.name }).click(); await put(d); }
  await until(() => /7 devices placed/.test(document.getElementById('setup-side').textContent)); await shot('devices'); step('router and seven devices placed by clicking');

  if (!quick) {
  await page.evaluate(async () => { const m = await import('/js/setup/walk.js'); Object.assign(m.TIMES, { ready: 2, still: 22, move: 2, walk: 22 }); });
  await page.click('.primary'); await page.click('.lead .primary'); let at = null;
  for (let over = false; !over;) {
    const s = await page.evaluate(() => ({ title: document.querySelector('.walking h3')?.textContent, over: !document.querySelector('.walking') })); over = s.over;
    if (s.title !== at) { at = s.title; const i = router.home.rooms.findIndex((r) => at?.endsWith(`: ${r.name}`)); router.walk(i < 0 ? null : i, 50 + i); if (i === 1) await shot('walk'); }
    await new Promise((ok) => setTimeout(ok, 150));
  }
  const result = await page.textContent('.lead h3'); await shot('result'); step(`walk-through done: ${result}`);
  } else await page.click('.primary');
  await page.click('#setup-foot .primary'); await until(() => document.getElementById('setup').hidden);
  const saved = JSON.parse(readFileSync(join(dir, 'data', 'home.json'))); assert.equal(saved.devices.filter((d) => d.x !== undefined).length, 7); if (!quick) assert.equal(Object.keys(saved.learned.rooms).length, 6);
  for (const f of readdirSync(join(dir, 'data'))) assert.equal(statSync(join(dir, 'data', f)).mode & 0o777, 0o600);
  assert.ok(!readFileSync(join(dir, 'data', 'router.json'), 'utf8').includes('pretend'), 'the password must not be saved unasked'); step('saved for the owner only, without the password');

  router.walk(null); await until(() => radarApp.frame.state === 'quiet', null, 40000); step('quiet home is quiet');
  let right = 0, seen = 0, looks = 0; router.walk('all', 9); const past = [];
  for (const end = Date.now() + 40000; Date.now() < end;) {
    past.push(router.sim.walkers[0].room); if (past.length > 6) past.shift();
    const a = await page.evaluate(() => radarApp.frame.tracks.find((t) => t.active)?.room); looks++; if (a) { seen++; if (a === past[0]) right++; }
    await new Promise((ok) => setTimeout(ok, 500));
  }
  await shot('live'); step(`walker seen ${Math.round(100 * seen / looks)}% of the time, right room ${Math.round(100 * right / seen)}%`); assert.ok(seen / looks > 0.5 && right / seen > 0.5);
  assert.equal(await page.textContent('#pill-text'), 'Live');

  router.state.down = true; await until(() => document.getElementById('pill-text').textContent === 'No data' && !radarApp.frame.tracks.some((t) => t.active), null, 30000); await shot('down'); step('router off: shown as no data');
  router.state.down = false; await until(() => document.getElementById('pill-text').textContent === 'Live', null, 30000); step('router back: live again by itself');
  program.kill(); await until(() => /not running/.test(document.getElementById('banner').textContent)); step('program closed: explained');
  program = start(); await until(() => window.radarApp?.home?.rooms.length === 6 && radarApp.live.up, null, 30000); await until(() => document.getElementById('pill-text').textContent === 'No router'); await page.click('#banner button'); assert.equal(await page.inputValue('#r-address'), `127.0.0.1:${router.port}`); await page.fill('#r-password', 'pretend'); await page.click('#setup-side button[type=submit]'); await until(() => /Connected to your Keenetic/.test(document.getElementById('setup-main').textContent)); step('program started again: home still there, asks for the password once');
  assert.deepEqual(errors, []); step('no errors in the browser');
} catch (e) { await shot('failed'); console.error(e, errors); process.exitCode = 1; } finally { program.kill(); router.stop(); await browser.close(); process.exit(); }
