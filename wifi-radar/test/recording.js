// Plays real recordings through the engine: a person walking a known route in a
// basement, logged by ten small radios (Neal Patwari, github.com/npatwari/rti).
// One radio plays the router and the other nine play devices at home, so the
// engine sees the same star of paths it gets from a real router.
// The recordings are GPL licensed and not part of this repository. To run this:
//   git clone https://github.com/npatwari/rti && RTI=rti/basement npm test

import { readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { Radar } from '../ui/js/engine/radar.js';
import { StillRecorder, RoomRecorder } from '../ui/js/engine/learn.js';

export const RECORDINGS = process.env.RTI || '';
export const available = () => RECORDINGS && existsSync(join(RECORDINGS, 'basement_listenx_out_1.txt'));

const table = (file) => readFileSync(join(RECORDINGS, file), 'utf8').trim().split('\n').map((l) => l.trim().split(/\s+/).map(Number));
const WALK_STARTS = 56_000, PER_POINT = 8_000, NODES = 10, LINKS = 90;

// Five parts of the basement, each walked separately by the route.
export const ROOMS = [
  { id: 'top', name: 'Top', floor: 0, x: 0, y: 5.97, w: 8.13, d: 1.9 },
  { id: 'middle', name: 'Middle', floor: 0, x: 0, y: 3.4, w: 5.2, d: 2.57 },
  { id: 'left', name: 'Left', floor: 0, x: 0, y: 0, w: 5.2, d: 3.4 },
  { id: 'inner', name: 'Inner', floor: 0, x: 5.2, y: 0, w: 1.3, d: 5.97 },
  { id: 'right', name: 'Right', floor: 0, x: 6.5, y: 0, w: 1.63, d: 5.97 },
];

export class Recording {
  constructor(number, router, channel) {
    this.rows = table(`basement_listenx_out_${number}.txt`);
    this.points = table('pivot_coords_basement_m.txt');
    this.route = table(`path_basement_${number}_f.txt`).flat();
    const sensors = table('sensor_coords_basement_m.txt');
    this.home = {
      version: 1, rooms: ROOMS, doors: undefined, learned: null,
      router: { x: sensors[router][0], y: sensors[router][1], z: 1, floor: 0 },
      devices: sensors.map(([x, y], i) => ({ id: `n${i}`, name: `Radio ${i}`, x, y, z: 1, floor: 0, kind: 'other' })).filter((_, i) => i !== router),
    };
    this.columns = this.home.devices.map((d) => {
      const rx = Number(d.id.slice(1));
      return channel * LINKS + router * (NODES - 1) + rx - (rx > router ? 1 : 0);
    });
  }
  readings(row) {
    const t = row[row.length - 1];
    return this.home.devices.map((d, i) => ({ t, id: d.id, rssi: row[this.columns[i]] })).filter((r) => r.rssi < 0);
  }
  truth(t) {
    const at = (t - WALK_STARTS) / PER_POINT;
    if (at < 0 || at >= this.route.length - 1) return null;
    const i = Math.floor(at), k = at - i;
    const [a, b] = [this.points[this.route[i]], this.points[this.route[i + 1]]];
    const x = a[0] + (b[0] - a[0]) * k, y = a[1] + (b[1] - a[1]) * k;
    const room = ROOMS.find((r) => x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.d);
    return { x, y, room: room?.id };
  }
}

/** Learns from one recording and is scored on the other. */
export function trial({ router, channel, learnFrom = 1, testOn = 2, learn = true, lag = 2500, options }) {
  const teach = new Recording(learnFrom, router, channel);
  let learned = null;
  if (learn) {
    const radar = new Radar(teach.home);
    const still = new StillRecorder(radar);
    for (const row of teach.rows) {
      const t = row[row.length - 1];
      radar.push(teach.readings(row));
      if (t > 8_000 && t < WALK_STARTS - 4_000) still.tick(t);
    }
    const quiet = still.result();
    const radar2 = new Radar(teach.home), recorders = {};
    for (const row of teach.rows) {
      const t = row[row.length - 1];
      radar2.push(teach.readings(row));
      const was = teach.truth(t - lag);
      if (was?.room) (recorders[was.room] ||= new RoomRecorder(radar2, quiet)).tick(t);
    }
    learned = { still: quiet, rooms: Object.fromEntries(Object.entries(recorders).map(([id, r]) => [id, { paths: r.result().paths }])) };
  }
  const play = new Recording(testOn, router, channel);
  const radar = new Radar({ ...play.home, learned }, { maxMovers: 1, ...options });
  const out = { right: 0, seen: 0, walking: 0, errors: [], emptyShown: 0, empty: 0 };
  for (const row of play.rows) {
    const t = row[row.length - 1];
    radar.push(play.readings(row));
    const active = radar.step(t).tracks.find((k) => k.active);
    const was = play.truth(t - lag);
    if (!was) { if (t > 12_000 && t < WALK_STARTS) { out.empty++; if (active) out.emptyShown++; } continue; }
    out.walking++;
    if (!active) continue;
    out.seen++;
    if (active.room === was.room) out.right++;
    out.errors.push(Math.hypot(active.x - was.x, active.y - was.y));
  }
  out.errors.sort((a, b) => a - b);
  return { detected: out.seen / out.walking, rightRoom: out.right / (out.seen || 1), medianError: out.errors[out.errors.length >> 1] ?? NaN, falseAlarm: out.emptyShown / (out.empty || 1) };
}
