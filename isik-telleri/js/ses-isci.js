// Ses işçisi: nota örneklerini, çizimi aksatmadan arka planda hazırlar.

import { tiniYap } from './tini.js';

self.onmessage = ({ data: { tini, nota, sr } }) => {
  const kanallar = tiniYap(tini, nota, sr);
  self.postMessage({ tini, nota, kanallar }, kanallar.map((y) => y.buffer));
};
