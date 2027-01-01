import test from 'node:test';
import assert from 'node:assert/strict';
import { Plan, suggestDoors, sharedWall } from '../ui/js/engine/plan.js';

const rooms = [
  { id: 'a', name: 'Kitchen', floor: 0, x: 0, y: 0, w: 3, d: 4 },
  { id: 'b', name: 'Hall', floor: 0, x: 3, y: 0, w: 2, d: 4 },
  { id: 'c', name: 'Bedroom', floor: 0, x: 5, y: 0, w: 4, d: 4 },
  { id: 'u', name: 'Loft', floor: 1, x: 0, y: 0, w: 3, d: 4 },
];

test('cells lie inside their own room', () => {
  const plan = new Plan({ rooms });
  for (let c = 0; c < plan.size; c++) {
    const r = rooms[plan.room[c]];
    assert.ok(plan.x[c] > r.x && plan.x[c] < r.x + r.w && plan.y[c] > r.y && plan.y[c] < r.y + r.d);
  }
  assert.equal(plan.roomCells[0].length, 48);
});

test('a door is suggested only where rooms touch', () => {
  assert.deepEqual(suggestDoors(rooms).map((d) => d.id), ['a~b', 'b~c']);
  assert.equal(sharedWall(rooms[0], rooms[2]), null);
  assert.equal(sharedWall(rooms[0], rooms[3]), null);
});

test('a walker passes a door easily and a closed wall hardly', () => {
  const open = new Plan({ rooms });
  const shut = new Plan({ rooms, doors: [] });
  const strongest = (plan) => {
    let max = 0;
    for (const c of plan.roomCells[0]) for (const [n, w] of plan.next[c]) if (plan.room[n] === 1) max = Math.max(max, w);
    return max;
  };
  assert.equal(strongest(open), 1);
  assert.ok(strongest(shut) > 0 && strongest(shut) < 0.05);
});

test('walls between points are counted once per wall', () => {
  const plan = new Plan({ rooms });
  assert.equal(plan.wallsBetween({ x: 1, y: 1 }, { x: 2, y: 3 }), 0);
  assert.equal(plan.wallsBetween({ x: 1, y: 1 }, { x: 4, y: 1 }), 1);
  assert.equal(plan.wallsBetween({ x: 1, y: 1 }, { x: 7, y: 1 }), 2);
  assert.equal(plan.wallsBetween({ x: 1, y: 1, floor: 0 }, { x: 1, y: 1, floor: 1 }), 2);
});

test('an empty home does not crash', () => {
  const plan = new Plan({ rooms: [] });
  assert.equal(plan.size, 0);
  assert.equal(plan.nearestCell(0, 0), -1);
});
