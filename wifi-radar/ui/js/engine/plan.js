// Floor plan geometry: a grid of cells inside the drawn rooms, which cells a
// walker can step between, and how many walls lie between two points.
// All lengths are metres. Floors are numbered from 0 upwards.

export const CELL = 0.5;
export const FLOOR_HEIGHT = 2.8;
export const BODY_HEIGHT = 1.0;

const DOOR_WIDTH = 0.9;
const MAX_WALL_GAP = 0.4; // rooms closer than this share a wall

/** Shared wall between two rooms on the same floor, or null. */
export function sharedWall(a, b) {
  if (a.floor !== b.floor) return null;
  const overlap = (lo1, hi1, lo2, hi2) => [Math.max(lo1, lo2), Math.min(hi1, hi2)];
  const near = (u, v) => Math.abs(u - v) <= MAX_WALL_GAP;
  const [y0, y1] = overlap(a.y, a.y + a.d, b.y, b.y + b.d);
  if (y1 - y0 >= DOOR_WIDTH) {
    if (near(a.x + a.w, b.x)) return { axis: 'y', at: (a.x + a.w + b.x) / 2, from: y0, to: y1 };
    if (near(b.x + b.w, a.x)) return { axis: 'y', at: (b.x + b.w + a.x) / 2, from: y0, to: y1 };
  }
  const [x0, x1] = overlap(a.x, a.x + a.w, b.x, b.x + b.w);
  if (x1 - x0 >= DOOR_WIDTH) {
    if (near(a.y + a.d, b.y)) return { axis: 'x', at: (a.y + a.d + b.y) / 2, from: x0, to: x1 };
    if (near(b.y + b.d, a.y)) return { axis: 'x', at: (b.y + b.d + a.y) / 2, from: x0, to: x1 };
  }
  return null;
}

/** One door in the middle of every shared wall. Used until the person edits doors. */
export function suggestDoors(rooms) {
  const doors = [];
  for (let i = 0; i < rooms.length; i++) {
    for (let j = i + 1; j < rooms.length; j++) {
      const wall = sharedWall(rooms[i], rooms[j]);
      if (!wall) continue;
      const mid = (wall.from + wall.to) / 2;
      doors.push({
        id: `${rooms[i].id}~${rooms[j].id}`,
        floor: rooms[i].floor,
        axis: wall.axis,
        x: wall.axis === 'y' ? wall.at : mid,
        y: wall.axis === 'y' ? mid : wall.at,
      });
    }
  }
  return doors;
}

export function roomIndexAt(rooms, x, y, floor) {
  for (let i = 0; i < rooms.length; i++) {
    const r = rooms[i];
    if (r.floor === floor && x >= r.x && x <= r.x + r.w && y >= r.y && y <= r.y + r.d) return i;
  }
  return -1;
}

/** Height of a point above the lowest floor. */
export const heightOf = (p, fallback = BODY_HEIGHT) => (p.floor || 0) * FLOOR_HEIGHT + (p.z ?? fallback);

export class Plan {
  constructor(home, cell = CELL) {
    this.rooms = home.rooms || [];
    this.doors = home.doors || suggestDoors(this.rooms);
    this.cellSize = cell;
    this.x = []; this.y = []; this.floor = []; this.room = [];
    this.roomCells = this.rooms.map(() => []);
    this.#fillCells(cell);
    this.size = this.x.length;
    this.next = Array.from({ length: this.size }, () => []);
    this.#connect();
  }

  #fillCells(cell) {
    this.grid = this.rooms.map((r, ri) => {
      const nx = Math.max(1, Math.round(r.w / cell));
      const ny = Math.max(1, Math.round(r.d / cell));
      const start = this.x.length;
      for (let j = 0; j < ny; j++) {
        for (let i = 0; i < nx; i++) {
          this.roomCells[ri].push(this.x.length);
          this.x.push(r.x + ((i + 0.5) * r.w) / nx);
          this.y.push(r.y + ((j + 0.5) * r.d) / ny);
          this.floor.push(r.floor || 0);
          this.room.push(ri);
        }
      }
      return { nx, ny, start };
    });
  }

  #connect() {
    const link = (a, b, weight) => {
      this.next[a].push([b, weight]);
      this.next[b].push([a, weight]);
    };
    for (const { nx, ny, start } of this.grid) {
      for (let j = 0; j < ny; j++) {
        for (let i = 0; i < nx; i++) {
          const c = start + j * nx + i;
          if (i + 1 < nx) link(c, c + 1, 1);
          if (j + 1 < ny) link(c, c + nx, 1);
          if (i + 1 < nx && j + 1 < ny) { link(c, c + nx + 1, 0.6); link(c + 1, c + nx, 0.6); }
        }
      }
    }
    // Doors let a walker through freely. Other shared walls get a small leak,
    // so that a door missing from the drawing cannot trap the estimate.
    for (let a = 0; a < this.rooms.length; a++) {
      for (let b = a + 1; b < this.rooms.length; b++) {
        const sameFloor = this.rooms[a].floor === this.rooms[b].floor;
        for (const p of this.roomCells[a]) {
          for (const q of this.roomCells[b]) {
            const gap = Math.hypot(this.x[p] - this.x[q], this.y[p] - this.y[q]);
            if (sameFloor) {
              if (gap > this.cellSize * 1.5 + MAX_WALL_GAP / 2) continue;
              const mx = (this.x[p] + this.x[q]) / 2, my = (this.y[p] + this.y[q]) / 2;
              const door = this.doors.some((d) => d.floor === this.rooms[a].floor && Math.hypot(d.x - mx, d.y - my) < DOOR_WIDTH * 0.75);
              link(p, q, door ? 1 : 0.03);
            } else if (Math.abs(this.rooms[a].floor - this.rooms[b].floor) === 1 && gap < this.cellSize) {
              link(p, q, 0.02);
            }
          }
        }
      }
    }
  }

  point(c) { return { x: this.x[c], y: this.y[c], floor: this.floor[c] }; }

  nearestCell(x, y, floor = 0) {
    let best = -1, bestD = Infinity;
    for (let c = 0; c < this.size; c++) {
      if (this.floor[c] !== floor) continue;
      const d = (this.x[c] - x) ** 2 + (this.y[c] - y) ** 2;
      if (d < bestD) { bestD = d; best = c; }
    }
    return best;
  }

  /** Walls crossed on the straight line between two points. A floor slab counts as two. */
  wallsBetween(p, q) {
    const len = Math.hypot(p.x - q.x, p.y - q.y);
    const pf = p.floor || 0, qf = q.floor || 0;
    const steps = Math.max(1, Math.ceil(len / 0.1));
    let walls = Math.abs(pf - qf) * 2, last = null, outside = 0;
    for (let s = 0; s <= steps; s++) {
      const k = s / steps;
      const here = roomIndexAt(this.rooms, p.x + (q.x - p.x) * k, p.y + (q.y - p.y) * k, k < 0.5 ? pf : qf);
      if (here === -1) { outside += len / steps; continue; }
      if (last !== null && here !== last && !(pf !== qf && k >= 0.5 && k - 1 / steps < 0.5)) walls += 1;
      else if (last !== null && here === last && outside > MAX_WALL_GAP) walls += 2;
      last = here; outside = 0;
    }
    return walls;
  }
}
