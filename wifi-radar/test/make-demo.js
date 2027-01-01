// Does the walk-through of the demo home once and stores what it learned, so
// that the demo starts at once. Run with: npm run demo-home
import { writeFileSync } from 'node:fs';
import { DEMO_HOME } from '../ui/js/sim/homes.js';
import { WORLD_SEED } from '../ui/js/source/demo.js';
import { walkThrough } from './helpers.js';

const { home, test } = walkThrough(DEMO_HOME, { seed: WORLD_SEED });
writeFileSync(new URL('../ui/js/sim/demo-learned.js', import.meta.url), `// Made by test/make-demo.js. What the demo home learned in its walk-through.\nexport const DEMO_LEARNED = ${JSON.stringify(home.learned)};\n`);
console.log(`right room in the self-test: ${Math.round(test.overall * 100)}%`);
