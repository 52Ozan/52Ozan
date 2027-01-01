// The setup screens: router, rooms, devices, walk-through.

import { STARTERS } from '../sim/homes.js';
import { suggestDoors } from '../engine/plan.js';
import { Editor, keepDoors } from './editor.js';
import { Walk } from './walk.js';
import { listWords } from '../hud.js';

const STEPS = [['router', 'Router'], ['rooms', 'Rooms'], ['devices', 'Devices'], ['walk', 'Walk']];
const KINDS = { tv: 'TV', computer: 'Computer', printer: 'Printer', speaker: 'Speaker', light: 'Lamp', console: 'Game console', plug: 'Plug or appliance', phone: 'Phone or tablet', other: 'Something else' };
const HEIGHTS = { 0.3: 'Near the floor', 0.8: 'On a table', 1.8: 'High up' };
const MAKES = { openwrt: 'OpenWrt', asus: 'ASUS', keenetic: 'Keenetic', fritz: 'FRITZ!Box', unifi: 'UniFi', mikrotik: 'MikroTik', zte: 'ZTE' };
const ACTIONS = { 'Walk again': 'walk', 'Start the walk': 'walk', 'Add devices': 'devices', 'Connect the router': 'router' };

const h = (tag, props = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) if (k.startsWith('on')) n.addEventListener(k.slice(2), v); else if (k in n && k !== 'list' && k !== 'role') n[k] = v; else n.setAttribute(k, v);
  n.append(...kids.flat().filter((c) => c !== null && c !== undefined && c !== false)); return n;
};
const field = (id, label, input) => h('label', { class: 'field', htmlFor: id }, h('span', {}, label), Object.assign(input, { id }));
const pick = (options, value, on) => h('select', { onchange: (e) => on(e.target.value) }, Object.entries(options).map(([v, t]) => h('option', { value: v, selected: String(v) === String(value) }, t)));

/** Guesses what a device is from its name. */
export function guessKind(name) {
  const n = name.toLowerCase();
  const rules = { tv: /tv|bravia|chromecast|roku|shield|firestick|fire tv/, console: /playstation|ps[45]|xbox|switch|nintendo/, printer: /print|epson|canon|brother|hp[- ]?\w*\d|laserjet|deskjet/, speaker: /echo|sonos|homepod|speaker|nest|google-home|alexa/, light: /light|lamp|bulb|hue|yeelight|wiz|tradfri/, phone: /phone|ipad|galaxy|android|redmi|pixel|tablet|-sm-/, computer: /computer|laptop|desktop|macbook|imac|-pc|pc-|thinkpad|surface/, plug: /plug|socket|tapo|shelly|sonoff|tasmota|washer|dish|fridge|vacuum|camera|cam|esp/ };
  return Object.entries(rules).find(([, r]) => r.test(n))?.[0] || 'other';
}

export class Setup {
  constructor(app) { this.app = app; this.root = document.getElementById('setup'); this.step_ = 'rooms'; }

  open(action) {
    const { app } = this; this.demo = app.source.kind === 'demo';
    this.home = structuredClone(app.home); this.home.doors ||= suggestDoors(this.home.rooms); this.undo = []; this.before = JSON.stringify(this.home);
    this.root.hidden = false; document.body.classList.add('setup');
    if (app.live) app.live.onstatus = () => { if (!this.root.hidden) this.#refresh(); };
    this.#go(ACTIONS[action] || (this.demo || app.live?.state?.router.state === 'ok' ? (this.home.rooms.length ? 'devices' : 'rooms') : 'router'));
  }

  async close() {
    if (this.walk && !this.walk.over) this.#stopWalk();
    await this.#save(); this.root.hidden = true; document.body.classList.remove('setup'); this.root.replaceChildren();
  }

  async #save() {
    const now = JSON.stringify(this.home); if (now === this.before) return true;
    try { await this.app.saveHome(structuredClone(this.home)); this.before = now; return true; } catch (e) { this.#say(e.message, true); return false; }
  }
  #say(text, bad) { const n = this.root.querySelector('#say'); if (n) { n.textContent = text; n.classList.toggle('bad', !!bad); } }
  #changed() { const now = JSON.stringify(this.home); if (this.undo[this.undo.length - 1] !== this.last && this.last) this.undo.push(this.last); this.last = now; this.#side(); }

  async #go(step) {
    if (this.walk && !this.walk.over && step !== 'walk') this.#stopWalk();
    if (!(await this.#save())) return;
    this.step_ = step; this.picked = null; this.last = JSON.stringify(this.home);
    const i = STEPS.findIndex(([id]) => id === step), next = STEPS[i + 1];
    this.main = h('div', { id: 'setup-main' }); this.side = h('div', { id: 'setup-side' });
    this.nextButton = h('button', { type: 'button', class: 'primary', onclick: () => (next ? this.#go(next[0]) : this.close()) }, next ? `Next: ${next[1].toLowerCase()}` : 'Watch the radar');
    this.root.replaceChildren(
      h('div', { id: 'setup-top' }, h('h2', {}, 'Set up'), h('nav', { 'aria-label': 'Setup steps' }, STEPS.map(([id, name], n) => h('button', { type: 'button', 'aria-current': id === step ? 'step' : 'false', onclick: () => this.#go(id) }, h('i', {}, String(n + 1)), name))), h('button', { type: 'button', class: 'quiet', onclick: () => this.close() }, 'Close')),
      h('div', { id: 'setup-body', class: step }, this.main, this.side),
      h('div', { id: 'setup-foot' }, h('p', { id: 'say', role: 'status' }), this.nextButton));
    if (step === 'rooms' || step === 'devices') {
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.setAttribute('aria-label', 'Floor plan'); this.floors = h('div', { class: 'floors' });
      this.main.append(this.floors, svg);
      this.editor = new Editor(svg, { change: () => this.#changed(), select: (id) => { this.picked = id; this.#side(); }, place: (x, y) => this.#place(x, y) });
      this.editor.home = this.home; this.editor.mode = step; this.editor.floor = this.home.rooms.some((r) => r.floor === this.floor) ? this.floor : 0; this.editor.draw();
    } else this.editor = null;
    this.#side(); if (step === 'walk') this.#walkScreen();
  }
  #refresh() { if (this.step_ === 'devices' || (this.step_ === 'router' && !this.side.querySelector('form')?.contains(document.activeElement))) this.#side(); }

  #side() {
    if (this.step_ === 'router') this.#routerSide(); else if (this.step_ === 'rooms') this.#roomsSide(); else if (this.step_ === 'devices') this.#devicesSide();
    if (this.editor) this.#floorTabs();
  }

  #floorTabs() {
    const list = [...new Set([0, ...this.home.rooms.map((r) => r.floor), this.editor.floor])].sort();
    const show = (f) => { this.floor = this.editor.floor = f; this.editor.draw(); this.#side(); };
    this.floors.replaceChildren(...(list.length > 1 || this.step_ === 'rooms' ? list.map((f) => h('button', { type: 'button', 'aria-pressed': String(f === this.editor.floor), onclick: () => show(f) }, `Floor ${f + 1}`)) : []),
      ...(this.step_ === 'rooms' && list.length < 4 ? [h('button', { type: 'button', onclick: () => show(Math.max(...list) + 1) }, 'Add a floor')] : []));
  }

  // ---- Router ----
  #routerSide() {
    const { side, app } = this;
    if (this.demo) { this.main.replaceChildren(h('div', { class: 'lead' }, h('h3', {}, 'The demo has a pretend router'), h('p', {}, app.canGoLive ? 'Choose “Go live” on the main screen to connect your own.' : 'The program on your computer connects to your own router here. Everything after this step works the same way in the demo, so feel free to try it.'))); side.replaceChildren(); return; }
    const s = app.live.state, r = s?.router, found = r?.found, self = s?.self;
    const lead = h('div', { class: 'lead' }, h('h3', {}, r?.state === 'ok' ? `Connected to your ${r.name}` : 'Connect your router'),
      h('p', {}, r?.state === 'ok' ? `It hears ${s.stations.length} ${s.stations.length === 1 ? 'device' : 'devices'} on Wi-Fi.` : 'Your router knows how strongly it hears each device. Those signals show where somebody moves. Use the login for the router’s own settings page, often printed on its label. It stays on this computer.'),
      h('p', { class: self?.ok ? 'good' : 'note' }, self?.ok ? `This computer’s own signal works too: ${self.rssi} dBm.` : self?.message || 'This computer is not on Wi-Fi, so it does not add a signal of its own. That is fine when the router lists other devices.'));
    if (r?.state !== 'ok' && found && !found.kind) lead.append(h('p', { class: 'warn' }, `The router at ${found.address}${found.name ? ` (“${found.name}”)` : ''} is not one of the supported makes: ${listWords(Object.values(MAKES))}. Without it, the radar has only this computer’s signal: it notices movement but cannot tell the room.`));
    this.main.replaceChildren(lead);
    if (r?.state === 'ok') { side.replaceChildren(h('button', { type: 'button', onclick: async () => { await app.live.forgetRouter(); } }, 'Disconnect and forget')); return; }
    const old = side.querySelector('form'), was = old ? Object.fromEntries(new FormData(old)) : {};
    const kind = was.kind ?? (r?.kind || found?.kind || ''), busy = r?.state === 'connecting' || this.connecting;
    side.replaceChildren(h('form', { onsubmit: (e) => this.#connect(e) },
      field('r-kind', 'Make', Object.assign(pick({ '': 'Find out by itself', ...MAKES }, kind, () => {}), { name: 'kind' })),
      field('r-address', 'Address', h('input', { name: 'address', value: was.address ?? (r?.address || found?.address || ''), placeholder: '192.168.1.1', required: true, autocomplete: 'off', spellcheck: false })),
      field('r-user', 'User name', h('input', { name: 'user', value: was.user ?? (r?.user || found?.user || ''), autocomplete: 'off', spellcheck: false })),
      field('r-password', 'Password', h('input', { name: 'password', type: 'password', value: was.password ?? '', autocomplete: 'off' })),
      h('label', { class: 'check' }, h('input', { type: 'checkbox', name: 'remember', checked: was.remember === 'on' }), 'Remember the password on this computer'),
      h('button', { type: 'submit', class: 'primary', disabled: busy }, busy ? 'Connecting…' : 'Connect'), h('p', { class: 'bad' }, this.routerError || (r?.state === 'password' || r?.state === 'error' ? r.message : ''))));
  }
  async #connect(e) {
    e.preventDefault(); const f = new FormData(e.target); this.connecting = true; this.routerError = ''; this.#routerSide();
    try { const r = await this.app.live.connectRouter({ kind: f.get('kind'), address: f.get('address').trim(), user: f.get('user').trim(), password: f.get('password'), remember: f.get('remember') === 'on' }); this.routerError = r.error || ''; } catch (err) { this.routerError = err.message; }
    this.connecting = false; if (this.step_ === 'router') this.#routerSide();
  }

  // ---- Rooms ----
  #roomsSide() {
    const { home, side } = this, r = home.rooms.find((o) => o.id === this.picked), done = () => { keepDoors(home); this.editor.draw(); this.#changed(); };
    const size = (k, label) => field(`room-${k}`, label, h('input', { type: 'number', min: 1, max: 30, step: 0.25, value: r[k], onchange: (e) => { const v = Number(e.target.value); if (v >= 1 && v <= 30) { r[k] = v; done(); } } }));
    side.replaceChildren(...(r ? [h('h3', {}, 'Room'), field('room-name', 'Name', h('input', { value: r.name, maxLength: 30, onchange: (e) => { r.name = e.target.value.trim() || r.name; done(); } })), h('div', { class: 'pair' }, size('w', 'Width, m'), size('d', 'Length, m')), h('button', { type: 'button', onclick: () => { home.rooms = home.rooms.filter((o) => o !== r); this.picked = this.editor.selected = null; done(); } }, 'Delete this room')]
      : [h('h3', {}, home.rooms.length ? 'Draw your home from above' : 'Start from a plan close to yours'), h('p', {}, home.rooms.length ? 'Drag rooms into place and pull their corners. Rough sizes are fine. Green marks are doors: click one to remove or add it.' : 'You can change everything afterwards.')]),
    h('div', { class: 'row' }, h('button', { type: 'button', class: home.rooms.length ? '' : 'quiet', onclick: () => this.#addRoom() }, 'Add a room'), h('button', { type: 'button', disabled: !this.undo.length, onclick: () => this.#undo() }, 'Undo')),
    !r && h('div', { class: 'starters' }, home.rooms.length ? h('p', {}, 'Start over from a plan:') : null, Object.keys(STARTERS).map((k) => h('button', { type: 'button', onclick: () => { home.rooms = structuredClone(STARTERS[k]); home.doors = suggestDoors(home.rooms); home.router = null; home.devices = home.devices.map(({ x, y, ...d }) => d); home.learned = null; this.editor.floor = 0; done(); } }, k.replace('-', ' ')))));
  }
  #addRoom() {
    const { home, editor } = this, here = home.rooms.filter((r) => r.floor === editor.floor), x = here.length ? Math.max(...here.map((r) => r.x + r.w)) : 0, n = home.rooms.length + 1;
    const room = { id: `r${Date.now().toString(36)}`, name: `Room ${n}`, floor: editor.floor, x, y: here.length ? Math.min(...here.map((r) => r.y)) : 0, w: 3, d: 3 };
    home.rooms.push(room); for (const o of here) { const d = suggestDoors([o, room])[0]; if (d) { home.doors.push(d); break; } }
    this.picked = editor.selected = room.id; editor.draw(); this.#changed();
  }
  #undo() { const was = this.undo.pop(); if (!was) return; this.home = JSON.parse(was); this.last = was; this.editor.home = this.home; this.picked = this.editor.selected = null; this.editor.draw(); this.#side(); }

  // ---- Devices ----
  #devicesSide() {
    const { home, side } = this, stations = this.app.source.stations?.() || [], placed = home.devices.filter((d) => Number.isFinite(d.x));
    for (const s of stations) if (!home.devices.some((d) => d.id === s.id)) home.devices.push({ id: s.id, name: s.name, kind: s.kind || guessKind(s.name), z: 0.8, floor: 0 });
    if (!this.picked && !home.router) this.picked = this.editor.selected = 'router';
    const sel = this.picked === 'router' ? home.router || {} : home.devices.find((d) => d.id === this.picked), live = new Map(stations.map((s) => [s.id, s.rssi]));
    const row = (id, name, on, note) => h('button', { type: 'button', class: `dev${on ? ' placed' : ''}`, 'aria-pressed': String(this.picked === id), onclick: () => { this.picked = this.editor.selected = id; const o = id === 'router' ? home.router : home.devices.find((d) => d.id === id); if (Number.isFinite(o?.x)) this.editor.floor = o.floor; this.editor.draw(); this.#side(); } }, h('b', {}, name), h('span', {}, note));
    const list = home.devices.filter((d) => live.has(d.id) || Number.isFinite(d.x)), focus = document.activeElement?.id;
    if (focus && side.contains(document.activeElement) && /^(dev-)/.test(focus)) return; // typing
    side.replaceChildren(
      h('h3', {}, sel && !Number.isFinite(sel.x) ? `Click where the ${this.picked === 'router' ? 'router' : `“${sel.name}”`} stands` : 'Place things that stay put'),
      h('p', {}, sel && !Number.isFinite(sel.x) ? 'You can drag it later.' : 'TV, printer, speaker, lamps, plugs. Leave out phones and anything you carry around.'),
      h('div', { class: 'devs' }, row('router', 'Router', !!home.router, home.router ? 'placed' : 'place first'), list.map((d) => { const v = live.get(d.id); return row(d.id, d.name, Number.isFinite(d.x), `${Number.isFinite(v) ? `${Math.round(v)} dBm, ` : live.has(d.id) ? '' : 'silent, '}${Number.isFinite(d.x) ? 'placed' : 'not placed'}`); })),
      h('p', { class: placed.length >= 6 ? 'good' : 'note' }, placed.length >= 6 ? `${placed.length} devices placed. That is enough to tell rooms apart.` : `${placed.length} placed. ${placed.length < 3 ? 'At least three are needed to tell where somebody is; six work much better.' : 'Six or more work much better.'}`),
      sel && Number.isFinite(sel.x) ? h('div', { class: 'edit' }, this.picked !== 'router' && field('dev-name', 'Name', h('input', { value: sel.name, maxLength: 30, onchange: (e) => { sel.name = e.target.value.trim() || sel.name; this.editor.draw(); e.target.blur(); this.#changed(); } })), this.picked !== 'router' && field('dev-kind', 'Looks like', pick(KINDS, sel.kind, (v) => { sel.kind = v; document.activeElement.blur(); this.#changed(); })), field('dev-height', 'Height', pick(HEIGHTS, Object.keys(HEIGHTS).sort((a, b) => Math.abs(a - (sel.z ?? 0.8)) - Math.abs(b - (sel.z ?? 0.8)))[0], (v) => { sel.z = Number(v); document.activeElement.blur(); this.#changed(); })), this.picked !== 'router' && h('button', { type: 'button', onclick: () => { delete sel.x; delete sel.y; this.editor.draw(); this.#changed(); } }, 'Take it off the plan')) : null);
  }
  #place(x, y) {
    const { home } = this, id = this.picked || (!home.router ? 'router' : null); if (!id) return;
    const at = { x, y, floor: this.editor.floor };
    if (id === 'router') home.router = { z: 0.8, ...home.router, ...at }; else { const d = home.devices.find((o) => o.id === id); if (!d || Number.isFinite(d.x)) return; Object.assign(d, at); }
    this.picked = this.editor.selected = id; this.editor.draw(); this.#changed();
  }

  // ---- Walk ----
  #walkScreen(result) {
    const { home } = this, placed = home.devices.filter((d) => Number.isFinite(d.x)).length, min = Math.ceil((63 + home.rooms.length * 68) / 60), t = result || home.learned?.test;
    const why = !home.rooms.length ? 'Draw your rooms first.' : !home.router ? 'Place the router first.' : placed < 3 ? 'Place at least three devices first.' : null;
    const bars = t && h('ul', { class: 'result' }, home.rooms.filter((r) => r.id in t.rooms).map((r) => h('li', {}, h('b', {}, r.name), h('span', {}, `${Math.round(t.rooms[r.id] * 100)}%`), h('div', { class: 'bar' }, h('i', { style: `width:${Math.round(t.rooms[r.id] * 100)}%` })), t.confused?.[r.id] ? h('small', {}, `often taken for ${home.rooms.find((o) => o.id === t.confused[r.id])?.name}`) : null)));
    this.main.replaceChildren(h('div', { class: 'lead' }, t ? h('h3', {}, `The right room in ${Math.round(t.overall * 100)}% of the checks`) : h('h3', {}, 'Walk through your home once'),
      h('p', {}, t ? `The walk was checked against parts of itself that were left out of learning.${t.overall < 0.6 ? ' More placed devices would help most.' : ''}` : 'This teaches the radar how each room changes the signals. First everybody keeps still for 45 seconds, then one person walks around each room for a minute. The computer says aloud where to go, so turn the sound up.'), bars || '',
      why ? h('p', { class: 'warn' }, why) : h('button', { type: 'button', class: t ? '' : 'primary', onclick: () => this.#startWalk() }, t ? 'Walk again' : `Start, about ${min} minutes`)));
    this.side.replaceChildren();
  }

  #startWalk() {
    const { app, home } = this, big = h('strong', { id: 'count' }), what = h('h3', { 'aria-live': 'assertive' }), sub = h('p'), next = h('p', { class: 'note' }), bar = h('i'), list = h('ol', { class: 'plan' }, ['Keep still', ...home.rooms.map((r) => r.name)].map((n) => h('li', {}, n)));
    try { this.audio ||= new AudioContext(); this.audio.resume(); } catch { /* no sound */ }
    this.main.replaceChildren(h('div', { class: 'walking' }, big, what, sub, h('div', { class: 'bar' }, bar), next, h('button', { type: 'button', onclick: () => { this.#stopWalk(); this.#walkScreen(); } }, 'Stop'))); this.side.replaceChildren(list);
    const text = { ready: () => ['Get ready', 'Sit down or leave the home. Pets too, if you can.'], still: () => ['Keep still', 'Nobody moves until the next call.'], move: (p) => [`Go to: ${p.room.name}`, 'The minute starts when you are there.'], walk: (p) => [`Walk around: ${p.room.name}`, 'Cover the whole room at a normal pace.'] };
    app.setHome({ ...structuredClone(home), learned: null });
    let last = null;
    this.walk = new Walk(home, {
      phase: (p, rest) => {
        const [a, b] = text[p.kind](p); what.textContent = a; sub.textContent = b; next.textContent = rest[0] ? `Then: ${text[rest[0].kind](rest[0])[0].toLowerCase().replace(/: (.*)/, (_, n) => `: ${rest[0].room?.name || n}`)}` : 'This is the last room.';
        [...list.children].forEach((li, i) => { const at = p.room ? home.rooms.indexOf(p.room) + 1 : 0; li.className = i < at ? 'done' : i === at ? 'now' : ''; });
        if (this.demo) app.source.walkIn(p.room ? home.rooms.indexOf(p.room) : null); else this.#speak(a, p.kind === 'walk' || p.kind === 'still');
      },
      tick: (left, p) => { const n = Math.ceil(left); if (n === last) return; last = n; big.textContent = String(n); bar.style.width = `${100 - (left / p.s) * 100}%`; if (!this.demo && n <= 3 && n > 0) this.#beep(520, 0.08); },
      done: (r) => { this.#endDemo(); home.learned = r; this.#speak('All done. Thank you.', true); this.#save().then(() => { if (this.step_ === 'walk') this.#walkScreen(r.test); }); },
      failed: (t) => { this.#endDemo(); app.setHome(structuredClone(home)); this.#walkScreen(); this.#say(t, true); },
    });
    if (this.demo) { app.source.walkIn(null); app.source.speed = 12; }
  }
  #endDemo() { if (this.demo) { this.app.source.speed = 1; this.app.source.setScene(this.app.source.scene); } }
  #stopWalk() { this.walk?.stop(); this.#endDemo(); this.app.setHome(structuredClone(this.home)); speechSynthesis?.cancel?.(); }
  step(now) { if (this.walk && !this.walk.over) this.walk.step(now, this.app.radar); }

  #beep(hz, s) { const a = this.audio; if (!a) return; const o = a.createOscillator(), g = a.createGain(); o.frequency.value = hz; g.gain.setValueAtTime(0.15, a.currentTime); g.gain.exponentialRampToValueAtTime(0.001, a.currentTime + s); o.connect(g).connect(a.destination); o.start(); o.stop(a.currentTime + s); }
  #speak(text, tone) { if (this.demo) return; if (tone) this.#beep(880, 0.35); try { speechSynthesis.cancel(); speechSynthesis.speak(Object.assign(new SpeechSynthesisUtterance(text), { lang: 'en', rate: 0.95 })); } catch { /* text and tones remain */ } }
}
