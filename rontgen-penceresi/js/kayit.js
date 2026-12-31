// Video kaydı ve fotoğraf: görüntü, pencereler ve çizgiler tek tuvalde birleşir; arayüz düğmeleri girmez.

const EN_UZUN = 1280;
// Önce her yerde açılan H.264; yalnız "video/mp4" demek Chrome'da VP9 çıkarabildiğinden sonlarda.
const TURLER = [
  'video/mp4;codecs=avc1.640028,mp4a.40.2',
  'video/mp4;codecs=avc1.42E01F,mp4a.40.2',
  'video/mp4;codecs=avc1.42E01F,opus',
  'video/webm;codecs=vp9,opus',
  'video/webm;codecs=vp8,opus',
  'video/mp4',
  'video/webm',
];

function tuvalAc([a], enUzun) {
  const o = Math.min(1, enUzun / Math.max(a.width, a.height));
  const tuval = document.createElement('canvas');
  tuval.width = Math.round((a.width * o) / 2) * 2;
  tuval.height = Math.round((a.height * o) / 2) * 2;
  return tuval.getContext('2d', { alpha: false });
}

// Tuvalin boyutu değişmez: kayıt sürerken değişirse video bozulur. Ekran dönerse görüntü ortaya sığar.
function birlestir(c, katmanlar) {
  const { width: w, height: h } = c.canvas;
  const [a] = katmanlar;
  const o = Math.min(w / a.width, h / a.height);
  const gw = w - a.width * o < 3 ? w : a.width * o;
  const gh = h - a.height * o < 3 ? h : a.height * o;
  c.fillRect(0, 0, w, h);
  c.imageSmoothingQuality = 'high';
  for (const k of katmanlar) c.drawImage(k, (w - gw) / 2, (h - gh) / 2, gw, gh);
}

export const kayitVar = () => typeof MediaRecorder !== 'undefined' && !!document.createElement('canvas').captureStream;

export class Kayit {
  basla(katmanlar, sesAkisi) {
    this.c = tuvalAc(katmanlar, EN_UZUN);
    birlestir(this.c, katmanlar);
    const akis = this.c.canvas.captureStream(30);
    this.goruntu = akis.getVideoTracks();
    for (const iz of sesAkisi?.getAudioTracks() || []) akis.addTrack(iz);
    const mimeType = TURLER.find((t) => MediaRecorder.isTypeSupported(t));
    this.r = new MediaRecorder(akis, { mimeType, videoBitsPerSecond: 9e6, audioBitsPerSecond: 128e3 });
    this.parca = [];
    this.r.ondataavailable = (e) => e.data.size && this.parca.push(e.data);
    this.r.start(1000);
    this.bas = performance.now();
  }
  get suruyor() {
    return this.r?.state === 'recording';
  }
  get sure() {
    return (performance.now() - this.bas) / 1000;
  }
  kare(katmanlar) {
    if (this.suruyor) birlestir(this.c, katmanlar);
  }
  bitir() {
    return new Promise((tamam) => {
      this.r.onstop = () => {
        for (const iz of this.goruntu) iz.stop();
        const tur = (this.r.mimeType || 'video/webm').split(';')[0];
        tamam({ blob: new Blob(this.parca, { type: tur }), uzanti: tur.includes('mp4') ? 'mp4' : 'webm', tur: 'video' });
        this.parca = [];
        this.c = null;
      };
      this.r.stop();
    });
  }
}

export function fotograf(katmanlar) {
  const c = tuvalAc(katmanlar, 2560);
  birlestir(c, katmanlar);
  return new Promise((tamam) => c.canvas.toBlob((blob) => tamam({ blob, uzanti: 'png', tur: 'foto' }), 'image/png'));
}

export function dosyaAdi(uzanti, an = new Date()) {
  const p = (x) => String(x).padStart(2, '0');
  return `rontgen-${an.getFullYear()}-${p(an.getMonth() + 1)}-${p(an.getDate())}-${p(an.getHours())}${p(an.getMinutes())}${p(an.getSeconds())}.${uzanti}`;
}

// claude.ai sayfalarında dosya, izin sorularak indirilir; başka yerde sıradan bağlantıyla.
const indirme = window.claude?.use ? window.claude.use('downloads').catch(() => null) : null;
const HATA = {
  declined: 'Kaydetme onaylanmadı. Dosya burada duruyor, düğmeye yeniden basabilirsin.',
  rate_limited: 'Az önceki kaydetme sorusu hâlâ açık. Birkaç saniye sonra yeniden dene.',
  too_large: 'Kayıt çok büyük. Daha kısa bir video çek.',
  host_unavailable: 'Claude’un bu uygulaması dosya kaydedemiyor. Sayfayı tarayıcıda aç.',
};

export async function kaydet({ blob, uzanti, tur }) {
  const ad = dosyaAdi(uzanti);
  if (indirme) {
    const d = await indirme;
    if (!d) return { olmadi: `Bu görünümde dosya kaydedilemiyor. ${tur === 'video' ? 'Videoya' : 'Fotoğrafa'} sağ tıklayıp kaydetmeyi dene.` };
    try {
      await d.save({ filename: ad, data: blob });
      return { oldu: `${ad} kaydedildi.` };
    } catch (h) {
      return { olmadi: HATA[h?.code] || 'Kaydedilemedi. Yeniden dene.' };
    }
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = ad;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
  return { oldu: `${ad} indirildi.` };
}
