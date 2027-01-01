// The panels around the 3D view. Text comes from the engine's frame only.

import { ago } from './view/scene.js';

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
const set = (node, text) => { if (node.textContent !== text) node.textContent = text; };
const NS = 'http://www.w3.org/2000/svg';
const svg = (tag, attrs) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); return n; };

export const listWords = (words) => (words.length < 2 ? words.join('') : `${words.slice(0, -1).join(', ')} and ${words[words.length - 1]}`);

/** One sentence that says what the radar sees. */
export function sentence(frame, home, { usable = true } = {}) {
  if (!home.rooms.length) return 'Draw your rooms to begin';
  if (frame.state === 'nodata') return usable ? 'Waiting for signal readings' : 'No device is placed yet';
  if (frame.state === 'learning') return 'Getting used to the quiet signal';
  const active = frame.tracks.filter((t) => t.active);
  if (!active.length) return 'No movement right now';
  if (frame.vague) return 'Something is moving';
  const name = (id) => home.rooms.find((r) => r.id === id)?.name || 'the home';
  const rooms = [...new Set(active.map((t) => name(t.room)))];
  const unsure = active.length === 1 && active[0].certainty < 0.5;
  return `${unsure ? 'Movement, probably in' : 'Movement in'} ${listWords(rooms)}`;
}

export class Hud {
  constructor() { this.history = []; this.lastIn = {}; this.#spark(); }

  setHome(home) {
    this.home = home; this.history = []; this.lastIn = {};
    this.paths = new Map(); this.rooms = new Map();
    $('paths').replaceChildren(...(home.devices || []).filter((d) => Number.isFinite(d.x)).map((d) => {
      const li = el('li'), name = el('b', '', d.name), value = el('output'), bar = el('div', 'bar'), fill = el('i');
      name.title = d.name; bar.append(fill); li.append(name, value, bar); this.paths.set(d.id, { li, value, fill }); return li;
    }));
    $('room-list').replaceChildren(...home.rooms.map((r) => {
      const li = el('li'), row = el('div'), name = el('b', '', r.name), value = el('output'), bar = el('div', 'bar'), fill = el('i');
      row.append(name, value); bar.append(fill); li.append(row, bar); this.rooms.set(r.id, { li, value, fill }); return li;
    }));
  }

  show(frame, { usable = true } = {}) {
    const { home } = this;
    document.body.dataset.state = frame.state;
    set($('headline'), sentence(frame, home, { usable }));
    let fresh = 0;
    for (const p of frame.paths) {
      const row = this.paths.get(p.id); if (!row) continue;
      if (p.fresh) fresh++;
      set(row.value, p.fresh ? `${Math.round(p.rssi)} dBm` : 'silent');
      row.fill.style.width = `${Math.round(p.activity * 100)}%`;
      row.li.className = !p.fresh ? 'off' : p.activity > 0.4 ? 'hot' : '';
      row.li.title = p.frozen ? 'The router keeps repeating the same value, so this signal counts for less.' : '';
    }
    set($('signals-note'), frame.paths.length ? `${fresh} of ${frame.paths.length} heard` : '');
    const active = frame.vague ? [] : frame.tracks.filter((t) => t.active), vague = frame.vague && frame.tracks.some((t) => t.active);
    for (const t of active) this.lastIn[t.room] = frame.t;
    for (const [id, row] of this.rooms) {
      const p = frame.vague ? 0 : frame.rooms[id] || 0, here = active.some((t) => t.room === id);
      row.fill.style.width = `${Math.round(p * 100)}%`; row.li.className = here ? 'hot' : '';
      set(row.value, here ? 'moving' : this.lastIn[id] ? ago((frame.t - this.lastIn[id]) / 1000) : 'quiet');
    }
    const box = $('figures'), n = active.length;
    const lead = vague ? 'Something is moving' : n === 0 ? 'Nobody is moving' : n === 1 ? '1 figure' : `${n} figures`;
    const more = frame.state === 'nodata' ? '' : vague ? 'With fewer than three placed devices the room cannot be told.' : n === 0 ? 'Someone sitting still looks the same as an empty home.'
      : listWords(active.map((t) => `${Math.round(t.certainty * 100)}% sure about the room, give or take ${t.radius.toFixed(1)} m`));
    if (box.dataset.text !== lead + more) { box.dataset.text = lead + more; box.replaceChildren(el('strong', '', frame.state === 'nodata' ? 'No readings' : lead), document.createTextNode(more)); }
    this.history.push({ t: frame.t, v: frame.state === 'nodata' ? null : frame.level });
    while (this.history.length && frame.t - this.history[0].t > 60_000) this.history.shift();
    this.#drawSpark(frame.t);
  }

  #spark() {
    const box = $('spark'), root = box.querySelector('svg'), tip = box.querySelector('output');
    this.s = { root, tip, base: svg('line', { class: 'base' }), area: svg('path', { class: 'area' }), line: svg('path', { class: 'line' }), dot: svg('circle', { class: 'dot', r: 4 }), cross: svg('line', { class: 'cross', visibility: 'hidden' }) };
    root.append(this.s.base, this.s.area, this.s.line, this.s.cross, this.s.dot);
    const move = (e) => { const r = root.getBoundingClientRect(); this.hover = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)); this.#drawSpark(this.now); };
    root.addEventListener('pointermove', move); root.addEventListener('pointerdown', move);
    root.addEventListener('pointerleave', () => { this.hover = null; this.#drawSpark(this.now); });
  }

  #drawSpark(now) {
    this.now = now; const { s, history } = this, w = s.root.clientWidth, h = s.root.clientHeight; if (!w || !now) return;
    const x = (t) => ((t - now + 60_000) / 60_000) * (w - 6), y = (v) => h - 2 - v * (h - 10);
    for (const [k, v] of Object.entries({ x1: 0, x2: w, y1: h - 1, y2: h - 1 })) s.base.setAttribute(k, v);
    let line = '', area = '', open = null, last = null;
    for (const p of history) {
      if (p.v === null) { if (open !== null) area += `L${x(last.t).toFixed(1)} ${h - 1}Z`; open = null; continue; }
      const at = `${x(p.t).toFixed(1)} ${y(p.v).toFixed(1)}`;
      if (open === null) { line += `M${at}`; area += `M${x(p.t).toFixed(1)} ${h - 1}L${at}`; open = p.t; } else { line += `L${at}`; area += `L${at}`; }
      last = p;
    }
    if (open !== null) area += `L${x(last.t).toFixed(1)} ${h - 1}Z`;
    s.line.setAttribute('d', line); s.area.setAttribute('d', area);
    const end = history[history.length - 1]; s.dot.setAttribute('visibility', end && end.v !== null ? 'visible' : 'hidden');
    if (end && end.v !== null) { s.dot.setAttribute('cx', x(end.t)); s.dot.setAttribute('cy', y(end.v)); }
    const near = this.hover != null && history.length ? history.reduce((a, b) => (Math.abs(x(b.t) - this.hover * w) < Math.abs(x(a.t) - this.hover * w) ? b : a)) : null;
    s.tip.hidden = !near; s.cross.setAttribute('visibility', near ? 'visible' : 'hidden');
    if (near) {
      const px = x(near.t); for (const [k, v] of Object.entries({ x1: px, x2: px, y1: 0, y2: h })) s.cross.setAttribute(k, v);
      s.tip.style.left = `${Math.max(46, Math.min(w - 46, px))}px`; set(s.tip, near.v === null ? 'No data' : `${Math.round(near.v * 100)}%, ${ago((now - near.t) / 1000)}`);
    }
  }
}
