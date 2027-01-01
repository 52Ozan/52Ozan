// Drawing the home from above: rooms, doors, router and devices. Metres.

import { sharedWall, suggestDoors, roomIndexAt } from '../engine/plan.js';

const NS = 'http://www.w3.org/2000/svg', GRID = 0.25, SNAP = 0.35, MIN = 1;
const snap = (v) => Math.round(v / GRID) * GRID;
export const node = (tag, attrs = {}, ...kids) => { const n = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); n.append(...kids); return n; };

/** Doors that still sit on a shared wall. */
export function keepDoors(home) {
  home.doors = (home.doors || []).filter((d) => home.rooms.some((a, i) => home.rooms.some((b, j) => {
    if (j <= i) return false; const w = sharedWall(a, b); if (!w || a.floor !== d.floor || w.axis !== d.axis) return false;
    const along = w.axis === 'y' ? d.y : d.x, off = Math.abs((w.axis === 'y' ? d.x : d.y) - w.at);
    if (off > 0.5 || along < w.from || along > w.to) return false;
    d.x = w.axis === 'y' ? w.at : along; d.y = w.axis === 'y' ? along : w.at; return true;
  })));
}

export class Editor {
  /** @param on {change(), select(id), place(x, y)} */
  constructor(svg, on) {
    this.svg = svg; this.on = on; this.floor = 0; this.mode = 'rooms'; this.selected = null;
    svg.addEventListener('pointerdown', (e) => this.#down(e)); svg.addEventListener('pointermove', (e) => this.#move(e));
    for (const k of ['pointerup', 'pointercancel']) svg.addEventListener(k, () => this.#up());
    this.sizer = new ResizeObserver(() => this.draw()); this.sizer.observe(svg);
  }

  #frame() {
    const rs = this.home.rooms, pad = 1.1;
    const x0 = Math.min(0, ...rs.map((r) => r.x)) - pad, y0 = Math.min(0, ...rs.map((r) => r.y)) - pad;
    const x1 = Math.max(6, ...rs.map((r) => r.x + r.w)) + pad, y1 = Math.max(5, ...rs.map((r) => r.y + r.d)) + pad;
    return { x0, y0, w: x1 - x0, h: y1 - y0 };
  }
  #at(e) { const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(this.svg.getScreenCTM().inverse()); return { x: p.x, y: p.y }; }

  draw() {
    if (!this.home) return;
    const { svg, home, floor } = this; if (!this.drag) this.box = this.#frame();
    const { x0, y0, w, h } = this.box; svg.setAttribute('viewBox', `${x0} ${y0} ${w} ${h}`);
    const px = Math.max(w / (svg.clientWidth || 600), h / (svg.clientHeight || 400)); this.px = px;
    const here = home.rooms.filter((r) => r.floor === floor), out = [];
    const grid = node('g', { class: 'grid', 'stroke-width': px });
    for (let x = Math.ceil(x0); x < x0 + w; x++) grid.append(node('line', { x1: x, x2: x, y1: y0, y2: y0 + h }));
    for (let y = Math.ceil(y0); y < y0 + h; y++) grid.append(node('line', { x1: x0, x2: x0 + w, y1: y, y2: y }));
    out.push(grid);
    for (const r of home.rooms.filter((o) => o.floor === floor - 1)) out.push(node('rect', { class: 'below', x: r.x, y: r.y, width: r.w, height: r.d, 'stroke-width': px }));
    for (const r of here) {
      const on = this.mode === 'rooms' && r.id === this.selected;
      const g = node('g', { class: `room${on ? ' on' : ''}`, 'data-room': r.id }, node('rect', { x: r.x, y: r.y, width: r.w, height: r.d, 'stroke-width': px * 2 }));
      const size = Math.min(px * 15, (r.w * 1.7) / Math.max(4, r.name.length), r.d / 3), t = node('text', { x: r.x + r.w / 2, y: r.y + r.d / 2, 'font-size': size }); t.textContent = r.name; g.append(t);
      if (this.mode === 'rooms') { const m = node('text', { class: 'size', x: r.x + r.w / 2, y: r.y + r.d / 2 + size * 1.15, 'font-size': size * 0.8 }); m.textContent = `${r.w} × ${r.d} m`; g.append(m); }
      out.push(g);
    }
    for (let i = 0; i < here.length; i++) for (let j = i + 1; j < here.length; j++) {
      const wall = sharedWall(here[i], here[j]); if (!wall) continue;
      const door = (home.doors || []).filter((d) => d.floor === floor && d.axis === wall.axis && Math.abs((wall.axis === 'y' ? d.x : d.y) - wall.at) < 0.3).find((d) => { const a = wall.axis === 'y' ? d.y : d.x; return a >= wall.from && a <= wall.to; });
      const mid = door ? (wall.axis === 'y' ? door.y : door.x) : (wall.from + wall.to) / 2, [cx, cy] = wall.axis === 'y' ? [wall.at, mid] : [mid, wall.at];
      if (door) out.push(node('line', { class: 'door', x1: cx - (wall.axis === 'x' ? 0.45 : 0), x2: cx + (wall.axis === 'x' ? 0.45 : 0), y1: cy - (wall.axis === 'y' ? 0.45 : 0), y2: cy + (wall.axis === 'y' ? 0.45 : 0), 'stroke-width': px * 6 }));
      if (this.mode === 'rooms') {
        const label = `${door ? 'Remove the door' : 'Add a door'} between ${here[i].name} and ${here[j].name}`;
        const b = node('g', { class: `doorspot${door ? ' has' : ''}`, 'data-door': `${here[i].id}|${here[j].id}` }, node('circle', { class: 'hit', cx, cy, r: px * 20 }), node('circle', { class: 'dot', cx, cy, r: px * 9, 'stroke-width': px * 1.5 }), node('title'));
        b.lastChild.textContent = label; out.push(b);
      }
    }
    const sel = here.find((r) => this.mode === 'rooms' && r.id === this.selected);
    if (sel) for (const [hx, hy] of [[0, 0], [1, 0], [0, 1], [1, 1]]) out.push(node('g', { class: 'handle', 'data-handle': `${hx}${hy}` }, node('circle', { class: 'hit', cx: sel.x + hx * sel.w, cy: sel.y + hy * sel.d, r: px * 20 }), node('circle', { class: 'dot', cx: sel.x + hx * sel.w, cy: sel.y + hy * sel.d, r: px * 7, 'stroke-width': px * 2 })));
    if (this.mode === 'devices') {
      const spots = [...(home.router ? [{ id: 'router', name: 'Router', ...home.router }] : []), ...home.devices.filter((d) => Number.isFinite(d.x))].filter((d) => d.floor === floor);
      for (const d of spots) {
        const g = node('g', { class: `spot${d.id === 'router' ? ' router' : ''}${d.id === this.selected ? ' on' : ''}`, 'data-spot': d.id }, node('circle', { class: 'hit', cx: d.x, cy: d.y, r: px * 22 }), node('circle', { class: 'dot', cx: d.x, cy: d.y, r: px * 9, 'stroke-width': px * 2 }));
        const t = node('text', { x: d.x, y: d.y - px * 15, 'font-size': px * 13, 'stroke-width': px * 4 }); t.textContent = d.name; g.append(t); out.push(g);
      }
    }
    svg.replaceChildren(...out);
  }

  #down(e) {
    const hit = (k) => e.target.closest(`[data-${k}]`)?.dataset[k], at = this.#at(e), { home } = this;
    const handle = hit('handle'), door = hit('door'), spot = hit('spot'), room = hit('room');
    if (this.mode === 'devices') {
      if (spot) { this.selected = spot; this.on.select(spot); const o = spot === 'router' ? home.router : home.devices.find((d) => d.id === spot); this.drag = { kind: 'spot', o, dx: o.x - at.x, dy: o.y - at.y }; } else if (roomIndexAt(home.rooms, at.x, at.y, this.floor) >= 0) this.on.place(snap(at.x * 2) / 2, snap(at.y * 2) / 2);
    } else if (handle) { const r = home.rooms.find((o) => o.id === this.selected); this.drag = { kind: 'size', r, hx: +handle[0], hy: +handle[1], was: { ...r } }; } else if (door) this.#toggleDoor(...door.split('|')); else if (room) {
      const r = home.rooms.find((o) => o.id === room); this.selected = room; this.on.select(room); this.drag = { kind: 'move', r, dx: r.x - at.x, dy: r.y - at.y };
    } else { this.selected = null; this.on.select(null); }
    if (this.drag) { this.svg.setPointerCapture(e.pointerId); e.preventDefault(); } this.draw();
  }

  /** Snaps to the edges of the other rooms first, then to the grid. */
  #edge(v, axis, self) {
    let best = snap(v), d = SNAP;
    for (const r of this.home.rooms) if (r !== self) for (const k of axis === 'x' ? [r.x, r.x + r.w] : [r.y, r.y + r.d]) if (Math.abs(k - v) < d) { d = Math.abs(k - v); best = k; }
    return best;
  }

  #move(e) {
    const g = this.drag; if (!g) return; const at = this.#at(e); g.moved = true;
    if (g.kind === 'spot') { const x = at.x + g.dx, y = at.y + g.dy; if (roomIndexAt(this.home.rooms, x, y, this.floor) >= 0) { g.o.x = Math.round(x * 10) / 10; g.o.y = Math.round(y * 10) / 10; } } else if (g.kind === 'move') {
      const { r } = g, x = at.x + g.dx, y = at.y + g.dy, pick = (v, size, axis) => { const a = this.#edge(v, axis, r), b = this.#edge(v + size, axis, r) - size; return Math.abs(b - v) < Math.abs(a - v) - 1e-6 ? b : a; };
      r.x = pick(x, r.w, 'x'); r.y = pick(y, r.d, 'y');
    } else {
      const { r, was } = g, x = this.#edge(at.x, 'x', r), y = this.#edge(at.y, 'y', r);
      if (g.hx) r.w = Math.max(MIN, x - was.x); else { const right = was.x + was.w; r.x = Math.min(x, right - MIN); r.w = right - r.x; }
      if (g.hy) r.d = Math.max(MIN, y - was.y); else { const low = was.y + was.d; r.y = Math.min(y, low - MIN); r.d = low - r.y; }
      for (const k of ['x', 'y', 'w', 'd']) r[k] = Math.round(r[k] * 100) / 100;
    }
    this.draw();
  }
  #up() { const g = this.drag; this.drag = null; if (g?.moved) { if (g.kind !== 'spot') keepDoors(this.home); this.on.change(); } this.draw(); }

  #toggleDoor(a, b) {
    const { home } = this, [ra, rb] = [a, b].map((id) => home.rooms.find((r) => r.id === id)), w = sharedWall(ra, rb);
    const has = (home.doors || []).findIndex((d) => d.floor === ra.floor && d.axis === w.axis && Math.abs((w.axis === 'y' ? d.x : d.y) - w.at) < 0.3 && (w.axis === 'y' ? d.y : d.x) >= w.from && (w.axis === 'y' ? d.y : d.x) <= w.to);
    if (has >= 0) home.doors.splice(has, 1); else (home.doors ||= []).push(suggestDoors([ra, rb])[0]);
    this.on.change(); this.draw();
  }
}
