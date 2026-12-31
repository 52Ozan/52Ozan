// Uygulamanın akışı: ekranlar, kamera ya da video, takip, çizim döngüsü ve kayıt.

import { ElIzleyici, Takip, TOPLAM_BAYT, destekVar } from './takip.js';
import { Pencere } from './pencere.js';
import { Sahne } from './cizim.js';
import { dokuYeri, sigdir } from './yerlesim.js';
import { Kayit, indir, kayitVar } from './kayit.js';
import { Gosteri } from './gosteri.js';

const $ = (id) => document.getElementById(id);
const govde = document.body;
const kaynak = $('kaynak'); // kamera ya da seçilen video
const simdi = () => performance.now() / 1000;
const DEPO = 'renkli-kadraj';
const dokunmatik = matchMedia('(pointer: coarse)').matches;

let sahne = null;
let gosteri = null;
const izleyici = new ElIzleyici();
const pencere = new Pencere();

let ekran = 'giris'; // giris | kamera | video
let takip = null;
let akis = null;
let ayna = true;
let yer = null; // görüntünün ekrandaki yeri
let bekleyen = null; // takibe yollanan, sonucu beklenen kare
let sirada = null; // takip meşgulken gelen en yeni kare
let kilitli = true;
let eller = [];
let ellerAn = -9;
let iskelet = true;
let kayit = null;

// ------------------------------------------------------------------ yerleşim

function yerlestir() {
  const [W, H, dpr] = [innerWidth, innerHeight, Math.min(3, devicePixelRatio || 1)];
  if (ekran === 'giris') {
    yer = null;
    return gosteri?.boyutla(W, H, dpr);
  }
  if (!kaynak.videoWidth || kayit) return; // kayıt sürerken tuvalin boyu değişmez
  yer = { ...sigdir(W, H, kaynak.videoWidth, kaynak.videoHeight), ayna };
  Object.assign($('sahne').style, { left: `${yer.x}px`, top: `${yer.y}px`, width: `${yer.w}px`, height: `${yer.h}px` });
  sahne.boyutla(yer.w, yer.h, dpr);
}

// ------------------------------------------------------------------ ekranlar

function ekranSec(yeni) {
  ekran = yeni;
  govde.dataset.ekran = yeni;
  $('cekim').hidden = yeni === 'giris';
  $('kaydet').hidden = !kayitVar();
  $('cevir').hidden = true;
  eller = [];
  bekleyen = sirada = null;
  izleyici.sifirla();
  pencere.sifirla();
  if (yeni === 'giris') gosteri?.basla();
  else gosteri?.dur();
  yerlestir();
  uyandir();
  ipucu.basla();
}

function uyar(metin) {
  $('uyari').textContent = metin;
  $('uyari').hidden = !metin;
}

function cik() {
  if (kayit || sayac) kaydiBitir(false);
  kaynagiBirak();
  ekranSec('giris');
  $('kameraAc').focus({ preventScroll: true });
}

// ------------------------------------------------------------------ ipucu

const ipucu = {
  bas: 0,
  sonEl: 0,
  acildi: false,
  basla() {
    this.bas = this.sonEl = simdi();
    this.acildi = false;
    this.yaz('');
  },
  yaz(metin) {
    $('ipucu').hidden = !metin;
    if ($('ipucuMetni').textContent !== metin) $('ipucuMetni').textContent = metin;
  },
  izle(t) {
    if (ekran === 'giris' || !takip?.hazir || kayit || sayac) return;
    if (eller.length > 1) {
      this.acildi = true;
      this.sonEl = t;
    }
    if (ekran === 'video') return this.yaz(!this.acildi && t - this.bas > 6 ? 'Bu videoda iki el birden görünmüyor. İki elin de kadrajda olduğu bir video seç.' : '');
    if (this.acildi) return this.yaz('');
    if (eller.length) return this.yaz('Öteki elini de kaldır.');
    if (t - this.bas > 9) return this.yaz('Ellerin görünmüyor. Biraz geri çekil, avuçlarını kameraya dön. Oda karanlıksa bir ışık aç.');
    this.yaz(
      dokunmatik && innerHeight > innerWidth
        ? 'Telefonu bir yere daya, geri çekil ve iki elini kaldır.'
        : 'İki elini kaldır. Başparmak ve işaret parmağı uçların pencerenin köşeleri olacak.',
    );
  },
};

// ------------------------------------------------------------------ takip

async function takibiHazirla() {
  if (takip) return;
  if (!destekVar()) {
    cik();
    return uyar('Bu tarayıcı el takibini çalıştıramıyor. Güncel bir Chrome, Safari ya da Firefox ile aç.');
  }
  const bu = (takip = new Takip({ sonuc: sonucGeldi }));
  const mb = (x) => (x / 1e6).toFixed(0);
  try {
    await bu.yukle((oran) => {
      if (ekran === 'giris') return;
      $('inen').hidden = false;
      $('inen').value = oran;
      ipucu.yaz(oran < 1 ? `El takibi iniyor: ${mb(oran * TOPLAM_BAYT)} / ${mb(TOPLAM_BAYT)} MB` : 'El takibi açılıyor.');
    });
    ipucu.basla();
    if (ekran === 'video') bastanOynat();
  } catch (h) {
    console.warn('El takibi açılamadı:', h);
    takip = null;
    if (ekran === 'giris') return;
    cik();
    uyar('El takibi yüklenemedi. Bağlantını kontrol edip yeniden dene.');
  } finally {
    $('inen').hidden = true;
  }
}

function kareleriDinle() {
  if (!kaynak.requestVideoFrameCallback) return;
  const bu = (kareleriDinle.no = (kareleriDinle.no || 0) + 1);
  const f = (an, bilgi) => {
    if (bu !== kareleriDinle.no) return;
    // Karenin çekildiği an bilinirse hızlar daha doğru ölçülür.
    const c = bilgi.captureTime;
    kareGeldi((c && an - c > 0 && an - c < 250 ? c : an) / 1000);
    kaynak.requestVideoFrameCallback(f);
  };
  kaynak.requestVideoFrameCallback(f);
}

let sonKareAn = 0;
function kareGeldi(an) {
  const vw = kaynak.videoWidth;
  const vh = kaynak.videoHeight;
  if (ekran === 'giris' || !vw) return;
  if (!yer || yer.vw !== vw || yer.vh !== vh) yerlestir(); // telefon döndü ya da kamera değişti
  if (!yer) return;
  an = sonKareAn = Math.max(an, sonKareAn + 0.001);

  if (!takip?.hazir) return sahne.kareYukle(kaynak);
  if (bekleyen && an - bekleyen.an > 1.5) {
    bekleyen = sirada = null;
    takip.mesgul = false;
  }
  // Takip hızlıysa ekranda tam da takip edilen kare gösterilir: pencere parmaktan kaymaz.
  // Yavaşsa görüntü akıcı kalsın diye canlı gösterilir.
  kilitli = takip.sure < (kilitli ? 66 : 50);
  // Tek bir sonuç uzun sürerse (işçi ekran kartını denerken) görüntü donmasın, o arada canlı gösterilsin.
  const takildi = bekleyen !== null && an - bekleyen.an > 0.25;
  if (takildi) bekleyen.doku = null;
  const tut = kilitli && !takildi;
  if (!tut) sahne.kareYukle(kaynak);
  takipKaresi(vw, vh);
  const kare = { an, yer, doku: tut ? sahne.kareYukle(kaynak, bekleyen?.doku ?? null) : null };
  if (takip.mesgul) sirada = kare; // sonuç gelir gelmez yollanır
  else takibeYolla(kare);
}

function takibeYolla(kare) {
  sirada = null;
  bekleyen = kare;
  if (takip.gonder(girdi, kare.an * 1000) === null) bekleyen = null;
}

const girdi = typeof OffscreenCanvas === 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(2, 2);
const girdiC = girdi.getContext('2d', { alpha: false });
const isikOlcer = document.createElement('canvas');
isikOlcer.width = 16;
isikOlcer.height = 12;
const olcerC = isikOlcer.getContext('2d', { willReadFrequently: true });
let kazanc = 1;
let kareSay = 0;

// Takibe giden küçük kopyayı hazırlar. Karanlık odada aydınlatılır; ekrandaki görüntü değişmez.
function takipKaresi(vw, vh) {
  const o = Math.min(1, 640 / Math.max(vw, vh));
  const w = Math.round(vw * o);
  const h = Math.round(vh * o);
  if (girdi.width !== w || girdi.height !== h) {
    girdi.width = w;
    girdi.height = h;
  }
  girdiC.globalCompositeOperation = 'copy';
  girdiC.globalAlpha = 1;
  girdiC.drawImage(kaynak, 0, 0, w, h);
  girdiC.globalCompositeOperation = 'lighter';
  for (let kalan = kazanc - 1; kalan > 0.05; kalan--) {
    girdiC.globalAlpha = Math.min(1, kalan);
    girdiC.drawImage(kaynak, 0, 0, w, h);
  }
  if (kareSay++ % 15 === 0) {
    olcerC.drawImage(kaynak, 0, 0, 16, 12);
    const p = olcerC.getImageData(0, 0, 16, 12).data;
    let top = 0;
    for (let i = 0; i < p.length; i += 4) top += p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11;
    const hedef = Math.min(3, Math.max(1, 105 / (top / 192 + 1)));
    kazanc += (hedef - kazanc) * (kareSay < 3 ? 1 : 0.35);
  }
}

function sonucGeldi(r) {
  const b = bekleyen;
  bekleyen = null;
  if (!b || ekran === 'giris') return;
  if (b.doku !== null) sahne.kareGoster(b.doku);
  eller = izleyici.guncelle(r, b.yer, b.an);
  ellerAn = simdi();
  pencere.guncelle(eller);
  if (sirada) takibeYolla(sirada);
}

// ------------------------------------------------------------------ kamera

const HATA = {
  NotAllowedError:
    'Kamera izni alınamadı. İzin penceresinde Kabul dediysen düğmeye bir kez daha bas. Claude’un telefon uygulamasında kamera çalışmaz: sayfayı Safari ya da Chrome’da aç veya Video seç ile ellerinin göründüğü bir video kullan.',
  NotFoundError: 'Bu cihazda kamera bulunamadı. Bir kamera takıp yeniden dene ya da video seç.',
  NotReadableError: 'Kamera şu an başka bir uygulamada açık. Onu kapatıp yeniden dene.',
  yok: 'Bu tarayıcı kameraya erişemiyor. Sayfayı Safari ya da Chrome’da aç ya da video seç.',
};
HATA.SecurityError = HATA.NotAllowedError;

const kameraIste = (secim) =>
  navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 }, ...secim }, audio: false });

async function kameraAc(secim = { facingMode: 'user' }) {
  uyar('');
  if (!navigator.mediaDevices?.getUserMedia) return uyar(HATA.yok);
  $('kameraAc').disabled = true;
  try {
    izinIstendi(true);
    const yeni = await kameraIste(secim);
    izinIstendi(false);
    kaynagiBirak();
    akis = yeni;
    kaynak.muted = true;
    kaynak.srcObject = akis;
    await kaynak.play();
  } catch (h) {
    console.warn('Kamera açılamadı:', h);
    kaynagiBirak();
    if (ekran !== 'giris') ekranSec('giris');
    return uyar(HATA[h.name] || `Kamera açılamadı (${h.name || h.message}). Sayfayı yenileyip yeniden dene.`);
  } finally {
    $('kameraAc').disabled = false;
  }
  const iz = akis.getVideoTracks()[0];
  ayna = iz.getSettings?.().facingMode !== 'environment';
  iz.addEventListener('ended', () => {
    if (ekran !== 'kamera' || iz !== akis?.getVideoTracks()[0]) return;
    cik();
    uyar('Kameranın bağlantısı koptu. Kamerayı aç düğmesiyle yeniden bağlan.');
  });
  ekranSec('kamera');
  kareleriDinle();
  uyanikTut();
  kameralariSay();
  takibiHazirla();
}

let kameralar = [];
async function kameralariSay() {
  try {
    kameralar = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput' && d.deviceId);
  } catch {
    kameralar = [];
  }
  $('cevir').hidden = kameralar.length < 2 || ekran !== 'kamera';
}

// Telefonda ön ve arka kamera arasında, bilgisayarda takılı kameralar arasında geçer.
function kamerayiDegistir() {
  if (kayit) return;
  const ayarlar = akis.getVideoTracks()[0].getSettings();
  if (dokunmatik) return kameraAc({ facingMode: ayna ? 'environment' : 'user' });
  const i = kameralar.findIndex((k) => k.deviceId === ayarlar.deviceId);
  kameraAc({ deviceId: { exact: kameralar[(i + 1) % kameralar.length].deviceId } });
}

function kaynagiBirak() {
  kareleriDinle.no = (kareleriDinle.no || 0) + 1;
  for (const iz of akis?.getTracks() || []) iz.stop();
  akis = null;
  kaynak.pause();
  kaynak.srcObject = null;
  if (kaynak.src) {
    URL.revokeObjectURL(kaynak.src);
    kaynak.removeAttribute('src');
    kaynak.load();
  }
  kilit?.release?.().catch(() => {});
  kilit = null;
}

// Çekim sürerken ekran kararmasın.
let kilit = null;
async function uyanikTut() {
  try {
    kilit = await navigator.wakeLock?.request('screen');
  } catch {
    /* izin yok */
  }
}

// Kamera izni verilince sayfa yenilenebiliyor; dönüşte kullanıcı nerede kaldığını bilsin.
function izinIstendi(evet) {
  try {
    if (evet) sessionStorage.setItem(DEPO + '-izin', Date.now());
    else sessionStorage.removeItem(DEPO + '-izin');
  } catch {
    /* gizli pencere: hatırlamadan da çalışır */
  }
}

// ------------------------------------------------------------------ video dosyası

let sesDugumu = null; // videonun sesi hem duyulsun hem kayda girsin
function sesHazirla() {
  const Baglam = window.AudioContext || window.webkitAudioContext;
  if (!Baglam) return;
  try {
    if (!sesDugumu) {
      const c = new Baglam();
      const cikis = c.createMediaStreamDestination();
      const giris = c.createMediaElementSource(kaynak);
      giris.connect(c.destination);
      giris.connect(cikis);
      sesDugumu = { c, iz: cikis.stream.getAudioTracks()[0] };
    }
    sesDugumu.c.resume().catch(() => {});
  } catch {
    sesDugumu = null;
  }
}

async function videoAc(dosya) {
  uyar('');
  kaynagiBirak();
  ayna = false;
  kaynak.loop = true;
  kaynak.src = URL.createObjectURL(dosya);
  try {
    await new Promise((tamam, olmadi) => {
      kaynak.onloadeddata = tamam;
      kaynak.onerror = () => olmadi(new Error('açılamadı'));
    });
  } catch {
    kaynagiBirak();
    return uyar('Bu video bu tarayıcıda açılamadı. MP4 biçiminde başka bir video dene.');
  } finally {
    kaynak.onloadeddata = kaynak.onerror = null;
  }
  ekranSec('video');
  sahne.kareYukle(kaynak);
  kareleriDinle();
  if (takip?.hazir) bastanOynat();
  else takibiHazirla();
}

async function bastanOynat() {
  izleyici.sifirla();
  kaynak.currentTime = 0;
  kaynak.muted = sesDugumu?.c.state !== 'running';
  await kaynak.play().catch(() => {
    kaynak.muted = true;
    return kaynak.play().catch(() => {});
  });
}

// ------------------------------------------------------------------ kayıt

let sayac = null;
let sonKayit = null;

const kaydetYaz = (metin) => ($('kaydet').querySelector('span').textContent = metin);

function kaydetTikla() {
  if (sayac || kayit) return kaydiBitir(true);
  if (ekran === 'video') return kaydiBaslat();
  // Kamerada geri çekilip elleri kaldıracak kadar süre
  let kalan = 3;
  const say = () => {
    if (!kalan) {
      sayac = null;
      return kaydiBaslat();
    }
    ipucu.yaz(String(kalan));
    kaydetYaz('Vazgeç');
    $('ipucu').classList.add('sayac');
    kalan--;
    sayac = setTimeout(say, 1000);
  };
  say();
}

async function kaydiBaslat() {
  ipucu.yaz('');
  $('ipucu').classList.remove('sayac');
  if (ekran === 'video') {
    kaynak.loop = false;
    kaynak.addEventListener('ended', videoBitti, { once: true });
    await bastanOynat();
  }
  kayit = new Kayit();
  try {
    kayit.basla($('sahne'), ekran === 'video' && !kaynak.muted ? sesDugumu?.iz.clone() : null);
  } catch (h) {
    console.warn('Kayıt başlamadı:', h);
    kayit = null;
    kaydetYaz('Kaydet');
    return ipucu.yaz('Bu tarayıcı kayıt yapamıyor. Ekran kaydı alabilirsin.');
  }
  govde.classList.add('kayitta');
}

const videoBitti = () => kayit && kaydiBitir(true);

async function kaydiBitir(goster) {
  clearTimeout(sayac);
  sayac = null;
  $('ipucu').classList.remove('sayac');
  ipucu.yaz('');
  kaydetYaz('Kaydet');
  govde.classList.remove('kayitta');
  kaynak.removeEventListener('ended', videoBitti);
  const bu = kayit;
  if (!bu) return;
  const sonuc = await bu.bitir().catch((h) => console.warn('Kayıt alınamadı:', h));
  kayit = null;
  yerlestir();
  if (ekran === 'video') {
    kaynak.loop = true;
    kaynak.pause();
  }
  if (!goster || !sonuc) return;
  const z = new Date();
  const iki = (n) => String(n).padStart(2, '0');
  sonKayit = { dosya: sonuc.dosya, ad: `renkli-kadraj-${z.getFullYear()}-${iki(z.getMonth() + 1)}-${iki(z.getDate())}-${iki(z.getHours())}${iki(z.getMinutes())}.${sonuc.uzanti}` };
  $('onizleme').src = URL.createObjectURL(sonuc.dosya);
  $('onizleme').play().catch(() => {});
  $('sonucNot').hidden = true;
  $('sonuc').hidden = false;
  $('indir').focus({ preventScroll: true });
}

async function indirTikla() {
  $('indir').disabled = true;
  const yaz = (metin) => {
    $('sonucNot').textContent = metin;
    $('sonucNot').hidden = !metin;
  };
  yaz('');
  try {
    await indir(sonKayit.dosya, sonKayit.ad);
    yaz('Video indirildi.');
  } catch (h) {
    if (h.code === 'declined') return;
    console.warn('İndirilemedi:', h);
    yaz(h.code === 'rate_limited' ? 'Açık bir indirme penceresi var. Onu kapatıp yeniden dene.' : 'Bu görünümden dosya indirilemiyor. Sayfayı Safari ya da Chrome’da açıp yeniden kaydet.');
  } finally {
    $('indir').disabled = false;
  }
}

function sonucuKapat() {
  URL.revokeObjectURL($('onizleme').src);
  $('onizleme').removeAttribute('src');
  $('onizleme').load();
  $('sonuc').hidden = true;
  sonKayit = null;
  if (ekran === 'video') bastanOynat();
  $('kaydet').focus({ preventScroll: true });
}

// ------------------------------------------------------------------ çizim döngüsü

let sonT = simdi();
let sonVideoAn = -1;

function kare() {
  requestAnimationFrame(kare);
  const t = simdi();
  const dt = Math.min(0.05, t - sonT);
  sonT = t;
  if (ekran === 'giris') return gosteri.ciz(t, dt);
  if (!kaynak.requestVideoFrameCallback && kaynak.currentTime !== sonVideoAn) {
    sonVideoAn = kaynak.currentTime;
    kareGeldi(t);
  }
  if (eller.length && t - ellerAn > 0.4 && !kaynak.paused) {
    eller = [];
    pencere.guncelle(eller);
  }
  ipucu.izle(t);
  if (kayit) kaydetYaz(`Bitir ${Math.floor(kayit.sure / 60)}:${String(Math.floor(kayit.sure % 60)).padStart(2, '0')}`);
  if (yer) sahne.ciz({ yer: dokuYeri(yer), eller, pencere: pencere.adim(dt), iskelet, t });
}

// ------------------------------------------------------------------ düğmeler

$('kameraAc').onclick = () => kameraAc();
$('videoSec').onclick = () => {
  sesHazirla();
  $('dosya').click();
};
$('dosya').onchange = (e) => {
  const [dosya] = e.target.files;
  e.target.value = '';
  if (dosya) videoAc(dosya);
};
$('kaydet').onclick = kaydetTikla;
$('iskelet').onclick = () => {
  iskelet = !iskelet;
  $('iskelet').setAttribute('aria-pressed', iskelet);
};
$('cevir').onclick = kamerayiDegistir;
$('cik').onclick = cik;
$('indir').onclick = indirTikla;
$('sil').onclick = sonucuKapat;
$('sahne').onclick = () => {
  if (ekran === 'video' && !kayit && takip?.hazir) kaynak.paused ? kaynak.play() : kaynak.pause();
};

addEventListener('keydown', (e) => {
  if (e.key !== 'Escape' || ekran === 'giris') return;
  if (!$('sonuc').hidden) sonucuKapat();
  else cik();
});

// Çekim sırasında düğmeler kendiliğinden çekilir, dokununca ya da fare oynayınca döner.
let sakinlik = 0;
function uyandir() {
  govde.classList.remove('sakin');
  clearTimeout(sakinlik);
  sakinlik = setTimeout(() => ekran !== 'giris' && govde.classList.add('sakin'), 4000);
}
for (const olay of ['pointermove', 'pointerdown', 'keydown']) addEventListener(olay, uyandir, { passive: true });

document.addEventListener('visibilitychange', () => {
  if (document.hidden || !akis) return;
  kaynak.play().catch(() => {});
  if (!kilit || kilit.released) uyanikTut();
});
addEventListener('resize', yerlestir);

// ------------------------------------------------------------------ başlangıç

try {
  sahne = new Sahne($('sahne'));
  gosteri = new Gosteri(sahne, $('sahne'), $('tanitim'), document.querySelector('h1'));
  yerlestir();
  gosteri.yukle().catch((h) => console.warn('Gösteri açılamadı:', h));
  // Yazı tipi gelince ya da uyarı çıkınca yazının yeri değişir.
  new ResizeObserver(() => ekran === 'giris' && yerlestir()).observe($('uyari'));
  document.fonts?.ready.then(() => ekran === 'giris' && yerlestir());
  requestAnimationFrame(kare);
} catch (h) {
  console.warn(h);
  $('kameraAc').disabled = $('videoSec').disabled = true;
  uyar('Bu tarayıcıda WebGL2 kapalı, renkler çizilemiyor. Güncel bir Chrome, Safari ya da Firefox ile aç.');
}
try {
  const an = +sessionStorage.getItem(DEPO + '-izin');
  if (an && Date.now() - an < 90000) uyar('Kameraya izin verdiysen Kamerayı aç düğmesine bir kez daha bas.');
  sessionStorage.removeItem(DEPO + '-izin');
} catch {
  /* önemli değil */
}

// Denemeler ve tanıtım çekimi için
export const ic = {
  sahne,
  gosteri,
  pencere,
  get ekran() {
    return ekran;
  },
  get takip() {
    return takip;
  },
  get eller() {
    return eller;
  },
};
