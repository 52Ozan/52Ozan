// Ready-made floor plans: the demo home, and starting points for drawing your own.

const room = (id, name, x, y, w, d, floor = 0) => ({ id, name, floor, x, y, w, d });

export const DEMO_HOME = {
  version: 1,
  rooms: [
    room('living', 'Living room', 0, 0, 5, 4.5),
    room('kitchen', 'Kitchen', 0, 4.5, 3.5, 3.5),
    room('hall', 'Hall', 5, 0, 1.5, 8),
    room('bath', 'Bathroom', 3.5, 4.5, 1.5, 3.5),
    room('bed', 'Bedroom', 6.5, 0, 4, 4),
    room('study', 'Study', 6.5, 4, 4, 4),
  ],
  doors: [
    { id: 'd1', floor: 0, axis: 'y', x: 5, y: 1.4 },
    { id: 'd2', floor: 0, axis: 'x', x: 1.6, y: 4.5 },
    { id: 'd3', floor: 0, axis: 'y', x: 5, y: 6.2 },
    { id: 'd4', floor: 0, axis: 'y', x: 6.5, y: 2.6 },
    { id: 'd5', floor: 0, axis: 'y', x: 6.5, y: 5.2 },
  ],
  router: { x: 5.5, y: 3.4, z: 1.2, floor: 0 },
  devices: [
    { id: 'self', name: 'This computer', kind: 'computer', x: 9.8, y: 7.2, z: 0.8, floor: 0 },
    { id: 'tv', name: 'TV', kind: 'tv', x: 0.5, y: 2.2, z: 1, floor: 0 },
    { id: 'speaker', name: 'Speaker', kind: 'speaker', x: 0.5, y: 7.4, z: 1.1, floor: 0, band: 2 },
    { id: 'printer', name: 'Printer', kind: 'printer', x: 7.2, y: 7.5, z: 0.7, floor: 0, band: 2 },
    { id: 'lamp', name: 'Bedside lamp', kind: 'light', x: 10, y: 0.5, z: 0.6, floor: 0, band: 2 },
    { id: 'console', name: 'Game console', kind: 'console', x: 3.2, y: 0.4, z: 0.4, floor: 0 },
    { id: 'washer', name: 'Washing machine', kind: 'plug', x: 4.3, y: 7.6, z: 0.5, floor: 0, band: 2 },
  ],
  learned: null,
};

export const STARTERS = {
  '1-bedroom': [room('r1', 'Living room', 0, 0, 5, 4), room('r2', 'Kitchen', 0, 4, 3, 3), room('r3', 'Hall', 3, 4, 2, 3), room('r4', 'Bathroom', 5, 4, 2, 3), room('r5', 'Bedroom', 5, 0, 4, 4)],
  '2-bedroom': [room('r1', 'Living room', 0, 0, 5, 4.5), room('r2', 'Kitchen', 0, 4.5, 3.5, 3.5), room('r3', 'Bathroom', 3.5, 4.5, 1.5, 3.5), room('r4', 'Hall', 5, 0, 1.5, 8), room('r5', 'Bedroom 1', 6.5, 0, 4, 4), room('r6', 'Bedroom 2', 6.5, 4, 4, 4)],
  '3-bedroom': [room('r1', 'Living room', 0, 0, 6, 4.5), room('r2', 'Kitchen', 0, 6, 4, 3.5), room('r3', 'Hall', 0, 4.5, 11, 1.5), room('r4', 'Bathroom', 4, 6, 2, 3.5), room('r5', 'Bedroom 1', 6, 0, 5, 4.5), room('r6', 'Bedroom 2', 6, 6, 2.5, 3.5), room('r7', 'Bedroom 3', 8.5, 6, 2.5, 3.5)],
};
