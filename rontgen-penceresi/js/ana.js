// Uygulamanın akışı: ekranlar, kamera, takip, dokunma, ipuçları ve çizim döngüsü.

import { sahneKur } from './cizim.js';
import { cerceveCiz, imlecCiz, panelBoyu, panelCiz, panelYeri, yanHarfi, yuzCiz } from './isaret.js';
import { ElIskeleti, Kafa, carp, sinirla } from './iskelet.js';
import { Kayit, fotograf, kaydet, kayitVar } from './kayit.js';
import { cizimeHazirla, kemikleriAc } from './kemik.js';
import { ornekAc } from './ornek.js';
import { Pencereler } from './pencere.js';
import { Ses } from './ses.js';
import { ElIzleyici, Takip, TOPLAM_BAYT, coz, destekVar, indir } from './takip.js';

const $ = (id) => document.getElementById(id);
const govde = document.body;
let saat = null; // yalnız denemelerde: elle ilerletilen zaman
const simdi = () => saat ?? performance.now() / 1000;
const DEPO = 'rontgen-penceresi';
const GORUNUMLER = ['Röntgen', 'Film', 'Negatif'];
const azHareket = matchMedia('(prefers-reduced-motion: reduce)');
const dokunmatik = matchMedia('(pointer: coarse)').matches;

const ayar = { gorunum: 0, ses: true, kamera: '', ogrendi: false };
const kamera = $('kamera');
const ornekV = $('ornekV');
const cizgi = $('cizgi');
const cz = cizgi.getContext('2d');
const izleyici = new ElIzleyici();
const pencereler = new Pencereler();
const kayit = new Kayit();

let ekran = 'giris'; // giris | kamera | ornek
let sahne = null;
let aglar = null; // çizime hazır kemikler
let kafa = null;
let elYap = null; // () => yeni el iskeleti
let ornek = null; // örnek kaydın noktaları
let ses = null;
let takip = null;
let akis = null;
let ayna = true;
let W = 1;
let H = 1;
let olcek = 1; // css px -> sahne px
let cizgiOlcek = 1;
let k = 1; // yazı ve çizgi büyüklüğü
let yer = null; // karenin ekrana yerleşimi
let bekleyen = null; // takibe yollanan, sonucu beklenen kare
let eller = [];
let kafaGuc = 0;
let sonSonuc = -9; // ekranda duran karenin takip sonucu ne zaman geldi
const elCizim = new Map(); // el kimliği -> { iskelet, guc, son, ... }
const solanlar = []; // kapanan pencerelerin çerçeveleri

const duyur = (yazi) => ($('duyuru').textContent = yazi);

// ------------------------------------------------------------------ ayarlar

function oku() {
  try {
    const d = JSON.parse(localStorage.getItem(DEPO) || '{}');
    for (const a of Object.keys(ayar)) if (typeof d[a] === typeof ayar[a]) ayar[a] = d[a];
    ayar.gorunum = sinirla(ayar.gorunum | 0, 0, 2);
  } catch {
    /* gizli pencere: hatırlamadan da çalışır */
  }
}
function sakla() {
  try {
    localStorage.setItem(DEPO, JSON.stringify(ayar));
  } catch {
    /* önemli değil */
  }
}

// ------------------------------------------------------------------ yerleşim

function yerlestir() {
  if (ekran === 'giris') {
    // Dik ekranda film, yazının üstünde kalan boşluğa sığar.
    const bos = document.querySelector('#giris .metin').offsetTop - 50 - 26;
    govde.style.setProperty('--bos', `${Math.max(0, bos)}px`);
    govde.classList.toggle('filmsiz', bos < 90);
  }
  const r = $('alan').getBoundingClientRect();
  if (r.width < 2) return;
  W = r.width;
  H = r.height;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  olcek = Math.min(dpr, Math.sqrt(2.2e6 / (W * H)));
  cizgiOlcek = Math.min(dpr, Math.sqrt(5e6 / (W * H)));
  k = sinirla(Math.min(W / 1180, H / 700), ekran === 'giris' ? 0.5 : 0.72, 1.7);
  sahne?.boyutla(Math.round(W * olcek), Math.round(H * olcek));
  cizgi.width = Math.round(W * cizgiOlcek);
  cizgi.height = Math.round(H * cizgiOlcek);
  pencereler.boyutla(W, H);
  cubukKutu = kutusu('cubuk');
  ipucuKutu = kutusu('ipucu');
  if (yer) yer = yerHesapla(yer.vw, yer.vh);
}

function kutusu(id) {
  const b = $(id).getBoundingClientRect();
  return b.width ? { x: b.left - 8, y: b.top - 8, w: b.width + 16, h: b.height + 16 } : null;
}

function yerHesapla(vw, vh) {
  const s = Math.max(W / vw, H / vh);
  return { W, H, vw, vh, s, ox: (W - vw * s) / 2, oy: (H - vh * s) / 2, ayna };
}
const ekrana = (p) => ({ x: (yer.ayna ? 1 - p.x : p.x) * yer.vw * yer.s + yer.ox, y: p.y * yer.vh * yer.s + yer.oy });

// ------------------------------------------------------------------ ses

function sesAc() {
  if (!ses) {
    const Baglam = window.AudioContext || window.webkitAudioContext;
    if (!Baglam) return;
    try {
      if (navigator.audioSession) navigator.audioSession.type = 'ambient';
    } catch {
      /* desteklenmiyor */
    }
    ses = new Ses(new Baglam({ latencyHint: 'interactive' }));
    ses.sustur(!ayar.ses);
  }
  if (ses.c.state !== 'running') ses.c.resume().catch(() => {});
}
const sesli = () => (ekran === 'giris' ? null : ses);

// ------------------------------------------------------------------ pencereler

const ogren = { acti: false, tasidi: false, acilis: 0 };
const solsun = (p) => solanlar.push({ ...p, solAn: simdi() });
pencereler
  .dinle('acildi', ({ p }) => {
    p.tarama = simdi();
    sesli()?.acildi(p.id);
    ogren.acti = true;
    ogren.acilis = simdi();
    if (ekran !== 'giris') duyur('Pencere açıldı');
    dugmeler();
  })
  .dinle('vazgecti', ({ p }) => {
    sesli()?.vazgecti(p.id);
    solsun(p);
    dugmeler();
  })
  .dinle('tutuldu', () => sesli()?.tutuldu())
  .dinle('birakildi', ({ p }) => {
    sesli()?.birakildi(p.id);
    if (!ogren.tasidi && ekran !== 'giris') {
      ogren.tasidi = ayar.ogrendi = true;
      sakla();
    }
  })
  .dinle('silindi', ({ p }) => {
    sesli()?.silindi(p.id);
    solsun(p);
    if (ekran !== 'giris') duyur('Pencere silindi');
    dugmeler();
  })
  .dinle('temizlendi', ({ liste }) => {
    ses?.uguldama();
    sesli()?.silindi();
    liste.forEach(solsun);
    dugmeler();
  });

function dugmeler() {
  $('temizle').disabled = !pencereler.liste.length;
}

// ------------------------------------------------------------------ takip sonuçları

function sifirla() {
  izleyici.sifirla();
  kafa?.sifirla();
  pencereler.ellerGitti(simdi());
  eller = [];
  elCizim.clear();
  kafaGuc = 0;
}

// r: { el: [{ n, w, taraf, guven }], yuz: { n, matris } | null }
function sonucIsle(r, y, an) {
  eller = izleyici.guncelle(r.el, y, an);
  sonSonuc = simdi();
  if (r.el.length) sonEl = sonSonuc;
  if (ekran !== 'ornek') pencereler.eller(eller, simdi());
  if (!kafa) return; // kemik modeli henüz inmedi
  if (r.yuz) {
    kafa.guncelle(r.yuz.matris, r.yuz.n, y.vw, y.vh, an);
    kafa.noktalar = r.yuz.n;
    kafa.goruldu = simdi();
  } else kafa.goruldu ??= -9;
  for (const e of eller) {
    let q = elCizim.get(e.id);
    if (!q) elCizim.set(e.id, (q = { iskelet: elYap(), guc: 0 }));
    q.iskelet.hesapla(e.nokta, e.sol === y.ayna);
    q.el = e;
    q.son = simdi();
  }
}

// ------------------------------------------------------------------ örnek kayıt

let ornekTur = 0;
let ornekKare = -1;
function ornekKaresi(mediaTime) {
  if (!ornek || !sahne || ekran === 'kamera' || !ornekV.videoWidth) return;
  const i = Math.min(ornek.N - 1, Math.max(0, Math.floor(mediaTime * ornek.fps + 0.01)));
  if (i !== ornekKare) ornekIsle(i, ornekV, ornekV.videoWidth, ornekV.videoHeight);
}
function ornekIsle(i, goruntu, w, h, enCok = 90) {
  if (i < ornekKare) {
    // Başa döndü
    ornekTur++;
    izleyici.sifirla();
    pencereler.ellerGitti(simdi());
    if (ekran === 'giris') pencereler.temizle(simdi());
    ornekKare = -1;
  }
  ayna = true;
  yer = yerHesapla(ornek.vw, ornek.vh);
  if (goruntu) sahne.kareYukle(goruntu, w, h);
  // Yavaş cihazda kareler atlanabilir; noktalar atlanmaz, pencere hep aynı yerde açılır.
  for (let j = Math.max(ornekKare + 1, i - enCok); j <= i; j++) sonucIsle(ornek.kare(j), yer, (ornekTur * ornek.N + j) / ornek.fps + ornekTur);
  ornekKare = i;
}

async function ornekBaslat() {
  if (!ornek || ekran === 'kamera') return;
  if (ekran === 'giris' && azHareket.matches) return kapakGoster();
  try {
    await ornekV.play();
  } catch {
    kapakGoster(); // kendiliğinden oynatma kapalı: ilk dokunuşta yeniden denenir
  }
}

// Video oynamıyorsa girişte tek kare durur: üç pencere, yüz ve iki el.
const KAPAK = 12.6; // sn
async function kapakGoster() {
  if (ornekKare >= 0 || ekran !== 'giris') return;
  const im = new Image();
  im.src = new URL('../ornek/kapak.jpg', import.meta.url).href;
  await im.decode().catch(() => {});
  if (im.naturalWidth && ornekKare < 0 && ekran === 'giris' && sahne) ornekIsle(Math.round(KAPAK * ornek.fps), im, im.naturalWidth, im.naturalHeight, 1e4);
}
function ornekDinle() {
  if (ornekV.requestVideoFrameCallback) {
    const f = (_, b) => {
      ornekKaresi(b.mediaTime);
      ornekV.requestVideoFrameCallback(f);
    };
    ornekV.requestVideoFrameCallback(f);
  } else ornekV.elleKare = true;
}

// ------------------------------------------------------------------ ekranlar

function ekranSec(yeni) {
  ses?.uguldama();
  ekran = yeni;
  govde.dataset.ekran = yeni;
  $('uygulama').hidden = yeni === 'giris';
  pencereler.liste = [];
  pencereler.tutan.clear();
  pencereler.secili = null;
  solanlar.length = 0;
  ogren.acti = ogren.tasidi = false;
  takipAn = simdi();
  sifirla();
  yer = null;
  ornekKare = -1;
  $('cevir').hidden = true;
  dugmeler();
  yerlestir();
  uyandir();
  if (yeni === 'kamera') ornekV.pause();
  else {
    ornekV.currentTime = 0;
    ornekBaslat();
  }
}

function uyar(metin) {
  $('uyari').textContent = metin;
  $('uyari').hidden = !metin;
}

const HATA = {
  NotAllowedError: 'Kamera izni alınamadı. İzin penceresinde Kabul dediysen düğmeye bir kez daha bas. Claude’un telefon uygulamasında kamera çalışmaz; orada bu sayfayı Chrome ya da Safari’de aç.',
  NotFoundError: 'Bu cihazda kamera bulunamadı. Kamera takıp yeniden dene ya da Kamerasız dene düğmesine bas.',
  NotReadableError: 'Kamera şu an başka bir uygulamada açık. Onu kapatıp yeniden dene.',
  yok: 'Bu tarayıcı kameraya erişemiyor. Sayfayı Chrome ya da Safari’de aç ya da Kamerasız dene düğmesine bas.',
};
HATA.SecurityError = HATA.NotAllowedError;

function kameraIste(yon) {
  const v = { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } };
  if (yon) v.facingMode = yon;
  else if (ayar.kamera) v.deviceId = { exact: ayar.kamera };
  else v.facingMode = 'user';
  return navigator.mediaDevices.getUserMedia({ video: v, audio: false });
}

let kameraAciliyor = false;
async function kameraAc(yon) {
  if (kameraAciliyor) return;
  sesAc();
  uyar('');
  if (!sahne) return uyar(YOK_CIZIM);
  if (!navigator.mediaDevices?.getUserMedia) return uyar(HATA.yok);
  if (!destekVar()) return uyar('Bu tarayıcı el ve yüz takibini çalıştıramıyor. Güncel bir Chrome, Safari ya da Firefox ile aç.');
  kameraAciliyor = $('kameraAc').disabled = true;
  kameraDurdur();
  try {
    try {
      izinIstendi(true);
      akis = await kameraIste(yon);
    } catch (h) {
      // Seçili kamera sökülmüş olabilir: herhangi biriyle yeniden dene.
      if (!ayar.kamera || h.name === 'NotAllowedError') throw h;
      ayar.kamera = '';
      akis = await kameraIste();
    }
    izinIstendi(false);
    kamera.srcObject = akis;
    await kamera.play();
  } catch (h) {
    console.warn('Kamera açılamadı:', h);
    kameraDurdur();
    if (ekran !== 'giris') ekranSec('giris');
    uyar(HATA[h.name] || `Kamera açılamadı (${h.name || h.message}). Sayfayı yenileyip yeniden dene.`);
    return;
  } finally {
    kameraAciliyor = $('kameraAc').disabled = false;
  }
  const iz = akis.getVideoTracks()[0];
  const ozellik = iz.getSettings?.() || {};
  ayna = ozellik.facingMode !== 'environment';
  iz.addEventListener('ended', () => {
    if (ekran !== 'kamera') return;
    cik();
    uyar('Kameranın bağlantısı koptu. Kamerayı aç düğmesiyle yeniden bağlan.');
  });
  if (ekran !== 'kamera') ekranSec('kamera');
  else sifirla();
  bekleyen = null;
  videoyuDinle();
  kameralariSay();
  uyanikTut();
  takibiHazirla();
}

let yukleniyor = '';
async function takibiHazirla() {
  if (takip) return;
  takip = new Takip({ sonuc: takipSonucu, kart: sahne?.kartVar });
  const mb = (x) => (x / 1e6).toFixed(0);
  yukleniyor = 'El ve yüz takibi hazırlanıyor.';
  $('inen').hidden = false;
  try {
    await takip.yukle((oran) => {
      $('inen').value = oran;
      yukleniyor = oran < 1 ? `El ve yüz takibi iniyor: ${mb(oran * TOPLAM_BAYT)} / ${mb(TOPLAM_BAYT)} MB` : 'Takip açılıyor, birkaç saniye sürer.';
    });
  } catch (h) {
    console.warn('Takip açılamadı:', h);
    takip = null;
    if (ekran === 'kamera') {
      cik();
      uyar('El ve yüz takibi yüklenemedi. Bağlantını kontrol edip Kamerayı aç düğmesine yeniden bas.');
    }
  } finally {
    takipAn = simdi();
    yukleniyor = '';
    $('inen').hidden = true;
  }
}

function kameraDurdur() {
  for (const iz of akis?.getTracks() || []) iz.stop();
  akis = null;
  kamera.srcObject = null;
  kilit?.release?.().catch(() => {});
  kilit = null;
}

async function cik() {
  if (kayit.suruyor) await kayitBitir();
  kameraDurdur();
  if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
  ekranSec('giris');
  $('kameraAc').focus({ preventScroll: true });
}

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
    /* önemli değil */
  }
}

let kameralar = [];
async function kameralariSay() {
  try {
    kameralar = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput' && d.deviceId);
  } catch {
    kameralar = [];
  }
  $('cevir').hidden = ekran !== 'kamera' || kameralar.length < 2;
}
function kamerayiCevir() {
  if (ekran !== 'kamera' || kameralar.length < 2) return;
  const o = akis?.getVideoTracks()[0]?.getSettings?.() || {};
  if (dokunmatik && o.facingMode) {
    ayar.kamera = '';
    kameraAc(o.facingMode === 'environment' ? 'user' : 'environment');
  } else {
    const i = kameralar.findIndex((d) => d.deviceId === o.deviceId);
    ayar.kamera = kameralar[(i + 1) % kameralar.length].deviceId;
    kameraAc();
  }
  sakla();
}

// ------------------------------------------------------------------ kamera kareleri

function videoyuDinle() {
  const bu = akis;
  if (!kamera.requestVideoFrameCallback) return;
  const f = (an, bilgi) => {
    if (akis !== bu) return;
    const c = bilgi.captureTime;
    kareGeldi((c && an - c > 0 && an - c < 250 ? c : an) / 1000);
    kamera.requestVideoFrameCallback(f);
  };
  kamera.requestVideoFrameCallback(f);
}

let sonKareAn = 0;
function kareGeldi(an) {
  const vw = kamera.videoWidth;
  const vh = kamera.videoHeight;
  if (ekran !== 'kamera' || !vw || !sahne) return;
  an = sonKareAn = Math.max(an, sonKareAn + 0.001);
  if (!yer || yer.vw !== vw || yer.vh !== vh) yer = yerHesapla(vw, vh);
  if (!takip?.hazir) return sahne.kareYukle(kamera, vw, vh);
  if (bekleyen && simdi() - bekleyen.yola > 2) {
    bekleyen = null;
    takip.mesgul = false;
  }
  // Ekranda hep takip edilen kare durur: kemik yüzden ve elden kaymaz.
  if (takip.mesgul) return;
  sahne.kareYukle(kamera, vw, vh, true);
  bekleyen = { an, yer: yerHesapla(vw, vh), yola: simdi() };
  takipBoyu(vw, vh);
  if (takip.gonder(girdi, takipKaresi, an * 1000) === null) bekleyen = null;
}

const girdi = typeof OffscreenCanvas === 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(2, 2);
const girdiC = girdi.getContext('2d', { alpha: false });
const isikOlcer = document.createElement('canvas');
isikOlcer.width = 16;
isikOlcer.height = 12;
const olcerC = isikOlcer.getContext('2d', { willReadFrequently: true });
let kazanc = 1;
let kareSay = 0;

function takipBoyu(vw, vh) {
  const o = Math.min(1, 640 / Math.max(vw, vh));
  const w = Math.round(vw * o);
  const h = Math.round(vh * o);
  if (girdi.width !== w || girdi.height !== h) {
    girdi.width = w;
    girdi.height = h;
  }
  if (kareSay++ % 15) return;
  olcerC.drawImage(kamera, 0, 0, 16, 12);
  const p = olcerC.getImageData(0, 0, 16, 12).data;
  let top = 0;
  for (let i = 0; i < p.length; i += 4) top += p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11;
  const hedef = sinirla(105 / (top / 192 + 1), 1, 3);
  kazanc += (hedef - kazanc) * (kareSay < 3 ? 1 : 0.35);
}

// Takibe giden küçük kopya. Karanlık odada aydınlatılır; ekrandaki görüntü değişmez.
function takipKaresi() {
  const { width: w, height: h } = girdi;
  girdiC.globalCompositeOperation = 'copy';
  girdiC.globalAlpha = 1;
  girdiC.drawImage(kamera, 0, 0, w, h);
  girdiC.globalCompositeOperation = 'lighter';
  for (let kalan = kazanc - 1; kalan > 0.05; kalan--) {
    girdiC.globalAlpha = Math.min(1, kalan);
    girdiC.drawImage(kamera, 0, 0, w, h);
  }
}

function takipSonucu(r) {
  const b = bekleyen;
  bekleyen = null;
  if (!b || ekran !== 'kamera' || !sahne) return;
  sahne.kareDegistir();
  if (b.yer.W !== W || b.yer.H !== H) b.yer = yerHesapla(b.yer.vw, b.yer.vh);
  yer = b.yer;
  sonucIsle(r, b.yer, b.an);
}

// ------------------------------------------------------------------ fare ve dokunma

const isaretciler = new Map();
$('sahne').addEventListener('pointerdown', (e) => {
  if (ekran === 'giris' || e.button > 0 || isaretciler.size > 1) return;
  e.preventDefault();
  sesAc();
  try {
    $('sahne').setPointerCapture(e.pointerId);
  } catch {
    /* işaretçi çoktan kalktı */
  }
  isaretciler.set(e.pointerId, true);
  pencereler.basla('f' + e.pointerId, e.clientX, e.clientY, simdi(), { kose: true });
  imlecSec(e);
});
$('sahne').addEventListener('pointermove', (e) => {
  if (ekran === 'giris') return;
  if (isaretciler.has(e.pointerId)) pencereler.surdur('f' + e.pointerId, e.clientX, e.clientY, simdi());
  imlecSec(e);
});
for (const tur of ['pointerup', 'pointercancel'])
  $('sahne').addEventListener(tur, (e) => {
    if (!isaretciler.delete(e.pointerId)) return;
    pencereler.bitir('f' + e.pointerId, simdi());
    imlecSec(e);
  });

function imlecSec(e) {
  if (e.pointerType === 'touch') return;
  const x = e.clientX;
  const y = e.clientY;
  const kose = pencereler.koseBul(x, y);
  $('sahne').dataset.imlec = isaretciler.size ? 'tutuyor' : kose ? (kose.sx * kose.sy > 0 ? 'nwse' : 'nesw') : pencereler.bul(x, y) ? 'tasi' : '';
}

let sonHareket = simdi();
const uyandir = () => {
  sonHareket = simdi();
  govde.classList.remove('sakin');
};
for (const tur of ['pointermove', 'pointerdown', 'keydown']) addEventListener(tur, uyandir, { passive: true });

// ------------------------------------------------------------------ ipuçları

let sonEl = -9;
let sonGorunen = -9; // pencerede en son ne zaman kemik görüldü
const METIN = {
  kistir: 'Baş parmağınla işaret parmağını birleştir, yüzünün ya da elinin üstünde çapraz sürükle.',
  elYok: 'Elini kameraya göster. Görünmüyorsa biraz geri çekil ya da ışığı aç.',
  birak: 'Parmaklarını aç, pencere yerinde kalsın.',
  gir: 'Yüzünü ya da elini pencerenin arkasına getir.',
  tasi: 'Taşımak için pencerenin içinde kıstır, silmek için ekranın dışına at.',
  ornek: dokunmatik ? 'Parmağını kişinin üstünde çapraz sürükle, pencere açılsın.' : 'Fareyi kişinin üstünde çapraz sürükle, pencere açılsın.',
  ornekTasi: 'Pencereyi içinden sürükleyip gezdir.',
};
function ipucu(t) {
  if (ekran === 'giris') return '';
  if (yukleniyor) return yukleniyor;
  const n = pencereler.liste.filter((p) => !p.yeni).length;
  if (ekran === 'ornek') return !n ? METIN.ornek : ogren.acti && !ogren.tasidi && !pencereler.tutan.size ? METIN.ornekTasi : '';
  if (!takip?.hazir) return '';
  if (pencereler.liste.some((p) => p.yeni)) return ogren.acti || ayar.ogrendi || !pencereler.liste.some((p) => p.yeni && p.w > 60 && p.h > 60) ? '' : METIN.birak;
  if (!n) return t - Math.max(sonEl, takipAn) > 6 ? METIN.elYok : METIN.kistir;
  if (t - sonGorunen > 2.5 && t - ogren.acilis > 2.5) return METIN.gir;
  if (!ogren.tasidi && !ayar.ogrendi && t - ogren.acilis > 3 && t - ogren.acilis < 14) return METIN.tasi;
  return '';
}
let takipAn = 0; // takip ne zamandan beri çalışıyor
function ipucuYaz(t) {
  const m = ipucu(t);
  if ($('ipucu').hidden === !m && $('ipucuMetni').textContent === m) return;
  $('ipucu').hidden = !m;
  if (m) $('ipucuMetni').textContent = m;
  ipucuKutu = kutusu('ipucu');
}

// ------------------------------------------------------------------ çizim döngüsü

// Yumuşak doku: el parmak parmak, baş ve boyun birkaç kapsülle
function dokuTopla(d) {
  const kap = (a, b, ra, rb, y, g) => d.push(a.x, a.y, b.x, b.y, ra, rb, y, g);
  for (const q of elCizim.values()) {
    const p = q.el.nokta;
    const b = q.el.boy;
    const g = q.guc;
    for (const o of [1, 5, 9, 13, 17]) for (let i = 0; i < 3; i++) kap(p[o + i], p[o + i + 1], b * (o === 1 ? 0.15 : 0.13), b * 0.105, 0.5, g);
    for (const [x, y] of [[0, 1], [1, 5], [5, 9], [9, 13], [13, 17], [17, 0], [0, 5], [0, 9], [0, 13]]) kap(p[x], p[y], b * 0.19, b * 0.19, 0.45, g);
    const v = { x: p[0].x + (p[0].x - p[9].x) * 0.7, y: p[0].y + (p[0].y - p[9].y) * 0.7 };
    kap(p[0], v, b * 0.26, b * 0.28, 0.4, g);
  }
  if (kafa?.var && kafaGuc > 0.01) {
    const e = (x, y, z) => ekrana(kafa.izdusur([x, y, z]));
    const w = Math.hypot(e(8, 1, -4).x - e(-8, 1, -4).x, e(8, 1, -4).y - e(-8, 1, -4).y) / 2;
    const en = Math.max(w, Math.hypot(e(0, 1, 6).x - e(0, 1, -13).x, e(0, 1, 6).y - e(0, 1, -13).y) / 2);
    kap(e(0, 6.5, -5), e(0, -3.5, -1), en * 1.12, w * 0.9, 0.32, kafaGuc);
    if (!ayar.gorunum) kap(e(0, -4, -5), e(0, -13, -8), w * 0.62, w * 0.66, 0.35, kafaGuc);
    else {
      // Film görünümünde boyun kesilmesin: omuzlara dek iner. Omuz başla birlikte yatmaz.
      const a = e(0, -4, -5);
      const cm = w / 8;
      const alt = { x: a.x + (e(0, -13, -8).x - a.x) * 0.5, y: a.y + 13 * cm };
      kap(a, alt, w * 0.62, w * 0.72, 0.35, kafaGuc);
      for (const y of [-1, 1]) {
        const omuz = { x: alt.x + y * 15 * cm, y: alt.y + 7.5 * cm };
        kap({ x: alt.x, y: alt.y + 3 * cm }, omuz, w * 0.72, w * 0.7, 0.3, kafaGuc);
        kap(omuz, { x: omuz.x + y * 3 * cm, y: omuz.y + 40 * cm }, w * 0.75, w * 0.8, 0.3, kafaGuc);
      }
      kap({ x: alt.x, y: alt.y + 12 * cm }, { x: alt.x, y: alt.y + 45 * cm }, w * 1.9, w * 1.9, 0.2, kafaGuc);
    }
  }
}

// Boyun başla birlikte dönmez: omurlar aşağı indikçe gövdenin duruşuna kayar.
function boyunDonusu(R, donus) {
  const a = (donus * 0.35 * Math.PI) / 180;
  const govdeR = [Math.cos(a), 0, Math.sin(a), 0, 1, 0, -Math.sin(a), 0, Math.cos(a)];
  return carp([R[0], R[3], R[6], R[1], R[4], R[7], R[2], R[5], R[8]], govdeR);
}

const aciYaz = (v) => `${v < -0.05 ? '−' : '+'}${Math.abs(v).toFixed(1).padStart(4, '0').replace('.', ',')}°`;
let panelY = null;
let cubukKutu = null;
let ipucuKutu = null;
// Panel yüzün, alt çubuğun ve ipucunun üstüne gelmesin
function panelEngelleri() {
  const e = [];
  if (kafa?.var && kafaGuc > 0.3) {
    const a = ekrana(kafa.izdusur([0, 1, 0]));
    const r = Math.abs(ekrana(kafa.izdusur([0, 10, 0])).y - a.y);
    e.push({ x: a.x - r, y: a.y - r * 1.2, w: r * 2, h: r * 2.4 });
  }
  if (ekran !== 'giris') for (const q of [cubukKutu, ipucuKutu]) if (q) e.push({ ...q, kesin: true });
  return e;
}
let panelAn = 0;
let panelSatir = [];
function panelSatirlari(p, t) {
  if (t - panelAn < 0.085 && panelSatir.length) return panelSatir;
  panelAn = t;
  const v = kafaGuc > 0.5;
  panelSatir = [
    ['DÖNÜŞ', v ? aciYaz(kafa.donus) : '–'],
    ['EĞİM', v ? aciYaz(kafa.egim) : '–'],
    ['YATIŞ', v ? aciYaz(yer?.ayna ? -kafa.yatis : kafa.yatis) : '–'],
    ['ÇENE', v ? `%${kafa.ceneYuzde}` : '–'],
    ['UZAKLIK', v ? `${Math.round(kafa.uzaklik)} cm` : '–'],
    ['BOYUT', `${Math.round(p.w)}×${Math.round(p.h)}`],
  ];
  return panelSatir;
}

let sonT = simdi();
let kareSure = 1 / 60;
let kademe = 0;
let kademeAn = 0;
let kademeBitti = false;
let onceki = 0; // bir önceki kademedeki kare süresi
const KADEMELER = [[1, 4], [0.8, 4], [0.66, 2], [0.5, 0]];

function kaliteAyarla(t, dt) {
  // Yavaş ekran kartında önce kemik tuvali küçülür; akıcılık keskinlikten önce gelir.
  if (dt < 0.25) kareSure += (dt - kareSure) * 0.04;
  if (kademeBitti || t - kademeAn < 3 || document.hidden || saat !== null) return;
  if (onceki && kareSure > onceki * 0.9) {
    // Küçültmek işe yaramadı: yavaşlık başka yerde ya da ekran zaten 30 karede. Keskinliğe dönülür.
    kademe--;
    kademeBitti = true;
  } else if (kareSure > 1 / 34 && kademe < KADEMELER.length - 1) {
    onceki = kareSure;
    kademe++;
  } else return;
  kademeAn = t;
  sahne.kaliteAyarla(...KADEMELER[kademe]);
}

function kare() {
  requestAnimationFrame(kare);
  if (saat === null) ciz(simdi());
}
function ciz(t) {
  const dt = Math.min(0.25, t - sonT);
  sonT = t;
  if (ornekV.elleKare && ekran !== 'kamera') ornekKaresi(ornekV.currentTime);
  if (ekran === 'kamera' && !kamera.requestVideoFrameCallback) kareGeldi(t);
  if (ekran === 'kamera' && !kayit.suruyor && !dokunmatik && t - sonHareket > 4 && !document.querySelector('dialog[open]')) govde.classList.add('sakin');
  ipucuYaz(t);
  if (kayit.suruyor) sayac();
  if (!sahne || !yer) return;
  kaliteAyarla(t, dt);

  // Görünen kemikler belirir, kaybolanlar söner.
  const kay = (g, hedef, hiz) => g + (hedef - g) * (1 - Math.exp(-dt / hiz));
  // Kare donarsa (yavaş takip, duran video) kemikler de onunla kalır: ölçü son sonuçtur, saat değil.
  const yuzVar = sonSonuc - kafa?.goruldu < 0.35;
  kafaGuc = kafa?.var ? kay(kafaGuc, yuzVar ? 1 : 0, yuzVar ? 0.09 : 0.07) : 0;
  for (const [id, q] of elCizim) {
    const var_ = sonSonuc - q.son < 0.12;
    q.guc = kay(q.guc, var_ ? 1 : 0, var_ ? 0.06 : 0.05);
    if (!var_ && q.guc < 0.02) elCizim.delete(id);
  }

  const pen = pencereler.liste;
  for (const p of pen) p.tutulu = [...pencereler.tutan.values()].some((e) => e.p === p);
  const doku = [];
  dokuTopla(doku);
  sahne.ciz({
    olcek,
    yer,
    pencereler: pen.map((p) => {
      const u = p.tarama && !azHareket.matches ? (t - p.tarama) / 0.55 : 2;
      return { x: p.x, y: p.y, w: p.w, h: p.h, tarama: u < 1 ? u : -1 };
    }),
    kafa: kafa?.var ? { R: kafa.R, t: kafa.t, odak: kafa.odak, oran: kafa.oran, oturt: kafa.oturt, eksen: kafa.ceneEkseni, cene: kafa.cene, boyun: boyunDonusu(kafa.R, kafa.donus), pivot: aglar.pivot, guc: kafaGuc } : null,
    eller: [...elCizim.values()].map((q) => ({ K: q.iskelet.K, olcek: q.iskelet.olcek, guc: q.guc })),
    doku,
    gorunum: ayar.gorunum,
    zaman: azHareket.matches ? 0 : t,
    karart: 0.94,
  });
  cizgileriCiz(t, pen);
  if (kayit.suruyor) kayit.kare([$('sahne'), cizgi]);
}

function cizgileriCiz(t, pen) {
  cz.setTransform(cizgiOlcek, 0, 0, cizgiOlcek, 0, 0);
  cz.clearRect(0, 0, W, H);
  if (kafa?.noktalar && kafaGuc > 0.02) yuzCiz(cz, (i) => ekrana(kafa.noktalar[i]), k, kafaGuc);
  for (let i = solanlar.length - 1; i >= 0; i--) {
    const p = solanlar[i];
    p.solma = 1 - (t - p.solAn) / 0.22;
    if (p.solma <= 0) solanlar.splice(i, 1);
    else cerceveCiz(cz, p, k, t, false);
  }
  for (const p of pen) {
    cerceveCiz(cz, p, k, t, p === pencereler.secili);
    const icinde = [...elCizim.values()].filter((q) => q.guc > 0.5 && q.el.orta.x > p.x && q.el.orta.x < p.x + p.w && q.el.orta.y > p.y && q.el.orta.y < p.y + p.h);
    yanHarfi(cz, p, k, icinde.sort((a, b) => a.el.orta.x - b.el.orta.x).map((q) => (q.el.sol ? 'SOL' : 'SAĞ')).join('  '));
    if (icinde.length) sonGorunen = t;
    if (kafaGuc > 0.5) {
      const b = ekrana(kafa.izdusur([0, 0, 2]));
      const pay = 60 * k;
      if (b.x > p.x - pay && b.x < p.x + p.w + pay && b.y > p.y - pay && b.y < p.y + p.h + pay) sonGorunen = t;
    }
    if (p.yeni && p.w + p.h > 40) sesli()?.ger(p.id, sinirla((p.w * p.h) / (W * H * 0.3), 0, 1));
  }
  const s = pencereler.secili;
  if (s && s.w > 60 && s.h > 60) {
    const satirlar = panelSatirlari(s, t);
    panelY = panelYeri(s, pen, panelEngelleri(), ...panelBoyu(k, W, satirlar.length), k, W, H, panelY);
    if (panelY) panelCiz(cz, panelY, k, W, satirlar, azHareket.matches ? 0 : t, kafaGuc > 0.5 || eller.length > 0);
  } else panelY = null;
  for (const q of elCizim.values()) if (q.guc > 0.4 && ekran !== 'ornek') imlecCiz(cz, q.el, k);
}

// ------------------------------------------------------------------ kayıt ve fotoğraf

let hazirDosya = null;
const katmanlar = () => [$('sahne'), cizgi];
// 3B tuval yalnız çizildiği karede okunabilir; başka anda siyah çıkar.
const cizilince = () => new Promise(requestAnimationFrame);

function sayac() {
  const s = Math.floor(kayit.sure);
  const m = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  if ($('kayitYazi').textContent !== m) $('kayitYazi').textContent = m;
  if (kayit.sure > 180) kayitBitir();
}
function kayitDugmesi(acik) {
  $('kayit').setAttribute('aria-pressed', acik);
  $('kayit').setAttribute('aria-label', acik ? 'Kaydı bitir' : 'Video kaydet');
  $('kayit').title = acik ? 'Kaydı bitir (R)' : 'Video kaydet (R)';
  $('kayitYazi').classList.toggle('sayac', acik);
  if (!acik) $('kayitYazi').textContent = 'Kaydet';
}
let kayitMesgul = false; // başlarken ve biterken ikinci basış sayılmaz
async function kayitBasla() {
  if (!yer || kayitMesgul) return;
  sesAc();
  kayitMesgul = true;
  await cizilince();
  kayitMesgul = false;
  if (ekran === 'giris') return;
  try {
    kayit.basla(katmanlar(), ses?.kaydaBagla(true));
    kayitDugmesi(true);
    duyur('Kayıt başladı');
  } catch (h) {
    console.warn(h);
    ses?.kaydaBagla(false);
    duyur('Bu tarayıcı video kaydedemiyor');
  }
}
async function kayitBitir() {
  kayitMesgul = true;
  const d = await kayit.bitir();
  kayitMesgul = false;
  ses?.kaydaBagla(false);
  kayitDugmesi(false);
  sonucGoster(d);
}
async function fotoCek() {
  if (!yer) return;
  sesAc();
  await cizilince();
  const d = await fotograf(katmanlar());
  ses?.cekildi();
  sonucGoster(d);
}

let sonucAdresi = '';
function sonucGoster(d) {
  hazirDosya = d;
  URL.revokeObjectURL(sonucAdresi);
  sonucAdresi = URL.createObjectURL(d.blob);
  const m = document.createElement(d.tur === 'video' ? 'video' : 'img');
  if (d.tur === 'video') Object.assign(m, { controls: true, loop: true, autoplay: true, playsInline: true });
  else m.alt = 'Çekilen fotoğraf';
  m.src = sonucAdresi;
  $('onizleme').replaceChildren(m);
  $('sonucB').textContent = d.tur === 'video' ? 'Videon hazır' : 'Fotoğrafın hazır';
  $('sonucNot').textContent = '';
  if (!$('sonuc').open) $('sonuc').showModal();
}
$('indirDugme').addEventListener('click', async () => {
  $('indirDugme').disabled = true;
  const r = await kaydet(hazirDosya);
  $('indirDugme').disabled = false;
  $('sonucNot').textContent = r.oldu || r.olmadi;
  if (r.oldu) $('sonucKapat').textContent = 'Kapat';
});
$('sonuc').addEventListener('close', () => {
  $('onizleme').replaceChildren();
  $('sonucKapat').textContent = 'Vazgeç';
  hazirDosya = null;
});
$('sonucKapat').addEventListener('click', () => $('sonuc').close());

// ------------------------------------------------------------------ düğmeler ve tuşlar

function gorunumSec(g) {
  ayar.gorunum = g;
  $('gorunumYazi').textContent = GORUNUMLER[g];
  $('gorunum').setAttribute('aria-label', `Görünüm: ${GORUNUMLER[g]}`);
  sakla();
}
function sesiCevir() {
  ayar.ses = !ayar.ses;
  sesAc();
  ses?.sustur(!ayar.ses);
  $('sesDugme').setAttribute('aria-pressed', ayar.ses);
  sakla();
}
const tamEkran = () => (document.fullscreenElement ? document.exitFullscreen() : govde.requestFullscreen?.())?.catch?.(() => {});
const kayitCevir = () => (kayit.suruyor ? kayitBitir() : kayitBasla());

$('kameraAc').addEventListener('click', () => kameraAc());
$('dene').addEventListener('click', () => {
  sesAc();
  if (!sahne || !ornek) return uyar(sahne ? 'Örnek kayıt yüklenemedi. Sayfayı yenileyip yeniden dene.' : YOK_CIZIM);
  uyar('');
  ekranSec('ornek');
});
$('kayit').addEventListener('click', kayitCevir);
$('foto').addEventListener('click', fotoCek);
$('temizle').addEventListener('click', () => pencereler.temizle(simdi()));
$('gorunum').addEventListener('click', () => gorunumSec((ayar.gorunum + 1) % 3));
$('sesDugme').addEventListener('click', sesiCevir);
$('cevir').addEventListener('click', kamerayiCevir);
$('tam').addEventListener('click', tamEkran);
$('yardimAc').addEventListener('click', () => $('yardim').showModal());
$('cik').addEventListener('click', cik);
if (!document.fullscreenEnabled) $('tam').hidden = true;
if (!kayitVar()) $('kayit').hidden = true;

addEventListener('keydown', (e) => {
  if (ekran === 'giris' || e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
  const is = { r: kayitCevir, f: fotoCek, c: () => pencereler.temizle(simdi()), g: () => $('gorunum').click(), s: sesiCevir, k: kamerayiCevir, t: tamEkran, '?': () => $('yardim').showModal() }[e.key.toLowerCase()];
  if (!is) return;
  e.preventDefault();
  is();
});
document.addEventListener('visibilitychange', () => {
  if (document.hidden) return;
  if (ekran === 'kamera') uyanikTut();
  else ornekBaslat();
});
addEventListener('pointerdown', () => ekran !== 'kamera' && ornekV.paused && ornekBaslat(), { passive: true });
azHareket.addEventListener?.('change', () => (azHareket.matches && ekran === 'giris' ? ornekV.pause() : ornekBaslat()));

// ------------------------------------------------------------------ açılış

const YOK_CIZIM = 'Bu tarayıcı üç boyutlu çizimi açamıyor (WebGL2). Güncel bir Chrome, Safari ya da Firefox ile dene.';

function sahneAc() {
  try {
    sahne = sahneKur($('sahne'));
  } catch (h) {
    console.warn('Çizim açılamadı:', h);
  }
  if (!sahne) return uyar(YOK_CIZIM);
  if (aglar) sahne.kemikYukle(aglar);
  sahne.kaliteAyarla(...KADEMELER[kademe]);
  yerlestir();
}
$('sahne').addEventListener('webglcontextlost', (e) => {
  e.preventDefault();
  sahne = null;
});
$('sahne').addEventListener('webglcontextrestored', sahneAc);

oku();
gorunumSec(ayar.gorunum);
$('sesDugme').setAttribute('aria-pressed', ayar.ses);
kayitDugmesi(false);
sahneAc();
const olcen = new ResizeObserver(yerlestir);
for (const e of [$('alan'), document.querySelector('#giris .metin'), document.documentElement]) olcen.observe(e);
requestAnimationFrame(kare);
for (const f of ['800 40px "Big Shoulders Stencil"', '500 14px "Martian Mono"', '700 18px "Martian Mono"']) document.fonts?.load(f, 'SOL SAĞ ÇĞİ 0°').catch(() => {});

(async () => {
  try {
    const izin = +sessionStorage.getItem(DEPO + '-izin');
    if (izin && Date.now() - izin < 60000) uyar('Kamera izni verildiyse hazır: Kamerayı aç düğmesine bir kez daha bas.');
    izinIstendi(false);
  } catch {
    /* önemli değil */
  }
  ornekDinle();
  try {
    const m = kemikleriAc(coz(await indir('kemikler.txt', undefined, new URL('../model/', import.meta.url))));
    aglar = cizimeHazirla(m);
    kafa = new Kafa(m.cene);
    elYap = () => new ElIskeleti(m.eklem, m.kok);
    sahne?.kemikYukle(aglar);
  } catch (h) {
    console.warn('Kemik modeli yüklenemedi:', h);
    uyar('Kemik modeli yüklenemedi. Bağlantını kontrol edip sayfayı yenile.');
  }
  try {
    ornek = await ornekAc();
    if (ekran !== 'kamera') ornekBaslat();
  } catch (h) {
    console.warn('Örnek kayıt yüklenemedi:', h);
  }
})();

// Denemeler için
if (new URLSearchParams(location.search).has('deneme'))
  window.deneme = {
    pencereler, ayar, ekrana, ekranSec, izleyici,
    // Takip ve ses yerine geçecekler (klip çekerken noktalar dosyadan, sesler sonradan gelir)
    yerine(t, s) { takip = t; ses = s; },
    // Zamanı elle ilerletip örnek kaydın i. karesini işler ve çizer
    adim(i, t, goruntu) {
      saat = t;
      ornekIsle(i, goruntu, goruntu?.width, goruntu?.height);
      if (goruntu) ciz(t);
    },
    kalite(n) { kademe = n; kademeBitti = true; sahne.kaliteAyarla(...KADEMELER[n]); },
    get kafa() { return kafa; }, get eller() { return eller; }, get elCizim() { return elCizim; }, get takip() { return takip; }, get sahne() { return sahne; },
    get yer() { return yer; }, get kademe() { return kademe; }, get kareSure() { return kareSure; }, get ornek() { return ornek; }, get ekran() { return ekran; },
  };
