// Takip işçisi: çizim akıcı kalsın diye ayrı iş parçacığında çalışır. Biri eli, biri yüzü izler.
// MediaPipe HandLandmarker / FaceLandmarker, tümüyle bu cihazda.

self.exports = {};
importScripts('../kutuphane/vision_bundle.js');

(() => {
  const { HandLandmarker, FaceLandmarker } = self.exports;
  let parca = null; // { ne, delege, ayar, wasm, model, yukleyici }
  let gorev = null;
  let sonAn = 0; // kitaplık zaman damgasının hep artmasını ister
  let hataSay = 0;

  function kur() {
    // Kitaplık dosyayı yeniden indirmesin diye inmiş baytlar elden verilir.
    self.Module = { wasmBinary: parca.wasm.slice(0) };
    return (parca.ne === 'yuz' ? FaceLandmarker : HandLandmarker).createFromOptions(
      { wasmLoaderPath: parca.yukleyici, wasmBinaryPath: 'vision_wasm_internal.wasm' },
      { baseOptions: { modelAssetBuffer: new Uint8Array(parca.model.slice(0)), delegate: parca.delege }, runningMode: 'VIDEO', ...parca.ayar },
    );
  }

  const sadelestir = (r) =>
    parca.ne === 'yuz'
      ? r.faceLandmarks.length && r.facialTransformationMatrixes.length
        ? { n: r.faceLandmarks[0].map((p) => ({ x: p.x, y: p.y })), matris: Array.from(r.facialTransformationMatrixes[0].data) }
        : null
      : r.landmarks.map((n, i) => ({ n, w: r.worldLandmarks[i], taraf: r.handedness[i][0].categoryName, guven: r.handedness[i][0].score }));

  self.onmessage = async ({ data: m }) => {
    try {
      if (m.tur === 'kur') {
        parca = m;
        gorev = await kur();
        // Bu tarayıcıda işçi içinde gerçekten çalışıyor mu? Çalışmazsa hata döner, sayfa kendi içinde dener.
        const bos = new OffscreenCanvas(64, 64);
        bos.getContext('2d').fillRect(0, 0, 64, 64);
        gorev.detectForVideo(bos, ++sonAn);
        self.postMessage({ tur: 'hazir' });
        return;
      }
      const bas = performance.now();
      sonAn = Math.max(sonAn + 1, m.an);
      const r = gorev.detectForVideo(m.resim, sonAn);
      m.resim.close();
      hataSay = 0;
      self.postMessage({ tur: 'sonuc', no: m.no, sure: performance.now() - bas, r: sadelestir(r) });
    } catch (h) {
      self.postMessage({ tur: 'hata', no: m.no, ileti: String(h?.message || h) });
      // Takip bozulduysa işlemcide baştan kurulur.
      if (m.tur === 'kare' && ++hataSay === 4) {
        parca.delege = 'CPU';
        gorev = await kur().catch(() => gorev);
      }
    }
  };
})();
