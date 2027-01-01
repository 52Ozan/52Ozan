import test from 'node:test';
import assert from 'node:assert/strict';
import { Radar, TICK_MS, honest } from '../ui/js/engine/radar.js';
import { Path } from '../ui/js/engine/paths.js';
import { outdated, layoutKey, selfTest } from '../ui/js/engine/learn.js';
import { DEMO_HOME } from '../ui/js/sim/homes.js';
import { walkThrough, score } from './helpers.js';
import { trial, available } from './recording.js';

const percent = (v) => `${Math.round(v * 100)}%`;
const learned = walkThrough(DEMO_HOME, { seed: 31 });

test('one walker: noticed, and placed in the right room far above chance', (t) => {
  const r = score(learned.home, { world: 31, seed: 36, minutes: 5 });
  t.diagnostic(`noticed ${percent(r.detected)}, right room ${percent(r.rightRoom)}, typical error ${r.medianError.toFixed(2)} m`);
  assert.ok(r.detected > 0.7 && r.rightRoom > 0.65 && r.medianError < 2);
});

test('the certainty shown never claims more than was measured', () => {
  for (let v = 0, last = -1; v <= 1.0001; v += 0.01) { const h = honest(Math.min(1, v)); assert.ok(h >= last && h <= 0.93 + 1e-9); last = h; }
  assert.ok(Math.abs(honest(0.85) - 0.68) < 1e-9);
});

test('an empty home stays quiet', (t) => {
  const r = score(learned.home, { world: 31, walkers: 0, minutes: 6 });
  t.diagnostic(`something shown ${percent(r.falseAlarm)} of the time`);
  assert.ok(r.falseAlarm < 0.05);
});

test('works before the walk-through, from geometry alone', () => {
  const r = score(DEMO_HOME, { world: 31, seed: 36, minutes: 4 });
  assert.ok(r.rightRoom > 0.5 && r.detected > 0.6);
});

test('a second figure is rare when only one person moves', () => {
  const r = score(learned.home, { world: 31, seed: 37, minutes: 5 });
  assert.ok(r.extraShown < 0.15, percent(r.extraShown));
});

test('the self-test rates a good walk-through well and a meaningless one badly', () => {
  assert.ok(learned.test.overall > 0.7);
  let s = 1;
  const noise = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const rows = () => Array.from({ length: 120 }, () => ({ a: noise(), b: noise() }));
  const r = selfTest({ one: rows(), two: rows(), three: rows(), four: rows() });
  assert.ok(r.overall < 0.55, percent(r.overall));
});

test('silence from the router is shown as no data, never as a quiet home', () => {
  const radar = new Radar(DEMO_HOME);
  let t = 0;
  for (; t < 20_000; t += TICK_MS) { radar.push(DEMO_HOME.devices.map((d) => ({ t, id: d.id, rssi: -50 - (t % 1000 ? 1 : 0) }))); radar.step(t); }
  assert.notEqual(radar.step(t).state, 'nodata');
  t += 15_000;
  const frame = radar.step(t);
  assert.equal(frame.state, 'nodata');
  assert.ok(frame.paths.every((p) => !p.fresh) && frame.tracks.every((k) => !k.active));
});

test('a reading frozen by the router loses its say', () => {
  const path = new Path('tv', { m: -0.5, s: 0.4, run: 4000 });
  for (let t = 0; t < 10_000; t += 500) path.push(t, -50 - ((t / 500) % 2));
  assert.equal(path.look(9_600).trust, 1);
  for (let t = 10_000; t < 80_000; t += 500) path.push(t, -50);
  assert.ok(path.look(79_600).trust < 0.1);
});

test('nonsense readings are ignored', () => {
  const path = new Path('tv');
  assert.equal(path.push(1, 0), false);
  assert.equal(path.push(2, NaN), false);
  assert.equal(path.push(3, 127), false);
  assert.equal(path.push(4, -55), true);
  assert.equal(path.push(4, -56), false);
});

test('moving a device or a room after the walk-through is noticed', () => {
  const home = structuredClone(learned.home);
  assert.deepEqual(outdated(home), []);
  home.devices[1].x += 1;
  assert.deepEqual(outdated(home), [home.devices[1].id]);
  home.rooms[0].w += 1;
  assert.ok(outdated(home).includes('rooms'));
  assert.deepEqual(outdated({ ...home, learned: null }), []);
  assert.ok(layoutKey(home).rooms.includes('living'));
});

test('a home with nothing placed yet does not crash', () => {
  for (const home of [{ rooms: [] }, { rooms: DEMO_HOME.rooms }, { rooms: [], router: DEMO_HOME.router, devices: DEMO_HOME.devices }]) {
    const radar = new Radar(home);
    radar.push([{ t: 1, id: 'self', rssi: -40 }]);
    assert.ok(['nodata', 'learning'].includes(radar.step(500).state));
  }
});

test('real recordings: a walker in a basement, learned on one walk and tested on another', { skip: !available() && 'set RTI to a copy of github.com/npatwari/rti/basement' }, (t) => {
  const runs = [0, 4, 8].map((router) => trial({ router, channel: 2 }));
  const avg = (k) => runs.reduce((a, r) => a + r[k], 0) / runs.length;
  t.diagnostic(`noticed ${percent(avg('detected'))}, right part ${percent(avg('rightRoom'))} of five, typical error ${avg('medianError').toFixed(2)} m, shown while empty ${percent(avg('falseAlarm'))}`);
  assert.ok(avg('detected') > 0.9 && avg('rightRoom') > 0.65 && avg('medianError') < 1.7);
});
