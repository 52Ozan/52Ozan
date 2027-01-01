// A pretend Keenetic router on this computer, whose devices sit in the demo
// home. Used by test/end-to-end.js to drive the real program.
import http from 'node:http';
import { createHash } from 'node:crypto';
import { DEMO_HOME } from '../ui/js/sim/homes.js';
import { PretendHome, Walker } from '../ui/js/sim/physics.js';
import { Plan } from '../ui/js/engine/plan.js';

const hash = (k, s) => createHash(k).update(s).digest('hex');
export const macOf = (i) => `02:00:00:00:00:${String(i + 10)}`;

export function startRouter(password = 'pretend') {
  const home = structuredClone(DEMO_HOME), plan = new Plan(home), sim = new PretendHome(home, { seed: 31, selfEvery: 500 }), rssi = new Map(), t0 = Date.now();
  const state = { home, plan, sim, down: false, walk(room, seed = 5) { sim.walkers = room === null ? [] : [new Walker(plan, seed, room === 'all' ? { rest: [1, 3] } : { stayIn: room, rest: [0, 0.3] })]; } };
  const clock = setInterval(() => { for (const r of sim.advance(Date.now() - t0)) rssi.set(r.id, r.rssi); }, 50);
  const server = http.createServer((q, r) => {
    if (state.down) return q.socket.destroy();
    const json = (v, code = 200, head = {}) => { r.writeHead(code, { 'content-type': 'application/json', ...head }); r.end(JSON.stringify(v)); };
    const ok = (q.headers.cookie || '').includes('sid=yes');
    if (q.url === '/auth' && q.method === 'GET') return ok ? json({}) : json({}, 401, { 'X-NDM-Challenge': 'abc', 'X-NDM-Realm': 'Pretend' });
    if (q.url === '/auth') { let b = ''; q.on('data', (c) => { b += c; }).on('end', () => { const f = JSON.parse(b); if (f.password === hash('sha256', `abc${hash('md5', `admin:Pretend:${password}`)}`)) json({}, 200, { 'set-cookie': 'sid=yes; Path=/' }); else json({}, 401); }); return; }
    if (!ok) return json({}, 401);
    if (q.url.endsWith('associations')) return json({ station: home.devices.map((d, i) => ({ mac: macOf(i), rssi: rssi.get(d.id) ?? -60 })) });
    if (q.url.endsWith('hotspot')) return json({ host: home.devices.map((d, i) => ({ mac: macOf(i), ip: '127.0.0.1', name: d.name })) });
    json({}, 404);
  });
  return new Promise((done) => server.listen(0, '127.0.0.1', () => done({ ...state, state, port: server.address().port, stop() { clearInterval(clock); server.close(); } })));
}
