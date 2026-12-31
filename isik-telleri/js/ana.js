// Uygulamanın akışı: ekranlar, kamera, dokunma, ayarlar ve çizim döngüsü.

import { DIZILER, HARF, HAZIRLAR, HECE, notaAdi } from './nota.js';
import { TelAlani } from './teller.js';
import { Ses, TINILAR } from './ses.js';
import { ElIzleyici, Takip, TOPLAM_BAYT, destekVar } from './takip.js';
import { sahneKur } from './cizim.js';
import { Efektler, yazilariCiz } from './efekt.js';
import { Hayalet } from './hayalet.js';

const $ = (id) => document.getElementById(id);
const govde = document.body;
const simdi = () => performance.now() / 1000;
const DEPO = 'isik-telleri';
const TAM_EKRAN_KARE = [0, 1, 0, 1];

const ayar = {
  tini: 'tel',
  dizi: 'kromatik',
  kok: 0,
  oktav: 0,
  hece: false,
  duzey: 0.8,
  karart: 0.46,
  gererken: true,
  iskelet: false,
  kamera: '',
  yolBitti: false,
};

const sahne = sahneKur($('sahne'));
const yaziTuvali = $('yazi');
const yaziC = yaziTuvali.getContext('2d');
const alan = new TelAlani(); // kullanıcının telleri
const gosteri = new TelAlani(); // açılıştaki gösterinin telleri
const efekt = new Efektler();
const hayalet = new Hayalet();
const izleyici = new ElIzleyici();
const kamera = $('kamera');

let ekran = 'giris'; // giris | kamera | dokun
let W = 1;
let H = 1;
let dpr = 1;
let ses = null;
let takip = null;
let akis = null;
let ayna = true;
let yer = null; // kamera karesinin ekrana yerleşimi
let bekleyen = null; // takibe yollanan, sonucu beklenen kare
let eller = [];
let ellerAn = -9;
let acilis = -9;
let durum = null;

// ------------------------------------------------------------------ yardımcılar

const cal_ = (nota) => nota + 12 * ayar.oktav;
const ad = (nota) => notaAdi(cal_(nota), ayar.hece);
const pan = (x) => (x / W) * 2 - 1;

function durumYaz(yazi) {
  durum = { yazi, t: simdi() };
  $('duyuru').textContent = yazi;
}

let saklama = 0;
function sakla() {
  $('geriAl').disabled = !alan.geri.length;
  $('temizle').disabled = !alan.teller.length;
  clearTimeout(saklama);
  saklama = setTimeout(() => {
    try {
      localStorage.setItem(DEPO, JSON.stringify({ ayar, teller: alan.durum() }));
    } catch {
      /* gizli pencere: hatırlamadan da çalışır */
    }
  }, 250);
}

function oku() {
  try {
    const d = JSON.parse(localStorage.getItem(DEPO) || '{}');
    for (const k of Object.keys(ayar)) if (typeof d.ayar?.[k] === typeof ayar[k]) ayar[k] = d.ayar[k];
    if (!TINILAR[ayar.tini]) ayar.tini = 'tel';
    if (!DIZILER[ayar.dizi]) ayar.dizi = 'kromatik';
    return Array.isArray(d.teller) ? d.teller : [];
  } catch {
    return [];
  }
}

// ------------------------------------------------------------------ ses

function sesAc() {
  if (!ses) {
    const Baglam = window.AudioContext || window.webkitAudioContext;
    if (!Baglam) return;
    try {
      // iPhone sessizdeyken de duyulsun
      if (navigator.audioSession) navigator.audioSession.type = 'playback';
    } catch {
      /* desteklenmiyor */
    }
    ses = new Ses(new Baglam({ latencyHint: 'interactive' }));
    ses.tini = ayar.tini;
    ses.duzey(ayar.duzey ** 1.6 * 1.2);
    isit();
  }
  if (ses.c.state !== 'running') ses.c.resume().catch(() => {});
}

const isit = () => ses?.isit([...new Set(alan.teller.filter((t) => t.nota !== null).map((t) => cal_(t.nota)))]);

// ------------------------------------------------------------------ teller

let sonFisilti = 0;
alan
  .dinle('tutuldu', ({ tel }) => durumYaz(`${ad(tel.nota)} teli`))
  .dinle('geriliyor', () => yol.oldu('geriliyor'))
  .dinle('nota', ({ tel }) => {
    if (!ses) return;
    const n = cal_(tel.nota);
    const t = simdi();
    ses.isit([n]);
    if (ses.sesler.has(tel.id)) ses.kaydir(tel.id, n);
    else if (ayar.gererken && t - sonFisilti > 0.07) {
      ses.onizle(n, pan((tel.a.x + tel.b.x) / 2));
      sonFisilti = t;
    }
  })
  .dinle('birakildi', ({ tel, yeni, uc }) => {
    durumYaz(`${ad(tel.nota)} teli`);
    if (uc !== 'govde') efekt.yerlesti(tel, simdi());
    ses?.isit([cal_(tel.nota)]);
    if (yeni) yol.oldu('kuruldu');
  })
  .dinle('silindi', ({ tel }) => {
    durumYaz(`${ad(tel.nota)} teli silindi`);
    efekt.dagildi(tel, simdi());
    ses?.sustur(tel.id);
  })
  .dinle('calindi', (v) => {
    ses?.cal({ tel: v.tel.id, nota: cal_(v.tel.nota), siddet: v.siddet, pan: pan(v.x) });
    efekt.calindi(v);
    yol.oldu('calindi');
  })
  .dinle('temizlendi', ({ teller }) => {
    for (const tel of teller) {
      efekt.dagildi(tel, simdi());
      ses?.sustur(tel.id);
    }
  })
  .dinle('degisti', sakla);

gosteri.dinle('calindi', (v) => efekt.calindi(v)).dinle('temizlendi', ({ teller }) => teller.forEach((t) => efekt.dagildi(t, simdi())));

function hazirKur(hangi) {
  sesAc();
  alan.hazirKur(hangi, simdi());
  alan.diziSec(ayar.dizi, ayar.kok);
  isit();
  durumYaz(HAZIRLAR[hangi].ad);
  yol.oldu('kuruldu');
}

// Teller soldan sağa, yukarıdan aşağıya sıralanır; 1-9 tuşları bu sırayı izler.
function siradaki(n) {
  const sirali = [...alan.teller]
    .filter((t) => t.nota !== null && !t.yeni)
    .sort((p, q) => (p.a.x + p.b.x > W) - (q.a.x + q.b.x > W) || p.a.y + p.b.y - q.a.y - q.b.y);
  const tel = sirali[n];
  if (!tel) return;
  const s = 0.36;
  alan.cal(tel, {
    yer: s,
    siddet: 0.6,
    yon: 1,
    x: tel.a.x + (tel.b.x - tel.a.x) * s,
    y: tel.a.y + (tel.b.y - tel.a.y) * s,
    gidis: { x: 0, y: 1 },
    t: simdi(),
  });
}

// ------------------------------------------------------------------ yol gösterme

const dokunmatik = matchMedia('(pointer: coarse)').matches;
const METIN = {
  eller: 'İki elini de kadraja al.',
  tut: 'İki elinde de başparmağınla işaret parmağını birleştir.',
  ger: 'Ellerini ayır: tel uzadıkça ses kalınlaşır. Parmaklarını açınca tel yerinde kalır.',
  cal: 'Parmağını telin üstünden hızlıca geçir.',
  bitti: 'Oldu. Telin ucundan tutup çekersen notası değişir, iki ucunu birleştirirsen silinir.',
  yok: 'Ellerin görünmüyor. Biraz geri çekil, avuçlarını kameraya dön. Oda karanlıksa bir ışık aç.',
  dokunCal: dokunmatik ? 'Parmağını tellerin üstünden hızlıca geçir.' : 'İmleci tellerin üstünden hızlıca geçir.',
  dokunKur: dokunmatik
    ? 'Yeni tel için boş bir yere iki parmağınla dokun, sonra parmaklarını ayır.'
    : 'Yeni tel için boş bir yere bas ve sürükle.',
};

const yol = {
  adim: null,
  an: 0,
  basla() {
    const telVar = alan.teller.length > 0;
    this.git(ekran === 'dokun' ? (telVar ? 'dokunCal' : 'dokunKur') : 'eller');
  },
  git(adim) {
    this.adim = adim;
    this.an = simdi();
    this.elVar = 0;
    this.goster();
  },
  goster(metin = METIN[this.adim]) {
    if (this.adim === 'eller' && dokunmatik && H > W) metin = metin === METIN.yok ? metin : 'Telefonu yan çevirip bir yere daya. İki elini de kadraja al.';
    $('yol').hidden = !this.adim || !metin;
    if (metin && $('yolMetni').textContent !== metin) $('yolMetni').textContent = metin;
    $('hazirKur').hidden = !['eller', 'tut', 'ger', 'dokunKur'].includes(this.adim) || alan.teller.some((t) => !t.yeni);
    $('yolGec').hidden = this.adim === 'yukleniyor';
  },
  bitir() {
    this.adim = null;
    ayar.yolBitti = true;
    this.goster();
    sakla();
  },
  oldu(olay) {
    const a = this.adim;
    if (olay === 'geriliyor' && (a === 'eller' || a === 'tut')) this.git('ger');
    else if (olay === 'kuruldu' && ['eller', 'tut', 'ger'].includes(a)) this.git('cal');
    else if (olay === 'kuruldu' && a === 'dokunKur') this.git(this.calindi ? 'bitti' : 'dokunCal');
    else if (olay === 'calindi') {
      this.calindi = true;
      if (a === 'cal') this.git('bitti');
      else if (a === 'dokunCal') this.git('dokunKur');
    }
  },
  // Her karede: el görünmüyorsa söyle, son adımı kendiliğinden kapat
  izle(t, dt) {
    if (!this.adim || this.adim === 'yukleniyor') return;
    if (this.adim === 'bitti' && t - this.an > 10) return this.bitir();
    if (ekran !== 'kamera' || !takip?.hazir) return;
    if (eller.length) this.sonEl = t;
    if (this.adim === 'eller') {
      this.elVar = eller.length >= 2 ? this.elVar + dt : 0;
      if (this.elVar > 0.5) return this.git(alan.teller.length ? 'cal' : 'tut');
    }
    this.goster(t - Math.max(this.sonEl ?? 0, this.an) > 6 && this.adim !== 'bitti' ? METIN.yok : METIN[this.adim]);
  },
};

// ------------------------------------------------------------------ ekranlar

function ekranSec(yeni) {
  ekran = yeni;
  govde.dataset.ekran = yeni;
  $('calgi').hidden = yeni === 'giris';
  cikYaz();
  eller = [];
  isaretciler.clear();
  efekt.boyutla(W, H);
  efekt.gecmis = [];
  efekt.kivilcim = [];
  efekt.halkalar = [];
  durum = null;
  acilis = simdi();
  govde.classList.remove('gizle');
  uyandir();
  sahne.kareYukle(hayalet.ciz(null), hayalet.tuval.width, hayalet.tuval.height);
  sakla();
}

function cikYaz() {
  $('cik').querySelector('span').textContent = ekran !== 'kamera' ? 'Çık' : W < 480 ? 'Kapat' : 'Kamerayı kapat';
  $('cik').setAttribute('aria-label', ekran === 'kamera' ? 'Kamerayı kapat' : 'Çık');
}

function uyar(metin) {
  $('uyari').textContent = metin;
  $('uyari').hidden = !metin;
}

const HATA = {
  NotAllowedError:
    'Kamera izni alınamadı. İzin penceresinde Kabul dediysen düğmeye bir kez daha bas. Claude’un telefon uygulamasında kamera çalışmaz; orada bu sayfayı Chrome ya da Safari’de aç.',
  NotFoundError: 'Bu cihazda kamera bulunamadı. Bir kamera takıp yeniden dene ya da kamerasız çal.',
  NotReadableError: 'Kamera şu an başka bir uygulamada açık. Onu kapatıp yeniden dene.',
  yok: 'Bu tarayıcı kameraya erişemiyor. Sayfayı Chrome ya da Safari’de aç ya da kamerasız çal.',
};
HATA.SecurityError = HATA.NotAllowedError;

function kameraIste() {
  const v = { width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 } };
  if (ayar.kamera) v.deviceId = { exact: ayar.kamera };
  else v.facingMode = 'user';
  return navigator.mediaDevices.getUserMedia({ video: v, audio: false });
}

async function kameraAc() {
  sesAc();
  uyar('');
  if (!navigator.mediaDevices?.getUserMedia) return uyar(HATA.yok);
  $('kameraAc').disabled = true;
  try {
    try {
      izinIstendi(true);
      akis = await kameraIste();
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
    ekranSec('giris');
    uyar(HATA[h.name] || `Kamera açılamadı (${h.name || h.message}). Sayfayı yenileyip yeniden dene.`);
    return;
  } finally {
    $('kameraAc').disabled = false;
  }
  const iz = akis.getVideoTracks()[0];
  ayna = iz.getSettings?.().facingMode !== 'environment';
  iz.addEventListener('ended', () => {
    if (ekran !== 'kamera') return;
    cik();
    uyar('Kameranın bağlantısı koptu. Kamerayı aç düğmesiyle yeniden bağlan.');
  });
  if (ekran !== 'kamera') ekranSec('kamera');
  izleyici.sifirla();
  bekleyen = null;
  videoyuDinle();
  kameralariListele();
  uyanikTut();
  takibiHazirla();
}

async function takibiHazirla() {
  if (takip?.hazir) return ayar.yolBitti ? undefined : yol.basla();
  if (takip) return;
  if (!destekVar()) {
    cik();
    return uyar('Bu tarayıcı el takibini çalıştıramıyor. Güncel bir Chrome, Safari ya da Firefox ile aç; istersen kamerasız çal.');
  }
  takip = new Takip({ sonuc: sonucGeldi });
  const mb = (x) => (x / 1e6).toFixed(0);
  yol.adim = 'yukleniyor';
  yol.goster('El takibi hazırlanıyor.');
  $('inen').hidden = false;
  try {
    await takip.yukle((oran) => {
      $('inen').value = oran;
      if (ekran === 'kamera') yol.goster(oran < 1 ? `El takibi iniyor: ${mb(oran * TOPLAM_BAYT)} / ${mb(TOPLAM_BAYT)} MB` : 'El takibi açılıyor, birkaç saniye sürer.');
    });
  } catch (h) {
    console.warn('El takibi açılamadı:', h);
    takip = null;
    if (ekran !== 'kamera') return;
    cik();
    return uyar('El takibi yüklenemedi. Bağlantını kontrol edip Kamerayı aç düğmesine yeniden bas.');
  } finally {
    $('inen').hidden = true;
  }
  if (ekran !== 'kamera') return;
  if (ayar.yolBitti) {
    yol.adim = null;
    yol.goster();
  } else yol.basla();
}

function kameraDurdur() {
  for (const iz of akis?.getTracks() || []) iz.stop();
  akis = null;
  kamera.srcObject = null;
  kilit?.release?.().catch(() => {});
  kilit = null;
}

function dokunAc() {
  sesAc();
  uyar('');
  ekranSec('dokun');
  if (!alan.teller.length) alan.hazirKur('video', simdi());
  isit();
  if (!ayar.yolBitti) yol.basla();
}

function cik() {
  kameraDurdur();
  alan.guncelle([], simdi() + 1); // elde kalan telleri bırakır
  yol.adim = null;
  yol.goster();
  ayarlariAc(false);
  ekranSec('giris');
  $('kameraAc').focus({ preventScroll: true });
}

// Telefonda çalarken ekran kararmasın.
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

// ------------------------------------------------------------------ kamera kareleri

function videoyuDinle() {
  const buAkis = akis;
  if (!kamera.requestVideoFrameCallback) return;
  const f = (an, bilgi) => {
    if (akis !== buAkis) return;
    // Karenin çekildiği an bilinirse hızlar daha doğru ölçülür.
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
  if (ekran !== 'kamera' || !vw) return;
  an = sonKareAn = Math.max(an, sonKareAn + 0.001);
  const s = Math.max(W / vw, H / vh);
  yer = { W, H, vw, vh, s, ox: (W - vw * s) / 2, oy: (H - vh * s) / 2, ayna };

  if (!takip?.hazir) return sahne.kareYukle(kamera, vw, vh);
  if (bekleyen && an - bekleyen.an > 1.5) {
    bekleyen = null;
    takip.mesgul = false;
  }
  // Takip hızlıysa ekranda tam da takip edilen kare gösterilir: ışık parmaktan kaymaz.
  // Yavaşsa görüntü akıcı kalsın diye canlı gösterilir.
  const kilitli = takip.sure < 58;
  if (!takip.mesgul) {
    if (kilitli) sahne.kareYukle(kamera, vw, vh, true);
    bekleyen = { an, kilitli, yer };
    if (takip.gonder(takipKaresi(vw, vh), an * 1000) === null) bekleyen = null;
  }
  if (!kilitli) sahne.kareYukle(kamera, vw, vh);
}

const girdi = typeof OffscreenCanvas === 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(2, 2);
const girdiC = girdi.getContext('2d', { alpha: false });
const isikOlcer = document.createElement('canvas');
isikOlcer.width = 16;
isikOlcer.height = 12;
const olcerC = isikOlcer.getContext('2d', { willReadFrequently: true });
let kazanc = 1;
let kareSay = 0;

// Takibe giden küçük kopya. Karanlık odada aydınlatılır; ekrandaki görüntü değişmez.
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
  girdiC.drawImage(kamera, 0, 0, w, h);
  girdiC.globalCompositeOperation = 'lighter';
  for (let kalan = kazanc - 1; kalan > 0.05; kalan--) {
    girdiC.globalAlpha = Math.min(1, kalan);
    girdiC.drawImage(kamera, 0, 0, w, h);
  }
  if (kareSay++ % 15 === 0) {
    olcerC.drawImage(kamera, 0, 0, 16, 12);
    const p = olcerC.getImageData(0, 0, 16, 12).data;
    let top = 0;
    for (let i = 0; i < p.length; i += 4) top += p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11;
    const hedef = Math.min(3, Math.max(1, 105 / (top / 192 + 1)));
    kazanc += (hedef - kazanc) * (kareSay < 3 ? 1 : 0.35);
  }
  return girdi;
}

function sonucGeldi(r) {
  const b = bekleyen;
  bekleyen = null;
  if (!b || ekran !== 'kamera') return;
  if (b.kilitli) sahne.kareDegistir();
  eller = izleyici.guncelle(r, b.yer, b.an);
  ellerAn = b.an;
  alan.guncelle(eller, b.an);
  efekt.izEkle(eller, b.an);
}

async function kameralariListele() {
  try {
    const liste = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === 'videoinput' && d.deviceId);
    const simdiki = akis?.getVideoTracks()[0].getSettings().deviceId;
    $('kameraSatiri').hidden = liste.length < 2;
    $('kameraSec').replaceChildren(...liste.map((d, i) => new Option(d.label || `Kamera ${i + 1}`, d.deviceId, false, d.deviceId === simdiki)));
  } catch {
    $('kameraSatiri').hidden = true;
  }
}

// ------------------------------------------------------------------ dokunma ve fare

const isaretciler = new Map();
let isaretciNo = 100;

function isaretci(e) {
  let p = isaretciler.get(e.pointerId);
  if (!p) isaretciler.set(e.pointerId, (p = { id: ++isaretciNo, tur: e.pointerType, tut: false, bas: null }));
  p.x = e.clientX;
  p.y = e.clientY;
  return p;
}

const erim = () => efekt.k * 88; // işaretçinin "avuç boyu"

$('sahne').addEventListener('pointerdown', (e) => {
  if (ekran !== 'dokun' || e.button > 0) return;
  e.preventDefault();
  sesAc();
  $('sahne').setPointerCapture?.(e.pointerId);
  const p = isaretci(e);
  const t = simdi();
  p.bas = { x: p.x, y: p.y, t };
  const yakin = alan.bul(p.x, p.y, alan.erim(erim()));
  p.uzerinde = yakin?.tel ?? null;
  if (p.tur !== 'touch') {
    // Fare: uçtan ya da gövdeden tutar; boş yerden sürükleyince yeni tel gerer.
    p.tut = true;
    if (!yakin) isaretciler.set('sabit', { id: ++isaretciNo, tur: 'sabit', x: p.x, y: p.y, tut: true });
  } else if (yakin && yakin.uc !== 'govde') p.tut = true;
  else if (yakin) {
    p.uzerinde = null;
    dokunCal(yakin.tel, p, t);
  }
  else {
    const oteki = [...isaretciler.values()].find((q) => q !== p && q.tur === 'touch' && q.bas && !q.tut && !q.bitti && t - q.bas.t < 0.7 && Math.hypot(q.x - q.bas.x, q.y - q.bas.y) < 40);
    if (oteki) oteki.tut = p.tut = true;
  }
});

$('sahne').addEventListener('pointermove', (e) => {
  if (ekran === 'dokun') isaretci(e);
});

function birakildi(e) {
  const p = isaretciler.get(e.pointerId);
  if (!p) return;
  const t = simdi();
  if (p.uzerinde && p.bas && t - p.bas.t < 0.35 && Math.hypot(p.x - p.bas.x, p.y - p.bas.y) < 8) dokunCal(p.uzerinde, p, t);
  p.tut = false;
  p.bas = null;
  p.bitti = p.tur === 'touch' || e.type !== 'pointerup';
  const sabit = isaretciler.get('sabit');
  if (sabit) {
    sabit.tut = false;
    sabit.bitti = true;
  }
}
for (const tur of ['pointerup', 'pointercancel', 'pointerleave']) $('sahne').addEventListener(tur, birakildi);

// Telin üstüne dokunmak da çalar.
function dokunCal(tel, p, t) {
  const L2 = alan.boy(tel) ** 2 || 1;
  const s = Math.min(0.94, Math.max(0.06, ((p.x - tel.a.x) * (tel.b.x - tel.a.x) + (p.y - tel.a.y) * (tel.b.y - tel.a.y)) / L2));
  alan.cal(tel, {
    yer: s,
    siddet: 0.55,
    yon: 1,
    el: p.id,
    x: tel.a.x + (tel.b.x - tel.a.x) * s,
    y: tel.a.y + (tel.b.y - tel.a.y) * s,
    gidis: { x: 0, y: 1 },
    t,
  });
}

function isaretciElleri() {
  const liste = [];
  for (const [k, p] of isaretciler) {
    const u = { x: p.x, y: p.y };
    liste.push({ id: p.id, boy: erim(), uclar: [null, p.tur === 'sabit' ? null : u, null, null, null], tut: { var: p.tut, x: p.x, y: p.y, birak: u }, kesin: true });
    if (p.bitti) isaretciler.delete(k);
  }
  return liste;
}

// ------------------------------------------------------------------ çizim döngüsü

const azHareket = matchMedia('(prefers-reduced-motion: reduce)');
let sonT = simdi();
let kareSure = 1 / 60;
let sonKalite = 0;
let yukseltme = 0;
let sonVideoAn = -1;

function kare() {
  requestAnimationFrame(kare);
  const t = simdi();
  const gecen = t - sonT;
  const dt = Math.min(0.05, gecen);
  sonT = t;

  // Ekran kartı yetişemiyorsa ışık katmanının çözünürlüğünü biraz düşür.
  if (gecen < 0.2) kareSure += (gecen - kareSure) * 0.04;
  // Sıkışıklık geçiciyse geri yükselt.
  const yavas = kareSure > 0.037 && t - sonKalite > 2.5 && t - acilis > 3 && sahne.kalite > 0.5;
  const rahat = kareSure < 0.02 && t - sonKalite > 6 && sahne.kalite < 1 && yukseltme < 4;
  if (yavas || rahat) {
    if (rahat) yukseltme++;
    sahne.kalite = Math.min(1, sahne.kalite * (yavas ? 0.82 : 1 / 0.82));
    sonKalite = t;
    sahne.boyutla(W, H, dpr);
  }

  let teller = alan.teller;
  let cizilenKare = TAM_EKRAN_KARE;
  let karart = ayar.karart;
  if (ekran === 'giris') {
    const g = azHareket.matches ? (donuk ??= gosteriyiDondur()) : hayalet.adim(t);
    if (g.sonme < 1 && gosteri.teller.length) gosteri.temizle();
    if (g.sonme === 1 && !azHareket.matches) gosteri.guncelle(g.eller, t);
    eller = g.sonme > 0 ? g.eller : [];
    if (!azHareket.matches) efekt.izEkle(eller, t);
    sahne.kareYukle(hayalet.ciz(eller), hayalet.tuval.width, hayalet.tuval.height);
    teller = gosteri.teller;
    karart = 0.5;
  } else if (ekran === 'dokun') {
    eller = isaretciElleri();
    alan.guncelle(eller, t);
    efekt.izEkle(eller, t);
    karart = 0.5;
  } else if (akis) {
    if (!kamera.requestVideoFrameCallback && kamera.currentTime !== sonVideoAn) {
      sonVideoAn = kamera.currentTime;
      kareGeldi(t);
    }
    if (t - ellerAn > 0.4) {
      if (eller.length) alan.guncelle([], t);
      eller = [];
    }
    if (yer) {
      const kx = yer.vw * yer.s;
      const ky = yer.vh * yer.s;
      cizilenKare = ayna ? [1 + yer.ox / kx, -W / kx, -yer.oy / ky, H / ky] : [-yer.ox / kx, W / kx, -yer.oy / ky, H / ky];
    }
  }
  yol.izle(t, dt);

  efekt.sade = azHareket.matches;
  sahne.basla();
  efekt.ciz(sahne, { teller, eller, t, dt, iskelet: ayar.iskelet && ekran === 'kamera', gecmis: ekran !== 'giris' });
  sahne.bitir({ yer: cizilenKare, karart, kare: Math.min(1, (t - acilis) / 0.6), an: t });
  yazilariCiz(yaziC, { teller, W, H, dpr, t, ad: ekran === 'giris' ? notaAdi : ad, durum, ust: guvenli.ust, sol: guvenli.sol });
}

// Hareketi azalt açıksa gösterinin tek bir anı gösterilir: teller kurulu, el çalmaya hazır.
let donuk = null;
function gosteriyiDondur() {
  let g;
  for (let z = 0; z < 6.9; z += 1 / 60) {
    g = hayalet.adim(z);
    gosteri.guncelle(g.eller, z);
  }
  for (const tel of gosteri.teller) tel.dogum = tel.sonCalma = -99;
  efekt.kivilcim = [];
  efekt.halkalar = [];
  return g;
}

const guvenli = { ust: 0, sol: 0 };
function boyutla() {
  W = Math.max(1, innerWidth);
  H = Math.max(1, innerHeight);
  dpr = Math.min(3, devicePixelRatio || 1);
  sahne.boyutla(W, H, dpr);
  yaziTuvali.width = Math.round(W * dpr);
  yaziTuvali.height = Math.round(H * dpr);
  alan.yenidenBoyutla(W, H);
  gosteri.yenidenBoyutla(W, H);
  efekt.boyutla(W, H);
  cikYaz();
  const s = getComputedStyle($('giris'));
  guvenli.ust = Math.max(0, parseFloat(s.paddingTop) - 28 || 0);
  guvenli.sol = parseFloat(getComputedStyle($('dugmeler')).left) || 0;
  guvenli.sol = Math.max(0, guvenli.sol > 60 ? 0 : guvenli.sol - 10);
  const dik = H > W;
  hayalet.yerlestir(dik ? { x: W * 0.02, y: H * 0.03, w: W * 0.96, h: H * 0.5 } : { x: W * 0.46, y: H * 0.1, w: W * 0.52, h: H * 0.8 }, W, H, gosteri.olcek);
  gosteri.yukle([]);
  donuk = null;
  if (ekran !== 'kamera') sahne.kareYukle(hayalet.ciz(null), hayalet.tuval.width, hayalet.tuval.height);
}

// ------------------------------------------------------------------ ayarlar

function ayarlariAc(ac = $('ayarlar').hidden) {
  $('ayarlar').hidden = !ac;
  $('ayarAc').setAttribute('aria-expanded', ac);
  if (ac) $('ayarKapat').focus({ preventScroll: true });
  else if (ekran !== 'giris') $('ayarAc').focus({ preventScroll: true });
}

function ayarlariKur() {
  $('hazirlar').append(
    ...Object.entries(HAZIRLAR).map(([k, h]) => {
      const d = document.createElement('button');
      d.type = 'button';
      d.textContent = h.ad;
      d.onclick = () => hazirKur(k);
      return d;
    }),
  );
  $('tinilar').append(
    ...Object.entries(TINILAR).map(([k, a]) => {
      const l = document.createElement('label');
      const i = Object.assign(document.createElement('input'), { type: 'radio', name: 'tini', value: k });
      const s = document.createElement('span');
      s.textContent = a;
      l.append(i, s);
      return l;
    }),
  );
  $('dizi').append(...Object.entries(DIZILER).map(([k, d]) => new Option(d.ad, k)));

  const secili = (isim, deger) => {
    for (const i of document.getElementsByName(isim)) i.checked = i.value === String(deger);
  };
  const goster = () => {
    secili('tini', ayar.tini);
    secili('oktav', ayar.oktav);
    secili('hece', ayar.hece ? 1 : 0);
    $('dizi').value = ayar.dizi;
    const kokler = ayar.hece ? HECE : HARF;
    $('kok').replaceChildren(...kokler.map((a, i) => new Option(a, i, false, i === ayar.kok)));
    $('kok').disabled = ayar.dizi === 'kromatik';
    $('duzey').value = ayar.duzey;
    $('karart').value = ayar.karart;
    $('gererken').checked = ayar.gererken;
    $('iskelet').checked = ayar.iskelet;
  };
  goster();

  $('ayarlar').addEventListener('input', (e) => {
    const i = e.target;
    if (i.name === 'tini') {
      ayar.tini = i.value;
      if (ses) {
        ses.tini = i.value;
        isit();
        // Seçilen tını hemen duyulsun
        setTimeout(() => ses.cal({ nota: cal_(alan.teller.find((t) => t.nota !== null)?.nota ?? 76), siddet: 0.6 }), 120);
      }
    } else if (i.name === 'oktav') {
      ayar.oktav = +i.value;
      isit();
    } else if (i.name === 'hece') ayar.hece = i.value === '1';
    else if (i.id === 'dizi' || i.id === 'kok') {
      ayar.dizi = $('dizi').value;
      ayar.kok = +$('kok').value;
      alan.diziSec(ayar.dizi, ayar.kok);
      isit();
    } else if (i.id === 'duzey') {
      ayar.duzey = +i.value;
      ses?.duzey(ayar.duzey ** 1.6 * 1.2);
    } else if (i.id === 'karart') ayar.karart = +i.value;
    else if (i.id === 'gererken' || i.id === 'iskelet') ayar[i.id] = i.checked;
    else if (i.id === 'kameraSec') {
      ayar.kamera = i.value;
      kameraDurdur();
      kameraAc();
    }
    if (i.type !== 'range') goster();
    sakla();
  });
}

// ------------------------------------------------------------------ düğmeler ve tuşlar

const geriAl = () => {
  if (alan.geriAl()) {
    isit();
    durumYaz('Geri alındı');
  }
  sakla();
};
const temizle = () => {
  if (!alan.teller.length) return;
  alan.temizle();
  durumYaz('Teller temizlendi');
};

$('kameraAc').onclick = kameraAc;
$('dokunAc').onclick = dokunAc;
$('geriAl').onclick = geriAl;
$('temizle').onclick = temizle;
$('ayarAc').onclick = () => ayarlariAc();
$('ayarKapat').onclick = () => ayarlariAc(false);
$('cik').onclick = cik;
$('hazirKur').onclick = () => hazirKur('video');
$('yolGec').onclick = () => yol.bitir();
$('yolAc').onclick = () => {
  ayar.yolBitti = false;
  yol.calindi = false;
  ayarlariAc(false);
  yol.basla();
};
if (document.fullscreenEnabled) {
  $('tamEkran').hidden = false;
  $('tamEkran').onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => ($('tamEkran').hidden = true));
}

addEventListener('keydown', (e) => {
  if (ekran === 'giris' || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === 'Escape' && !$('ayarlar').hidden) return ayarlariAc(false);
  if (/^(select|textarea)$/i.test(e.target.tagName) || (e.target.type === 'range' && /^\d$/.test(e.key))) return;
  const k = e.key.toLocaleLowerCase('en');
  if (/^[1-9]$/.test(k) && !e.repeat) {
    sesAc();
    siradaki(k - 1);
  } else if (k === 'z') geriAl();
  else if (k === 'c') temizle();
  else if (k === 'a') ayarlariAc();
  else if (k === 'h') govde.classList.toggle('gizle');
});

// Kamerayla çalarken düğmeler kendiliğinden çekilir, fare oynayınca döner.
let sakinlik = 0;
function uyandir() {
  govde.classList.remove('sakin');
  clearTimeout(sakinlik);
  sakinlik = setTimeout(() => {
    if (ekran === 'kamera' && $('ayarlar').hidden) govde.classList.add('sakin');
  }, 4000);
}
for (const olay of ['pointermove', 'pointerdown', 'keydown']) addEventListener(olay, uyandir, { passive: true });
addEventListener('pointerdown', () => ses && ses.c.state !== 'running' && sesAc(), { passive: true });

document.addEventListener('visibilitychange', () => {
  if (document.hidden) return;
  efekt.izler.clear();
  if (ses) sesAc();
  if (akis) {
    kamera.play().catch(() => {});
    if (!kilit || kilit.released) uyanikTut();
  }
});
addEventListener('resize', boyutla);
navigator.mediaDevices?.addEventListener?.('devicechange', () => akis && kameralariListele());

// ------------------------------------------------------------------ başlangıç

function basla() {
  const teller = oku();
  ayarlariKur();
  boyutla();
  alan.dizi = ayar.dizi;
  alan.kok = ayar.kok;
  alan.yukle(teller);
  sakla();
  try {
    const an = +sessionStorage.getItem(DEPO + '-izin');
    if (an && Date.now() - an < 90000) uyar('Kameraya izin verdiysen Kamerayı aç düğmesine bir kez daha bas.');
    sessionStorage.removeItem(DEPO + '-izin');
  } catch {
    /* önemli değil */
  }
  document.fonts?.load('italic 500 24px Newsreader');
  document.fonts?.load('italic 700 17px Newsreader');
  requestAnimationFrame(kare);
}
basla();

// Denemeler ve tanıtım çekimi için
export const ic = {
  alan,
  gosteri,
  efekt,
  sahne,
  ayar,
  yol,
  isaretciler,
  get ekran() {
    return ekran;
  },
  get takip() {
    return takip;
  },
  get ses() {
    return ses;
  },
  get eller() {
    return eller;
  },
  get kareSure() {
    return kareSure;
  },
  get kazanc() {
    return kazanc;
  },
};
