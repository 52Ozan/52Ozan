// Learning from a walk-through: first the quiet home, then movement in each
// room. Afterwards the walk is used to test itself: parts that were left out
// of learning are played back to see how often the right room comes out.

import { fit } from './model.js';

const round = (v) => Math.round(v * 1000) / 1000;
const mean = (a) => a.reduce((s, v) => s + v, 0) / a.length;
const spread = (a, m = mean(a)) => Math.sqrt(a.reduce((s, v) => s + (v - m) ** 2, 0) / Math.max(1, a.length - 1));

/** Collects looks at every placed path while the home is still. */
export class StillRecorder {
  constructor(radar) { this.radar = radar; this.rows = new Map(); this.runs = new Map(); }
  tick(now) {
    for (const d of this.radar.placed) {
      const path = this.radar.path(d.id);
      const look = path.look(now);
      if (!look) continue;
      if (!this.rows.has(d.id)) this.rows.set(d.id, []);
      this.rows.get(d.id).push(look.log);
      this.runs.set(d.id, Math.max(this.runs.get(d.id) || 0, now - path.runStart));
    }
  }
  /** {[path]: {m, s, run}} */
  result() {
    const out = {};
    for (const [id, rows] of this.rows) {
      if (rows.length < 6) continue;
      const m = mean(rows);
      out[id] = { m: round(m), s: round(Math.max(0.3, spread(rows, m))), run: Math.round(this.runs.get(id) || 0) };
    }
    return out;
  }
}

/** Collects how every path reacts while someone walks around one room. */
export class RoomRecorder {
  constructor(radar, still) { this.radar = radar; this.still = still; this.rows = []; }
  tick(now) {
    const row = {};
    for (const d of this.radar.placed) {
      const look = this.radar.path(d.id).look(now);
      const quiet = this.still[d.id];
      if (look && quiet) row[d.id] = round(look.log - quiet.m);
    }
    if (Object.keys(row).length) this.rows.push(row);
  }
  result() { return { paths: summarise(this.rows), rows: this.rows }; }
}

/** Mean and spread per path over rows of {[path]: value}. */
export function summarise(rows) {
  const lists = {};
  for (const row of rows) for (const [id, v] of Object.entries(row)) (lists[id] ||= []).push(v);
  const out = {};
  for (const [id, list] of Object.entries(lists)) {
    if (list.length < 6) continue;
    const m = mean(list);
    out[id] = { m: round(m), s: round(Math.max(0.5, spread(list, m))) };
  }
  return out;
}

/**
 * Tests learned rooms on parts of the walk that were held back.
 * @param recordings {[roomId]: rows}
 * @returns {overall, rooms: {[roomId]: share right}, confused: {[roomId]: roomId}, looks}
 */
export function selfTest(recordings, { folds = 4, look = 10 } = {}) {
  const ids = Object.keys(recordings).filter((id) => recordings[id].length >= folds * 4);
  const tally = Object.fromEntries(ids.map((id) => [id, { right: 0, total: 0, wrong: {} }]));
  for (let f = 0; f < folds; f++) {
    const held = {}, models = {};
    for (const id of ids) {
      const rows = recordings[id];
      const a = Math.floor((rows.length * f) / folds), b = Math.floor((rows.length * (f + 1)) / folds);
      held[id] = rows.slice(a, b);
      // Neighbouring looks overlap, so leave a gap next to the held-back part.
      models[id] = summarise([...rows.slice(0, Math.max(0, a - 6)), ...rows.slice(b + 6)]);
    }
    for (const id of ids) {
      for (let s = 0; s + 4 <= held[id].length; s += look) {
        const part = held[id].slice(s, s + look);
        const guess = bestRoom(part, models, ids);
        if (!guess) continue;
        tally[id].total++;
        if (guess === id) tally[id].right++;
        else tally[id].wrong[guess] = (tally[id].wrong[guess] || 0) + 1;
      }
    }
  }
  const rooms = {}, confused = {};
  let right = 0, total = 0;
  for (const id of ids) {
    const t = tally[id];
    rooms[id] = t.total ? t.right / t.total : 0;
    right += t.right; total += t.total;
    const worst = Object.entries(t.wrong).sort((a, b) => b[1] - a[1])[0];
    if (worst && worst[1] > t.total * 0.2) confused[id] = worst[0];
  }
  return { overall: total ? right / total : 0, rooms, confused, looks: total };
}

function bestRoom(rows, models, ids) {
  let best = null, top = -Infinity;
  for (const id of ids) {
    let score = 0, used = 0;
    for (const row of rows) {
      for (const [path, x] of Object.entries(row)) {
        const m = models[id][path];
        if (!m) continue;
        score += fit(x, m.m, m.s); used++;
      }
    }
    if (used && score > top) { top = score; best = id; }
  }
  return best;
}

/** Fingerprint of where everything stood, to notice when learning went stale. */
export function layoutKey(home) {
  const r = (v) => Math.round((v || 0) * 4) / 4;
  const rooms = (home.rooms || []).map((o) => `${o.id}:${r(o.x)},${r(o.y)},${r(o.w)},${r(o.d)},${o.floor || 0}`);
  const spots = [{ id: 'router', ...home.router }, ...(home.devices || [])].filter((o) => Number.isFinite(o.x))
    .map((o) => `${o.id}:${r(o.x)},${r(o.y)},${o.floor || 0}`);
  return { rooms: rooms.sort().join('|'), spots: Object.fromEntries(spots.map((s) => [s.slice(0, s.lastIndexOf(':')), s.slice(s.lastIndexOf(':') + 1)])) };
}

/** What changed since the walk-through: list of ids, empty when learning still fits. */
export function outdated(home) {
  const was = home.learned?.layout;
  if (!was) return [];
  const now = layoutKey(home);
  const changed = Object.keys(was.spots).filter((id) => now.spots[id] !== was.spots[id]);
  for (const id of Object.keys(now.spots)) if (!(id in was.spots)) changed.push(id);
  if (now.rooms !== was.rooms) changed.push('rooms');
  return changed;
}
