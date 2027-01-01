// A phone next to the computer: pretend router -> the real program -> two browsers.
// Needs Playwright, and Linux for the second address. Run with: npm run phone (about a minute and a half)
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, mkdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
import { startRouter, macOf } from './pretend-router.js';
import { DEMO_LEARNED } from '../ui/js/sim/demo-learned.js';

const { chromium, devices } = createRequire('/')('playwright');
const shots = process.env.SHOTS, dir = mkdtempSync(join(tmpdir(), 'radar-')), exe = join(dir, 'wifi-radar'), data = join(dir, 'data'), port = 18740, url = `http://127.0.0.1:${port}/`, began = Date.now();
const step = (t) => console.log(`${((Date.now() - began) / 1000).toFixed(0).padStart(4)} s  ${t}`);
execFileSync('go', ['build', '-o', exe, '.'], { cwd: new URL('..', import.meta.url).pathname });
const router = await startRouter(); mkdirSync(data);
let text = JSON.stringify({ ...router.home, learned: DEMO_LEARNED }); router.home.devices.forEach((d, i) => { text = text.replaceAll(`"${d.id}"`, `"${macOf(i)}"`); });
writeFileSync(join(data, 'home.json'), text);
writeFileSync(join(data, 'router.json'), JSON.stringify({ kind: 'keenetic', address: `127.0.0.1:${router.port}`, user: 'admin', password: 'pretend', remember: true }));
const start = () => spawn(exe, ['-no-browser', '-port', String(port), '-data', data, '-phone-at', '127.0.0.2'], { stdio: 'ignore' });
let program = start(); await new Promise((ok) => setTimeout(ok, 700));
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), errors = [];
const open = async (options) => { const p = await (await browser.newContext(options)).newPage(); p.on('pageerror', (e) => errors.push(e.message)); return p; };
const until = (p, f, arg, ms = 25000) => p.waitForFunction(f, arg, { timeout: ms });
const computer = await open({ viewport: { width: 760, height: 640 } }), phone = await open(devices['iPhone 15']);
const shot = (p, n) => shots && p.screenshot({ path: join(shots, `${n}.png`) });
try {
  await computer.goto(`${url}?still`); await until(computer, () => window.radarApp?.live?.state?.phone);
  assert.equal(await computer.evaluate(() => radarApp.live.state.phone.on), false); await assert.rejects(fetch('http://127.0.0.2:18750/')); step('closed until asked for');
  await computer.click('#phone-open'); await until(computer, () => document.querySelector('#phone-code path').getAttribute('d') && /Waiting/.test(document.getElementById('phone-state').textContent));
  await shot(computer, 'phone-window'); const link = await computer.evaluate(() => radarApp.live.state.phone.link); step('the code is shown');

  router.walk('all', 9); await phone.goto(link); await until(phone, () => document.getElementById('pill-text').textContent === 'Live');
  await until(computer, () => /1 phone is watching/.test(document.getElementById('phone-state').textContent)); step('the phone watches, and the computer says so');
  assert.deepEqual(await phone.evaluate(() => ['setup-open', 'mode', 'phone-open', 'scenes'].filter((id) => !document.getElementById(id).hidden)), []);
  await until(phone, () => radarApp.frame?.tracks.some((t) => t.active)); await phone.waitForTimeout(2500); await shot(phone, 'phone-live'); step('a walking person appears on the phone');
  const same = []; for (let i = 0; i < 12; i++) { const [a, b] = await Promise.all([computer, phone].map((p) => p.evaluate(() => radarApp.frame?.tracks.find((t) => t.active)?.room))); if (a && b) same.push(a === b); await phone.waitForTimeout(400); }
  assert.ok(same.length > 5 && same.filter(Boolean).length / same.length > 0.7, `same room in ${same.filter(Boolean).length} of ${same.length} looks`); step(`both show the same room (${same.filter(Boolean).length} of ${same.length} looks)`);

  await computer.evaluate(async () => { const h = structuredClone(radarApp.home); h.rooms[0].name = 'Salon'; await radarApp.saveHome(h); });
  await until(phone, () => /Salon/.test(document.getElementById('room-list').textContent)); step('a renamed room arrives on the phone');

  program.kill(); await until(phone, () => /computer does not answer/.test(document.getElementById('banner').textContent)); await shot(phone, 'phone-gone'); step('program closed: the phone explains it');
  program = start(); await until(phone, () => document.getElementById('pill-text').textContent === 'Live'); step('program started again: the same link still works');

  // The computer's page renews itself after a restart, which also closes its window.
  await until(computer, () => window.radarApp?.live?.state?.phone?.on && !document.getElementById('phone').open); await computer.click('#phone-open'); await computer.click('#phone-off');
  await until(phone, () => document.getElementById('pill-text').textContent === 'No data'); await assert.rejects(fetch('http://127.0.0.2:18750/')); step('turned off: the phone sees nothing');
  await computer.click('#phone-open'); await until(phone, () => /no longer works/.test(document.getElementById('banner').textContent)); step('turned on again: the old link stays dead');
  assert.deepEqual(errors, []); step('no errors in either browser');
} catch (e) { await shot(computer, 'failed-computer'); await shot(phone, 'failed-phone'); console.error(e, errors); process.exitCode = 1; } finally { program.kill(); router.stop(); await browser.close(); process.exit(); }
