// El takibi işçisi: çizim akıcı kalsın diye ayrı iş parçacığında çalışır.
// MediaPipe HandLandmarker, tümüyle bu cihazda.

self.exports = {};
importScripts('../kutuphane/vision_bundle.js');

(() => {
  const { HandLandmarker } = self.exports;
  let parca = null; // { wasm, model, yukleyici }
  let el = null;
  let motor = 'CPU';
  let denendi = false;
  let sonAn = 0; // kitaplık zaman damgasının hep artmasını ister
  let hataSay = 0;
  const sureler = [];

  async function kur(delege) {
    // Kitaplık dosyayı yeniden indirmesin diye inmiş baytlar elden verilir.
    self.Module = { wasmBinary: parca.wasm.slice(0) };
    return HandLandmarker.createFromOptions(
      { wasmLoaderPath: parca.yukleyici, wasmBinaryPath: 'vision_wasm_internal.wasm' },
      {
        baseOptions: { modelAssetBuffer: new Uint8Array(parca.model.slice(0)), delegate: delege },
        runningMode: 'VIDEO',
        numHands: 2,
        // Eli kolay ara, bulduğunu sıkı doğrula: L tutan el sıfırdan da yakalansın, gövde el sanılmasın.
        minHandDetectionConfidence: 0.12,
        minHandPresenceConfidence: 0.63,
        minTrackingConfidence: 0.4,
      },
    );
  }

  const ortanca = (d) => [...d].sort((a, b) => a - b)[d.length >> 1];

  // İşlemci yavaş kalırsa ekran kartını bir kez dener, hızlı olanda kalır.
  async function gerekirseGec() {
    if (denendi || sureler.length < 25) return;
    const once = ortanca(sureler);
    if (once < 38) {
      sureler.length = 0;
      return;
    }
    denendi = true;
    let yeni;
    try {
      yeni = await kur('GPU');
      const t = new OffscreenCanvas(256, 256);
      t.getContext('2d').fillRect(0, 0, 256, 256);
      for (let i = 0; i < 3; i++) yeni.detectForVideo(t, ++sonAn);
    } catch {
      yeni?.close();
      return;
    }
    const eski = el;
    el = yeni;
    motor = 'GPU';
    sureler.length = 0;
    self.karar = () => {
      // Belirgin yavaşsa uzatmadan dön (ilk iki kare gölgelendirici derlemesiyle geçer).
      const kotu = sureler.length > 5 && ortanca(sureler.slice(2)) > once * 1.5;
      if (sureler.length < 20 && !kotu) return;
      self.karar = null;
      if (ortanca(sureler) < once * 0.85) return eski.close();
      el.close();
      el = eski;
      motor = 'CPU';
    };
  }

  self.onmessage = async ({ data: m }) => {
    try {
      if (m.tur === 'kur') {
        parca = m;
        el = await kur('CPU');
        // Bu tarayıcıda işçi içinde gerçekten çalışıyor mu? Çalışmazsa hata döner, sayfa kendi içinde dener.
        const bos = new OffscreenCanvas(64, 64);
        bos.getContext('2d').fillRect(0, 0, 64, 64);
        el.detectForVideo(bos, ++sonAn);
        self.postMessage({ tur: 'hazir' });
        return;
      }
      if (m.tur === 'kare') {
        const bas = performance.now();
        sonAn = Math.max(sonAn + 1, m.an);
        const r = el.detectForVideo(m.resim, sonAn);
        m.resim.close();
        const sure = performance.now() - bas;
        hataSay = 0;
        sureler.push(sure);
        self.postMessage({ tur: 'sonuc', no: m.no, sure, motor, isaret: r.landmarks, dunya: r.worldLandmarks, guven: r.handedness.map((h) => h[0].score) });
        self.karar?.();
        await gerekirseGec();
      }
    } catch (h) {
      self.postMessage({ tur: 'hata', no: m.no, ileti: String(h?.message || h) });
      // Takip bozulduysa baştan kur.
      if (m.tur === 'kare' && ++hataSay === 4) {
        self.karar = null;
        motor = 'CPU';
        el = await kur('CPU').catch(() => el);
      }
    }
  };
})();
