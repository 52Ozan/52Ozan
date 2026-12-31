// Takip işçisi: çizim akıcı kalsın diye ayrı iş parçacığında çalışır.
// MediaPipe HandLandmarker + FaceLandmarker, tümüyle bu cihazda.

// Eski Safari işçide WebGL açamaz ve kitaplık bunu söylemeden sonsuza dek bekler. İlk iş bu
// denenir: WebKit'in bir sürümü, işçi başlarken istenmeyen WebGL'i sonradan vermiyor.
const webglVar = typeof OffscreenCanvas !== 'undefined' && !!new OffscreenCanvas(1, 1).getContext('webgl2');

self.exports = {};
importScripts('../kutuphane/vision_bundle.js');

(() => {
  const { HandLandmarker, FaceLandmarker } = self.exports;
  let parca = null; // { wasm, elModeli, yuzModeli, yukleyici }
  let takim = null; // { el, yuz }
  let sonAn = 0; // kitaplık zaman damgasının hep artmasını ister
  let hataSay = 0;

  async function kur() {
    if (!webglVar) throw new Error('işçide WebGL yok');
    const yer = { wasmLoaderPath: parca.yukleyici, wasmBinaryPath: 'vision_wasm_internal.wasm' };
    // Kitaplık dosyayı yeniden indirmesin diye inmiş baytlar elden verilir.
    const taban = (model) => {
      self.Module = { wasmBinary: parca.wasm.slice(0) };
      return {
        baseOptions: { modelAssetBuffer: new Uint8Array(model.slice(0)), delegate: 'CPU' },
        runningMode: 'VIDEO',
        // Tuval elden verilir: kitaplık iPhone'daki Chrome'u tanımayıp işçide olmayan "document"ı arıyor.
        canvas: new OffscreenCanvas(1, 1),
      };
    };
    const el = await HandLandmarker.createFromOptions(yer, {
      ...taban(parca.elModeli),
      numHands: 2,
      minHandDetectionConfidence: 0.4,
      minHandPresenceConfidence: 0.4,
      minTrackingConfidence: 0.4,
    });
    let yuz;
    try {
      yuz = await FaceLandmarker.createFromOptions(yer, {
        ...taban(parca.yuzModeli),
        numFaces: 1,
        outputFacialTransformationMatrixes: true,
        minFaceDetectionConfidence: 0.4,
        minFacePresenceConfidence: 0.4,
        minTrackingConfidence: 0.4,
      });
    } catch (h) {
      el.close();
      throw h;
    }
    return { el, yuz };
  }

  // ne: 1 eller, 2 yüz, 3 ikisi
  const bak = (t, resim, ne = 3) => {
    const bas = performance.now();
    const e = ne & 1 ? t.el.detectForVideo(resim, sonAn) : null;
    const ara = performance.now();
    const y = ne & 2 ? t.yuz.detectForVideo(resim, sonAn) : null;
    const m = y?.facialTransformationMatrixes?.[0];
    return {
      ne,
      isaret: e?.landmarks,
      dunya: e?.worldLandmarks,
      guven: e?.handedness.map((h) => h[0].score),
      yuz: y?.faceLandmarks[0] && m ? { nokta: y.faceLandmarks[0], matris: Array.from(m.data) } : null,
      sureEl: ara - bas,
      sureYuz: performance.now() - ara,
    };
  };
  self.onmessage = async ({ data: m }) => {
    try {
      if (m.tur === 'kur') {
        parca = m;
        takim = await kur();
        // Bu tarayıcıda işçi içinde gerçekten çalışıyor mu? Çalışmazsa hata döner, sayfa kendi içinde dener.
        const bos = new OffscreenCanvas(64, 64);
        bos.getContext('2d').fillRect(0, 0, 64, 64);
        sonAn++;
        bak(takim, bos);
        self.postMessage({ tur: 'hazir' });
        return;
      }
      if (m.tur === 'kare') {
        sonAn = Math.max(sonAn + 1, m.an);
        const r = bak(takim, m.resim, m.ne);
        m.resim.close?.();
        hataSay = 0;
        self.postMessage({ tur: 'sonuc', no: m.no, ...r });
      }
    } catch (h) {
      self.postMessage({ tur: 'hata', no: m.no, ileti: String(h?.message || h) });
      // Takip bozulduysa baştan kur.
      if (m.tur === 'kare' && ++hataSay === 4) takim = await kur().catch(() => takim);
    }
  };
})();
