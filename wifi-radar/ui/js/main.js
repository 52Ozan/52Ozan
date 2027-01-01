// Starts the app, switches between live and demo, and runs the engine twice a second.

import { Radar, TICK_MS } from './engine/radar.js';
import { outdated } from './engine/learn.js';
import { DEMO_HOME } from './sim/homes.js';
import { DEMO_LEARNED } from './sim/demo-learned.js';
import { DemoSource, SCENES } from './source/demo.js';
import { LiveSource } from './source/live.js';
import { Hud } from './hud.js';
import { Setup } from './setup/setup.js';
import { PhoneWindow } from './phone.js';

const $ = (id) => document.getElementById(id);
const params = new URLSearchParams(location.search);
// The program writes its key into the page. A phone only watches, and brings the key in its link.
const given = document.querySelector('meta[name="radar-key"]').content, phone = given === 'phone', key = phone ? params.get('k') || 'none' : given;
const NO_HOME = { version: 1, rooms: [], doors: [], router: null, devices: [], learned: null };
const store = { get: (k) => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, v); } catch { /* private window */ } } };

class App {
  live = key ? new LiveSource(key, phone) : null;
  canGoLive = !!key && !phone;
  source = null; radar = null; home = null; frame = null; view = null;
  store = store;

  async start() {
    this.hud = new Hud();
    for (const [id, s] of Object.entries(SCENES)) $('scene').add(new Option(s.name, id));
    $('scene').onchange = () => this.source.setScene?.($('scene').value);
    $('truth').onclick = () => { this.truth = !this.truth; $('truth').setAttribute('aria-pressed', this.truth); if (!this.truth) this.view?.showTruth([]); };
    $('mode').onclick = () => this.use(this.source.kind === 'demo' ? 'live' : 'demo');
    $('setup-open').onclick = () => this.setup.open(); $('setup-open').hidden = phone;
    if (this.canGoLive) { const w = new PhoneWindow(this.live); $('phone-open').onclick = () => w.open(); }
    if (phone) this.live.onhome = (home) => this.setHome(home);
    this.setup = new Setup(this);
    this.#keys();
    const wantDemo = !key || params.has('demo');
    await this.use(wantDemo ? 'demo' : 'live');
    try {
      const { View } = await import('./view/scene.js');
      const panels = [$('signals'), $('rooms')];
      this.view = new View($('view'), $('tags'), () => (innerWidth > 720 ? null : [$('top').getBoundingClientRect().bottom, Math.min(...panels.map((p) => p.getBoundingClientRect()).filter((r) => r.height).map((r) => r.top))]));
      const watch = new ResizeObserver(() => this.view.refit()); for (const p of [$('top'), ...panels]) watch.observe(p);
      if (params.has('still')) { this.view.fixed = true; this.view.setOrbit(false); }
      this.view.setHome(this.home, this.radar.plan); if (this.frame) this.view.show(this.frame); this.view.start();
      for (const k of ['o']) this.#press(k, !this.view.calm && !params.has('still'));
    } catch (e) {
      console.error(e);
      this.notice('The 3D view could not start in this browser. Turn on graphics acceleration (WebGL) or try another browser. The panels still work.', 'off');
    }
    setInterval(() => this.tick(), TICK_MS); this.tick();
  }

  async use(kind) {
    if (kind === 'live') {
      this.source = this.live; const home = await this.live.open().catch((e) => { if (!phone) throw e; return structuredClone(NO_HOME); });
      this.setHome(home);
      if (!home.rooms.length && !phone) this.setup.open();
    } else {
      this.live?.pause?.();
      this.source = new DemoSource(DEMO_HOME, $('scene').value || 'one');
      this.setHome({ ...structuredClone(DEMO_HOME), learned: DEMO_LEARNED });
      for (const { now, readings } of this.source.warmUp()) { this.radar.push(readings); this.radar.step(now); }
    }
    const demo = kind !== 'live';
    document.body.dataset.mode = kind; $('scenes').hidden = $('truth').hidden = !demo;
    $('mode').hidden = !this.canGoLive; $('phone-open').hidden = demo || phone; $('mode').textContent = demo ? 'Go live' : 'Watch the demo';
    if (!demo) { this.truth = false; $('truth').setAttribute('aria-pressed', 'false'); this.view?.showTruth([]); }
    this.notice(null); this.tick();
  }

  /** A changed floor plan or device list. Keeps nothing from the old one. */
  setHome(home) {
    this.home = home; this.radar = new Radar(home); this.frame = null;
    this.hud.setHome(home); this.view?.setHome(home, this.radar.plan);
  }

  async saveHome(home) { if (this.source.kind === 'live') await this.live.saveHome(home); else this.source.home = home; this.setHome(home); }

  tick() {
    if (!this.source || !this.radar) return;
    const chunks = this.source.take();
    for (const { now, readings } of chunks) {
      this.radar.push(readings);
      this.setup.step(now);
      this.frame = this.radar.step(now);
    }
    const frame = this.frame; if (!frame) { this.#status(); return; }
    // One or two paths notice movement but cannot tell where it is.
    frame.vague = this.radar.placed.length < 3;
    this.hud.show(frame, { usable: this.radar.placed.length > 0 }); this.view?.show(frame);
    if (this.truth) this.view?.showTruth(this.source.truth());
    this.#status(frame);
  }

  #pill(state, text) { const p = $('pill'); if (p.dataset.state !== state) p.dataset.state = state; if ($('pill-text').textContent !== text) $('pill-text').textContent = text; }

  #status(frame) {
    if (this.source.kind === 'demo') { this.#pill('demo', 'Demo'); this.notice('Demo: a pretend home, pretend people, the real method.', 'demo'); return; }
    const s = this.source.status(), names = (ids) => ids.map((id) => this.home.devices.find((d) => d.id === id)?.name).filter(Boolean);
    if (!s.ok) { this.#pill('off', 'No data'); this.notice(s.message, 'off'); return; }
    if (s.router === 'off' && this.radar.placed.some((d) => d.id !== 'self')) { this.#pill('off', 'No router'); this.notice('The router is not connected. Enter its password to go on.', 'off', 'Connect the router'); return; }
    if (!frame || frame.state === 'nodata') { this.#pill(this.radar.placed.length ? 'off' : 'wait', this.radar.placed.length ? 'No data' : 'Not set up'); this.notice(this.radar.placed.length ? s.message || 'None of the placed devices is being heard. Are they switched on?' : 'Place your router and devices to start.', 'off', 'Set up'); return; }
    this.#pill('live', 'Live');
    const old = outdated(this.home);
    if (old.length) { const list = names(old); this.notice(old.includes('rooms') ? 'The rooms changed after the walk-through, so positions are less certain.' : `${list.join(', ') || 'The router'} moved after the walk-through, so positions are less certain.`, 'demo', 'Walk again'); } else if (!this.home.learned) this.notice('Positions are rough until you walk through each room once.', 'demo', 'Start the walk'); else if (this.radar.placed.length < 4) this.notice(`Only ${this.radar.placed.length} ${this.radar.placed.length === 1 ? 'signal is' : 'signals are'} in use. Six or more tell the rooms apart well.`, 'demo', 'Add devices'); else this.notice(s.message || null, 'demo');
  }

  notice(text, kind = 'demo', action) {
    if (phone && action) { text += ' You can do that on the computer.'; action = undefined; }
    const b = $('banner'), id = `${kind}|${text}|${action}`; if (b.dataset.id === id) return; b.dataset.id = id; b.hidden = !text; b.dataset.kind = kind; b.textContent = text || '';
    if (text && action) { const n = document.createElement('button'); n.type = 'button'; n.textContent = action; n.onclick = () => this.setup.open(action); b.append(n); }
  }

  #press(k, on) { document.querySelector(`[data-key="${k}"]`)?.setAttribute('aria-pressed', on); }
  do(k) {
    const v = this.view;
    if (k === 'f') { v?.frameHome(false); this.#press('t', false); } else if (k === 't') { const top = !v?.top; v?.frameHome(top); this.#press('t', top); } else if (k === 'o') { const on = !v?.controls.autoRotate; v?.setOrbit(on); this.#press('o', on); } else if (k === 'l') { document.body.classList.toggle('bare'); this.#press('l', !document.body.classList.contains('bare')); } else if (k === 'p') {
      if (innerWidth <= 1020) document.body.classList.toggle('signals'); else document.body.classList.toggle('clean');
    } else return false;
    return true;
  }
  #keys() {
    for (const b of document.querySelectorAll('[data-key]')) b.onclick = () => this.do(b.dataset.key);
    this.#press('l', true);
    addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) || !$('setup').hidden) return;
      if (this.do(e.key.toLowerCase())) e.preventDefault();
    });
  }
}

const app = window.radarApp = new App();
app.start();
