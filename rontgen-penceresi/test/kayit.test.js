import assert from 'node:assert/strict';
import test from 'node:test';

// Tarayıcı taklidi: tuvalin boyut değişimlerini ve çizimlerini yazar.
let kaydedilen = null;
class Tuval {
  boyutlar = [];
  cizim = [];
  #w = 300;
  #h = 150;
  get width() { return this.#w; }
  set width(v) { this.#w = v; this.boyutlar.push(`en ${v}`); }
  get height() { return this.#h; }
  set height(v) { this.#h = v; this.boyutlar.push(`boy ${v}`); }
  getContext() { return { canvas: this, fillRect() {}, drawImage: (_, ...yer) => this.cizim.push(yer.map(Math.round)) }; }
  captureStream() { kaydedilen = this; return { getVideoTracks: () => [], addTrack() {} }; }
  toBlob(tamam) { tamam({}); }
}
globalThis.window = {};
globalThis.document = { createElement: () => new Tuval() };
globalThis.MediaRecorder = class {
  static isTypeSupported = () => true;
  state = 'inactive';
  start() { this.state = 'recording'; }
};
const { Kayit, fotograf } = await import('../js/kayit.js');

const katman = (width, height) => [{ width, height }, { width, height }];
function basla(w, h) {
  const k = new Kayit();
  k.basla(katman(w, h), null);
  assert.deepEqual(kaydedilen.cizim.at(-1).slice(0, 2), [0, 0]); // ilk kare boş kalmaz
  kaydedilen.boyutlar.length = 0;
  return k;
}

test('kayıt sürerken ekran dönse de video boyutu değişmez, görüntü ortaya sığar', () => {
  const k = basla(1600, 900);
  k.kare(katman(900, 1600));
  assert.deepEqual(kaydedilen.boyutlar, []);
  assert.deepEqual([kaydedilen.width, kaydedilen.height], [1280, 720]);
  assert.deepEqual(kaydedilen.cizim.at(-1), [438, 0, 405, 720]);
});

test('kayıt sürerken çekilen fotoğraf videoya dokunmaz', async () => {
  basla(1600, 900);
  const video = kaydedilen;
  await fotograf(katman(1600, 900));
  assert.deepEqual(video.boyutlar, []);
});

test('tek sayılı ekran boyutu kenarda siyah çizgi bırakmaz', () => {
  const k = basla(1201, 611);
  k.kare(katman(1201, 611));
  assert.deepEqual(kaydedilen.cizim.at(-1), [0, 0, kaydedilen.width, kaydedilen.height]);
});
