// node --test dev-dalga/test/*.test.js
const test = require('node:test'), assert = require('node:assert');
const Wave = require('../js/wave.js'), { Ride, bot, SPOTS } = require('../js/ride.js');
const tables = Object.fromEntries(Object.entries(SPOTS).map(([k, p]) => [k, Wave.build(p)]));
const run = (id, max, steer) => { const R = new Ride(tables[id], 2.3), i = {}; while (R.time < max && R.state !== 'wipe' && R.state !== 'out') { steer(R, i); R.step(1 / 120, i); assert.ok(R.pos.every(Number.isFinite) && Number.isFinite(R.speed), 'sayısal patlama'); } return R; };
const climber = lim => { let up = 0; return (R, i) => { const y = R.pos[1] / R.H; if (y < .2) up = 1; if (y > lim) up = 0; i.steer = R.time < 1.2 * Math.sqrt(R.H / 12) ? 0 : up ? -1 : .8; }; };

test('tablolar sonlu, normaller birim', () => { for (const T of Object.values(tables)) for (let i = 0; i < T.A.length; i += 4) { assert.ok(Number.isFinite(T.A[i] + T.A[i + 1] + T.A[i + 2] + T.A[i + 3])); assert.ok(Math.abs(Math.hypot(T.B[i], T.B[i + 1], T.B[i + 2]) - 1) < 1e-3); } });
test('nokta içeride mi: tüpün içi hava, duvarın arkası su', () => { const T = tables.derin; assert.equal(Wave.inside(T, .3, .45, -1.6), false); assert.equal(Wave.inside(T, -.6, .3, -1.6), true); assert.equal(Wave.inside(T, 4, .3, -1.6), false); });
for (const id of ['resif', 'derin', 'kanyon']) test(id + ': otomatik sörfçü kanala ulaşır ve tüpe girer', () => { const R = run(id, 120, (R, i) => bot(R, i)); assert.equal(R.state, 'out', R.why); assert.ok(R.stats.tube > 1); });
for (const id in SPOTS) test(id + ': hiçbir şey yapmayan düşer', () => assert.equal(run(id, 60, (R, i) => { i.steer = 0; }).state, 'wipe'));
test('dudaktan uçup inilebilir', () => { const R = run('derin', 60, climber(.75)); assert.ok(R.stats.airs >= 1, R.why); });
test('sınırsız dalga büyür', () => { const R = run('sinirsiz', 60, (R, i) => bot(R, i)); assert.ok(R.stats.maxH > 28, 'H ' + R.stats.maxH); });
