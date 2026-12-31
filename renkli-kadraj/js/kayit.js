// Ekranda görüneni (kamera, pencere, iskelet) video dosyasına kaydeder.

// Telefonlar ve Instagram MP4 (H.264) ister; tarayıcı yazamıyorsa WebM'e düşülür.
const H264 = ['avc1.640033', 'avc1.640028', 'avc1.42E01E'].map((k) => `video/mp4;codecs=${k}`);

function tur(ses) {
  const mp4 = ses ? ['mp4a.40.2', 'opus'].flatMap((s) => H264.map((t) => `${t},${s}`)) : H264;
  return [...mp4, 'video/mp4', `video/webm;codecs=vp9${ses ? ',opus' : ''}`, 'video/webm'].find((t) => MediaRecorder.isTypeSupported(t));
}

export const kayitVar = () => typeof MediaRecorder !== 'undefined' && !!HTMLCanvasElement.prototype.captureStream && !!tur();

export class Kayit {
  // sesIzi: video dosyasından gelen ses (kamerada yoktur)
  basla(tuval, sesIzi) {
    this.akis = tuval.captureStream(30);
    let mimeType = tur(!!sesIzi);
    if (sesIzi && mimeType) this.akis.addTrack(sesIzi);
    else mimeType = tur();
    this.yazici = new MediaRecorder(this.akis, { mimeType, videoBitsPerSecond: 12e6 });
    this.parca = [];
    this.bas = performance.now();
    this.yazici.ondataavailable = (e) => e.data.size && this.parca.push(e.data);
    this.sonuc = new Promise((tamam, olmadi) => {
      this.yazici.onstop = () => {
        const tip = (this.yazici.mimeType || mimeType).split(';')[0];
        for (const iz of this.akis.getVideoTracks()) iz.stop();
        const boy = new Blob(this.parca, { type: tip });
        if (boy.size) tamam({ dosya: boy, uzanti: tip.endsWith('mp4') ? 'mp4' : 'webm' });
        else olmadi(new Error('boş kayıt'));
      };
      this.yazici.onerror = (e) => olmadi(e.error || new Error('kayıt hatası'));
    });
    this.sonuc.catch(() => {});
    this.yazici.start(1000);
  }

  get sure() {
    return (performance.now() - this.bas) / 1000;
  }

  bitir() {
    if (this.yazici.state !== 'inactive') this.yazici.stop();
    return this.sonuc;
  }
}

// Dosyayı kullanıcıya verir. Claude sayfasında izinli indirme yolu, başka yerde düz bağlantı.
export async function indir(dosya, ad) {
  if (window.claude?.use) {
    const inis = await window.claude.use('downloads');
    if (!inis) throw Object.assign(new Error('indirme kapalı'), { code: 'unavailable' });
    await inis.save({ filename: ad, data: dosya });
    return;
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(dosya);
  a.download = ad;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
}
