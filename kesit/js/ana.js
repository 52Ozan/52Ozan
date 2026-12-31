// Kesit: ana döngü, kamera, ekranlar ve denetimler.

import { Etkilesim, GORUNUMLER } from './etkilesim.js';
import { Gosteri } from './gosteri.js';
import { Hud } from './hud.js';
import { Kamera, kis } from './mat.js';
import { KUTU, Sahne } from './sahne.js';
import { Ses } from './ses.js';
import { ElIzleyici, HAM_PIKSEL, TOPLAM_BAYT, Takip, YuzIzleyici, destekVar } from './takip.js';
import { VERI_BAYT, kafaYukle } from './veri.js';

const $ = (id) => document.getElementById(id);
const govde = document.body;
const DEPO = 'kesit';
const simdi = () => performance.now() / 1000;
const azHareket = matchMedia('(prefers-reduced-motion: reduce)');
const telefon = matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 820;

let W = 1;
let H = 1;
let dpr = 1;
let ekran = 'giris';
let acilis = simdi();
let kafa = null;
let gosteri = null;
let ses = null;
let sahne;
const kam = new Kamera();
const hud = new Hud($('hud'));
const etk = new Etkilesim({ olay: (ad, b) => olay(ad, b) });
const guvenli = { ust: 0, sag: 0, sol: 0, alt: 0 };

// ------------------------------------------------------------------ iletiler

function uyar(metin) {
  // Az hareket isteyende gösteri tek karedir; yazıların yeri değişince o kare yeniden kurulur.
  if (azHareket.matches && $('uyari').textContent !== metin) gosteri?.sifirla();
  $('uyari').textContent = metin;
  $('uyari').hidden = !metin;
  solSinir();
}

try {
  sahne = new Sahne($('sahne'));
} catch (h) {
  console.warn(h);
  uyar('Bu tarayıcı üç boyutlu çizimi açamadı. Güncel bir Chrome, Safari ya da Firefox ile dene; tarayıcının donanım hızlandırması kapalıysa aç.');
  $('kameraAc').disabled = $('serbestAc').disabled = true;
  $('yukleme').hidden = true;
}

// ------------------------------------------------------------------ ses

function sesAc() {
  try {
    if (!ses) {
      const A = window.AudioContext || window.webkitAudioContext;
      if (!A) return;
      ses = new Ses(new A({ latencyHint: 'interactive' }));
      if ($('sesDugme').getAttribute('aria-pressed') === 'false') ses.sessiz(true);
    }
    ses.ac().catch(() => {});
  } catch (h) {
    console.warn('Ses açılamadı:', h);
  }
}
function sesDegis() {
  const acik = $('sesDugme').getAttribute('aria-pressed') !== 'true';
  $('sesDugme').setAttribute('aria-pressed', acik);
  $('sesDugme').textContent = acik ? 'Ses açık' : 'Ses kapalı';
  if (acik) sesAc();
  ses?.sessiz(!acik);
}

function olay(ad, b) {
  if (ekran === 'giris') return;
  ses?.olay(ad, b);
  if (ad === 'bas') hud.bas(b.d, etk.t);
  yol.olay(ad);
  if (ad === 'palet') $('kGor').value = b.gor;
  if (ad === 'eksen') $('kEksen').value = b.i;
}

// ------------------------------------------------------------------ ipuçları

// Her ipucu, istediği hareket yapılınca kendiliğinden bir sonrakine geçer.
const YOL = {
  kamera: [
    ['İki elinle havada tut: başparmağınla işaret parmağını birleştir. Çerçeve açılır.', ['cerceve']],
    ['Sağdaki sürgüyü iki parmağınla tut, yukarı çek.', ['kesim']],
    ['Sürgünün altındaki renkli düğmeye dokunur gibi tut: görünüm değişir.', ['palet']],
    ['Çeneni tutar gibi yap ve çek: kafatası eline gelir.', ['alindi']],
    ['Öteki elini düz aç, kafatasının önünden geçir. Avucun tarama düzlemi olur.', ['tarama']],
    ['Öteki elinle havada tut: kesme kutusu açılır.', ['kutu']],
    ['Kutunun bir yüzünü tut, içeri it.', ['yuzey']],
    ['Çarpıyla kutuyu kapat, kafatasını başına geri götür.', ['oturdu']],
  ],
  serbest: [
    ['Sürgüyü yukarı çek: kesit önden arkaya ilerler.', ['kesim']],
    ['Kafatasını sürükleyerek çevir.', ['donduruldu']],
    ['Renkli düğme görünümü, altındaki küp kesit yönünü değiştirir.', ['palet', 'eksen']],
    ['Köşesi kesik küp kesme kutusunu açar.', ['kutu']],
    ['Kutunun kenarından tut, içeri it.', ['yuzey']],
  ],
};
const yol = {
  liste: [],
  i: 0,
  bitis: 0,
  engel: '',
  basla(ad) {
    this.liste = YOL[ad];
    this.i = 0;
    this.bitis = 0;
    this.goster();
  },
  olay(ad) {
    // Sırası gelmemiş bir hareket yapılırsa o adım da yapılmış sayılır.
    const j = this.liste.findIndex(([, l], k) => k >= this.i && l.includes(ad));
    if (j < 0 || j > this.i + 3) return;
    this.i = j + 1;
    this.bitis = simdi() + 0.9;
  },
  goster() {
    let m = this.engel;
    if (!m && simdi() > this.bitis) m = this.liste[this.i]?.[0] || '';
    if (!m && this.engel === '' && simdi() <= this.bitis) return;
    if ($('ipucu').textContent !== m) $('ipucu').textContent = m;
  },
};

const HAREKET = {
  kamera: [
    ['İki elle havada tut', 'Çerçeve ve kesit sürgüsü açılır.'],
    ['Sürgüyü tut, yukarı çek', 'Kesit alından artkafaya ilerler.'],
    ['Renkli düğme', 'MR, beyin bölgeleri, ak ve gri madde, gerçek doku.'],
    ['Düzlemli küp', 'Kesit yönü: önden, yandan, üstten.'],
    ['Çeneni tutup çek', 'Kafatası eline gelir, elinle döner. Kafana götürünce yerine oturur.'],
    ['Öteki elini düz aç', 'Kafatası elindeyken avucun onu keser.'],
    ['Öteki elinle havada tut', 'Kafatası elindeyken kesme kutusu açılır. Yüzlerini tutup it.'],
    ['Çarpı', 'Çerçeveyi ya da kutuyu kapatır.'],
  ],
  serbest: [
    ['Sürükle', 'Kafatasını çevirir.'],
    ['Tekerlek ya da iki parmak', 'Yaklaştırır, uzaklaştırır.'],
    ['Sürgü', 'Kesiti ilerletir. Klavyede yukarı ve aşağı oklar.'],
    ['Renkli düğme', 'Görünümü değiştirir. Klavyede 1, 2, 3, 4.'],
    ['Düzlemli küp', 'Kesit yönünü değiştirir. Klavyede E.'],
    ['Köşesi kesik küp', 'Kesme kutusunu açar. Kenarlarından tutup içeri itersin. Klavyede K.'],
  ],
};
function hareketleriYaz() {
  const l = HAREKET[ekran === 'kamera' ? 'kamera' : 'serbest'];
  $('hareketler').replaceChildren(
    ...l.flatMap(([a, b]) => {
      const dt = document.createElement('dt');
      const dd = document.createElement('dd');
      dt.textContent = a;
      dd.textContent = b;
      return [dt, dd];
    }),
  );
}

// ------------------------------------------------------------------ ekranlar

function ekranSec(yeni) {
  ekran = yeni;
  govde.dataset.ekran = yeni;
  $('arac').hidden = yeni === 'giris';
  $('klavye').hidden = yeni !== 'serbest';
  $('cik').textContent = yeni === 'kamera' ? 'Kamerayı kapat' : 'Kapat';
  $('ipucu').textContent = '';
  yol.engel = '';
  yol.liste = [];
  acilis = simdi();
  eller = [];
  yuz = null;
  etk.sifirla(yeni === 'serbest' ? 'serbest' : 'kamera');
  etk.gor = etk.gor0 = 0;
  $('kSurgu').value = 0;
  $('kGor').value = 0;
  $('kEksen').value = 0;
  sahne.kareBirak();
  kam.ayna = yeni === 'kamera' && ayna;
  if (yeni === 'giris') {
    gosteri?.sifirla();
    ses?.dur();
    kam.kur(W, H, W, H);
  } else kam.kur(W, H, W, H);
  etk.yerlestir(W, H, guvenli);
  uyandir();
}

function serbestAc() {
  if (!kafa) return;
  sesAc();
  uyar('');
  ekranSec('serbest');
  yol.basla('serbest');
}

function cik() {
  kameraDurdur();
  ekranSec('giris');
  $('kameraAc').focus({ preventScroll: true });
}

// ------------------------------------------------------------------ kamera

const kamera = $('kamera');
let akis = null;
let ayna = true;
let takip = null;
let bekleyen = null;
let eller = [];
let yuz = null;
let sonucAn = -9;
const izleyici = new ElIzleyici();
const yuzIz = new YuzIzleyici();

const HATA = {
  NotAllowedError: 'Kamera izni alınamadı. İzin verdiysen düğmeye bir kez daha bas. Claude’un telefon uygulamasında kamera çalışmaz: sayfayı Safari’de ya da Chrome’da aç.',
  NotFoundError: 'Bu cihazda kamera bulunamadı. Bir kamera takıp yeniden dene ya da kamerasız incele.',
  NotReadableError: 'Kamera şu an başka bir uygulamada açık. Onu kapatıp yeniden dene.',
  yok: 'Bu tarayıcı kameraya erişemiyor. Sayfayı Safari’de ya da Chrome’da aç ya da kamerasız incele.',
};
HATA.SecurityError = HATA.NotAllowedError;

// Kamera izni verilince sayfa yenilenebiliyor; dönüşte kullanıcı nerede kaldığını bilsin.
function izinIstendi(evet) {
  try {
    if (evet) sessionStorage.setItem(DEPO + '-izin', Date.now());
    else sessionStorage.removeItem(DEPO + '-izin');
  } catch {
    /* önemli değil */
  }
}

async function kameraAc() {
  sesAc();
  uyar('');
  if (!navigator.mediaDevices?.getUserMedia) return uyar(HATA.yok);
  if (!destekVar()) return uyar('Bu tarayıcı el ve yüz takibini çalıştıramıyor. Güncel bir Chrome, Safari ya da Firefox ile aç; istersen kamerasız incele.');
  $('kameraAc').disabled = true;
  try {
    izinIstendi(true);
    const ac = (video) => navigator.mediaDevices.getUserMedia({ video, audio: false });
    akis = await ac({ width: { ideal: 1280 }, height: { ideal: 720 }, frameRate: { ideal: 30 }, facingMode: 'user' }).catch((h) => {
      // İstenen boyutu tanımayan kamera ne veriyorsa o alınır.
      if (h.name !== 'OverconstrainedError') throw h;
      return ac(true);
    });
    izinIstendi(false);
    kamera.srcObject = akis;
    await kamera.play();
  } catch (h) {
    console.warn('Kamera açılamadı:', h);
    kameraDurdur();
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
  ekranSec('kamera');
  izleyici.sifirla();
  yuzIz.sifirla();
  bekleyen = null;
  if (takip) takip.mesgul = false;
  videoyuDinle();
  uyanikTut();
  takibiHazirla();
}

let takipOran = 0;
async function takibiHazirla() {
  if (takip?.hazir) return yol.basla('kamera');
  if (takip) return;
  takip = new Takip({ sonuc: sonucGeldi });
  try {
    await takip.yukle((o) => (takipOran = o));
  } catch (h) {
    console.warn('Takip açılamadı:', h);
    takip = null;
    takipOran = 0;
    if (ekran !== 'kamera') return;
    cik();
    return uyar('El ve yüz takibi yüklenemedi. Bağlantını kontrol edip Kamerayı aç düğmesine yeniden bas.');
  }
  if (ekran === 'kamera') yol.basla('kamera');
}

function kameraDurdur() {
  for (const iz of akis?.getTracks() || []) iz.stop();
  akis = null;
  kamera.srcObject = null;
  kilit?.release?.().catch(() => {});
  kilit = null;
}

// Telefonda bakarken ekran kararmasın.
let kilit = null;
async function uyanikTut() {
  try {
    kilit = await navigator.wakeLock?.request('screen');
  } catch {
    /* izin yok */
  }
}

function videoyuDinle() {
  const buAkis = akis;
  if (!kamera.requestVideoFrameCallback) return;
  const f = (an, bilgi) => {
    if (akis !== buAkis) return;
    const c = bilgi.captureTime;
    kareGeldi((c && an - c > 0 && an - c < 250 ? c : an) / 1000);
    kamera.requestVideoFrameCallback(f);
  };
  kamera.requestVideoFrameCallback(f);
}

function kameraYerlestir() {
  kam.kur(W, H, kamera.videoWidth, kamera.videoHeight);
  etk.yerlestir(W, H, { ...guvenli, gor: Math.max(0, -kam.ox) });
}

// Yavaş cihazda her karede tek şey aranır: o an hangisi gerekliyse o daha sık.
let hizli = true;
let siraNo = 0;
function siradaki() {
  siraNo++;
  if (etk.mod === 'elde') return siraNo % 4 ? 1 : 2;
  if (eller.length) return siraNo % 2 ? 1 : 2;
  return siraNo % 3 ? 2 : 1;
}

let sonKareAn = 0;
let sonVideoAn = -1;
function kareGeldi(an) {
  const vw = kamera.videoWidth;
  const vh = kamera.videoHeight;
  if (ekran !== 'kamera' || !vw) return;
  an = sonKareAn = Math.max(an, sonKareAn + 0.001);
  if (kam.vw !== vw || kam.vh !== vh || kam.W !== W || kam.H !== H) kameraYerlestir();
  const canli = () => {
    sahne.kareYukle(kamera, 'canli');
    sahne.kareSec('canli');
  };
  if (!takip?.hazir) return canli();
  if (bekleyen && an - bekleyen.an > 1.5) {
    bekleyen = null;
    takip.mesgul = false;
  }
  // Takip hızlıysa ekranda tam da takip edilen kare gösterilir: kafatası yüzden kaymaz.
  // Yavaşsa görüntü akıcı kalsın diye canlı gösterilir, el ve yüz sırayla aranır.
  const kilitli = (hizli = takip.sure < (hizli ? 85 : 68));
  if (!takip.mesgul) {
    const no = takip.gonder(takipKaresi(vw, vh), an * 1000, kilitli ? 3 : siradaki());
    if (no !== null) {
      bekleyen = { an, no, kilitli };
      if (kilitli) sahne.kareYukle(kamera, no);
    }
  }
  if (!kilitli) canli();
}

const girdi = HAM_PIKSEL || typeof OffscreenCanvas === 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(2, 2);
const girdiC = girdi.getContext('2d', { alpha: false, willReadFrequently: HAM_PIKSEL });
const olcer = document.createElement('canvas');
olcer.width = 16;
olcer.height = 12;
const olcerC = olcer.getContext('2d', { willReadFrequently: true });
let isikKazanci = 1;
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
  // Tuval kendi üstüne eklenir: Safari videoyu çizerken "lighter"ı yok sayıyor.
  girdiC.globalCompositeOperation = 'lighter';
  for (let kalan = isikKazanci; kalan > 1.05; kalan /= 2) {
    girdiC.globalAlpha = Math.min(1, kalan - 1);
    girdiC.drawImage(girdi, 0, 0);
  }
  if (kareSay++ % 15 === 0) {
    olcerC.drawImage(kamera, 0, 0, 16, 12);
    const p = olcerC.getImageData(0, 0, 16, 12).data;
    let top = 0;
    for (let i = 0; i < p.length; i += 4) top += p[i] * 0.3 + p[i + 1] * 0.59 + p[i + 2] * 0.11;
    const hedef = Math.min(3, Math.max(1, 105 / (top / 192 + 1)));
    isikKazanci += (hedef - isikKazanci) * (kareSay < 3 ? 1 : 0.35);
  }
  return girdi;
}

function sonucGeldi(r) {
  const b = bekleyen;
  bekleyen = null;
  if (!b || ekran !== 'kamera') return;
  if (b.kilitli) sahne.kareSec(b.no);
  if (r.ne & 1) eller = izleyici.guncelle(r, kam, b.an);
  if (r.ne & 2) yuz = yuzIz.guncelle(r.yuz, kam.oran, b.an);
  sonucAn = simdi();
}

// ------------------------------------------------------------------ döngü

let sonT = simdi();
let kareSure = 1 / 60;
let kalite = 1;
let sonKalite = 0;
let yukseltme = 0;

function kare() {
  requestAnimationFrame(kare);
  const t = simdi();
  const gecen = t - sonT;
  sonT = t;
  adim(t, Math.min(0.05, gecen), gecen);
}

function adim(t, dt, gecen = dt) {
  // Ekran kartı yetişemiyorsa çözünürlüğü düşür, rahatlayınca geri yükselt.
  if (gecen < 0.25) kareSure += (gecen - kareSure) * 0.04;
  const yavas = kareSure > 0.036 && t - sonKalite > 2 && t - acilis > 2.5 && kalite > 0.42;
  const rahat = kareSure < 0.019 && t - sonKalite > 6 && kalite < 1 && yukseltme < 3;
  if (yavas || rahat) {
    if (rahat) yukseltme++;
    kalite = Math.min(1, kalite * (yavas ? 0.8 : 1.25));
    sonKalite = t;
    cozunurluk();
  }

  if (ekran === 'giris') {
    if (gosteri) {
      if (azHareket.matches) {
        if (gosteri.t === 0) while (gosteri.t < 9.2) gosteri.adim(1 / 60, sahne);
        dt = 1e-6;
      }
      sahne.ciz(gosteri.adim(dt, sahne));
      hud.ciz({ etk: gosteri.etk, t: gosteri.t, bas: H > W ? 0 : W * 0.47 });
    } else {
      sahne.ciz({ kam, t, varlik: 0 });
      hud.c.clearRect(0, 0, W, H);
    }
    return;
  }

  if (ekran === 'kamera') {
    if (!kamera.requestVideoFrameCallback && kamera.currentTime !== sonVideoAn) {
      sonVideoAn = kamera.currentTime;
      kareGeldi(t);
    }
    if (t - sonucAn > 0.7) {
      eller = [];
      yuz = null;
    }
    const mb = (x) => Math.round(x / 1e6);
    if (!takip?.hazir) yol.engel = takipOran < 1 ? `El ve yüz takibi iniyor: ${mb(takipOran * TOPLAM_BAYT)} / ${mb(TOPLAM_BAYT)} MB` : 'Takip açılıyor, birkaç saniye sürer.';
    else if (!kafa) yol.engel = `Kafa verisi iniyor: ${mb(kafaOran * VERI_BAYT)} / ${mb(VERI_BAYT)} MB`;
    else yol.engel = !etk.yuzVar && etk.mod !== 'elde' && t - acilis > 1.5 ? 'Yüzünü kameraya göster.' : '';
  }
  etk.guncelle({ eller, yuz: kafa ? yuz : null, kam, t, dt });
  imlecleriIlerlet();
  yol.goster();

  const d = etk.sahneDurumu();
  sahne.ciz({ kam, ...d, varlik: ekran === 'kamera' ? 1 : 0, karar: 0.6, parla: 0.3, t });
  hud.ciz({ etk, t, durum: durumSatirlari(), durumG: kis((t - acilis - 0.3) / 2.2), ust: guvenli.ust + (H > W ? 52 : 0), sol: guvenli.sol });
  ses?.surekli({
    acik: etk.opak,
    kesim: etk.kesimHizi || 0,
    kesik: etk.duzlemler.length ? 1 : 0,
    tarama: etk.mod === 'elde' ? etk.tarama.g : 0,
    yer: etk.tarama.g > 0.05 ? kis(0.5 + (etk.tarama.c?.[0] || 0) / 40) : etk.surgu.ss,
  });
  if (ekran === 'serbest' && document.activeElement !== $('kSurgu')) $('kSurgu').value = Math.round(etk.surgu.s * 100);
}

const vir = (x, n = 1) => x.toFixed(n).replace('.', ',');
function durumSatirlari() {
  const q = etk.duzlemler[0];
  const f = q && q.kim !== 'tarama' ? [0, 1, 2].findIndex((i) => Math.abs(q.n[i]) > 0.9) : -1;
  const derin = f >= 0 ? (q.n[f] > 0 ? KUTU.ust[f] - q.d : -KUTU.alt[f] - q.d) : null;
  const l = [];
  if (ekran === 'kamera') {
    l.push(['yüz', etk.yuzVar ? 'bulundu' : 'aranıyor']);
    l.push(['eller', String(eller.length)]);
    l.push(['takip', takip?.hazir ? `${Math.round(takip.sure)} ms` : 'açılıyor']);
  } else l.push(['kesitler', '738 x 0,33 mm']);
  l.push(['derinlik', derin === null ? 'yok' : `${vir(derin)} cm`]);
  l.push(['görünüm', GORUNUMLER[etk.gor]]);
  return l;
}

// ------------------------------------------------------------------ boyut

function cozunurluk() {
  const enCok = telefon ? 1.25e6 : 2.5e6;
  sahne?.boyut(W, H, Math.min(dpr, 2, Math.sqrt(enCok / (W * H))) * kalite);
}
function boyutla() {
  W = Math.max(1, innerWidth);
  H = Math.max(1, innerHeight);
  dpr = Math.min(3, devicePixelRatio || 1);
  const s = getComputedStyle(document.documentElement);
  for (const y of ['ust', 'alt', 'sol', 'sag']) guvenli[y] = parseFloat(s.getPropertyValue(`--${y}`)) || 0;
  hud.boyut(W, H, dpr);
  cozunurluk();
  etk.yerlestir(W, H, guvenli);
  if (ekran === 'kamera' && kamera.videoWidth) kameraYerlestir();
  else kam.kur(W, H, W, H);
  gosteriyiYerlestir();
}
// Gösterideki isimler soldaki yazıların üstüne binmesin
function solSinir() {
  if (!gosteri || H > W) return;
  let sag = 0;
  for (const e of document.querySelectorAll('#giris > :not([hidden])')) {
    const yazi = document.createRange();
    yazi.selectNodeContents(e);
    sag = Math.max(sag, (e.id === 'uyari' ? e : yazi).getBoundingClientRect().right);
  }
  gosteri.etk.ui.sol0 = Math.max(W * 0.42, sag + 14);
}
function gosteriyiYerlestir() {
  if (!gosteri) return;
  if (H > W) gosteri.yerlestir(W, H, { x: 0.46, y: 0.235, boy: Math.min(0.25, (0.38 * W) / H * 1.5), uiH: H * 0.56, pay: guvenli, tasi: 0.17, alt0: 0.4 });
  else gosteri.yerlestir(W, H, { x: 0.67, y: 0.41, boy: 0.42, pay: guvenli, sol0: W * 0.42, tasi: 0.55 });
  solSinir();
}

// ------------------------------------------------------------------ fare ve dokunma

const tuval = $('sahne');
let ikili = null;
const parmaklar = () => [...etk.imlecler.values()].filter((p) => !p.bitti);
tuval.addEventListener('pointerdown', (e) => {
  if (ekran === 'giris' || (e.pointerType === 'mouse' && e.button)) return;
  sesAc();
  tuval.setPointerCapture?.(e.pointerId);
  etk.imlecler.set(e.pointerId, { id: 'f' + e.pointerId, x: e.clientX, y: e.clientY, var: true, fare: true, dokunma: e.pointerType !== 'mouse' });
  const p = parmaklar();
  if (p.length === 2 && ekran === 'serbest') ikili = { u: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y), z: etk.donme.uzak };
});
tuval.addEventListener('pointermove', (e) => {
  const p = etk.imlecler.get(e.pointerId);
  if (p && !p.bitti) {
    const oteki = parmaklar().find((q) => q !== p);
    if (ikili && oteki) {
      p.x = e.clientX;
      p.y = e.clientY;
      yakinlas(ikili.z * (Math.hypot(p.x - oteki.x, p.y - oteki.y) / Math.max(20, ikili.u)));
      for (const k of etk.kol.values()) if (k.rol === 'dondur') Object.assign(k, { x0: k.n.x, y0: k.n.y });
      return;
    }
    if (etk.kol.get(p.id)?.rol === 'dondur' && Math.abs(e.clientX - p.x) + Math.abs(e.clientY - p.y) > 2) yol.olay('donduruldu');
    p.x = e.clientX;
    p.y = e.clientY;
    return;
  }
  if (ekran !== 'giris' && e.pointerType === 'mouse') {
    const u = etk._denetim(e.clientX, e.clientY, 6) || (etk.kutu.acik && etk._yuzSecEkran(e.clientX, e.clientY, kam) >= 0);
    tuval.classList.toggle('ustunde', !!u);
  }
});
for (const ad of ['pointerup', 'pointercancel'])
  tuval.addEventListener(ad, (e) => {
    const p = etk.imlecler.get(e.pointerId);
    if (p) p.bitti = true;
    ikili = null;
  });
// Hızlı bir dokunuş iki kare arasında başlayıp bitebilir; yine de bir kare basılı sayılır.
function imlecleriIlerlet() {
  let tutuyor = false;
  for (const [k, p] of etk.imlecler) {
    if (p.sil) etk.imlecler.delete(k);
    else if (p.bitti) {
      p.var = false;
      p.sil = true;
    } else tutuyor = true;
  }
  tuval.classList.toggle('tutuyor', tutuyor);
}
const yakinlas = (z) => (etk.donme.uzak = kis(z, 0.55, 2.6));
tuval.addEventListener(
  'wheel',
  (e) => {
    if (ekran !== 'serbest') return;
    e.preventDefault();
    yakinlas(etk.donme.uzak * Math.exp(-e.deltaY * (e.deltaMode ? 0.04 : 0.0014)));
  },
  { passive: false },
);

// ------------------------------------------------------------------ düğmeler ve tuşlar

$('kameraAc').onclick = kameraAc;
$('serbestAc').onclick = serbestAc;
$('cik').onclick = cik;
$('sesDugme').onclick = sesDegis;
$('yardimAc').onclick = () => {
  hareketleriYaz();
  $('yardim').showModal();
};
$('kaynakAc').onclick = () => $('kaynaklar').showModal();
for (const d of document.querySelectorAll('dialog')) {
  d.querySelector('.kapatir').onclick = () => d.close();
  d.addEventListener('click', (e) => e.target === d && d.close());
}
const surgule = (s) => {
  if (etk.surguVar) etk.surgu.s = kis(s);
};
$('kSurgu').oninput = (e) => surgule(e.target.value / 100);
$('kEksen').onchange = (e) => etk.eksenDegis(+e.target.value);
$('kGor').onchange = (e) => etk.gorunumSec(+e.target.value);
const kutuDegis = () => (etk.kutu.acik ? etk.kutuKapat() : etk.kutuAc());
$('kKutu').onclick = kutuDegis;

addEventListener('keydown', (e) => {
  if (ekran === 'giris' || e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
  if (/^(select|input)$/i.test(e.target.tagName)) return;
  const k = e.key.toLocaleLowerCase('en');
  if (k === 'escape') return etk.kapatVar ? etk.kapat() : cik();
  if (/^[1-4]$/.test(k)) etk.gorunumSec(k - 1);
  else if (k === 'm') sesDegis();
  else if (k === 'e') etk.eksenDegis();
  else if (k === 'k' && ekran === 'serbest') kutuDegis();
  else if (k === 'arrowup') surgule(etk.surgu.s + 0.02);
  else if (k === 'arrowdown') surgule(etk.surgu.s - 0.02);
  else if (k === 'arrowleft') etk.donme.vy -= 0.9;
  else if (k === 'arrowright') etk.donme.vy += 0.9;
  else if (k === '+' || k === '=') yakinlas(etk.donme.uzak * 1.12);
  else if (k === '-') yakinlas(etk.donme.uzak / 1.12);
  else return;
  sesAc();
  e.preventDefault();
});

// Kamerayla çalışırken düğmeler geri çekilir, fare oynayınca döner.
let sakinlik = 0;
function uyandir() {
  govde.classList.remove('sakin');
  clearTimeout(sakinlik);
  sakinlik = setTimeout(() => ekran === 'kamera' && govde.classList.add('sakin'), 4000);
}
for (const o of ['pointermove', 'pointerdown', 'keydown']) addEventListener(o, uyandir, { passive: true });
document.addEventListener('visibilitychange', () => {
  if (document.hidden) return ses?.c.suspend?.();
  if (ses && ekran !== 'giris') sesAc();
  if (akis) {
    kamera.play().catch(() => {});
    if (!kilit || kilit.released) uyanikTut();
  }
});
addEventListener('resize', boyutla);
tuval.addEventListener('webglcontextlost', (e) => {
  e.preventDefault();
  kameraDurdur();
  ekran = 'giris';
  govde.dataset.ekran = 'giris';
  $('arac').hidden = true;
  gosteri = null;
  uyar('Ekran kartı çizimi durdurdu. Sayfayı yenileyip yeniden dene.');
  $('kameraAc').disabled = $('serbestAc').disabled = true;
});

// ------------------------------------------------------------------ başlangıç

let kafaOran = 0;
async function kafayiYukle() {
  const agBekle = fetch(new URL('../veri/yuz-agi.json', import.meta.url)).then((y) => y.json());
  agBekle.catch(() => {});
  for (let deneme = 0; ; deneme++) {
    try {
      const k = await kafaYukle(sahne.gl, {
        hafif: telefon,
        ilerleme: (o) => {
          kafaOran = o;
          $('inen').value = o;
          $('inenYazi').textContent = o < 0.97 ? `Kafa verisi iniyor: ${vir((o * VERI_BAYT) / 1e6, 0)} / ${vir(VERI_BAYT / 1e6, 0)} MB` : 'Kafa verisi hazırlanıyor';
        },
      });
      sahne.kafaKoy(k);
      kafa = k;
      etk.isimler = k.isimler;
      break;
    } catch (h) {
      console.warn('Kafa verisi yüklenemedi:', h);
      if (deneme) {
        $('yukleme').hidden = true;
        return uyar('Kafa verisi yüklenemedi. Bağlantını kontrol edip sayfayı yenile.');
      }
      await new Promise((r) => setTimeout(r, 1500));
    }
  }
  $('yukleme').hidden = true;
  $('serbestAc').disabled = false;
  try {
    gosteri = new Gosteri({ yuzAgi: await agBekle, isimler: kafa.isimler });
    gosteri.etk.olay = (ad, b) => ad === 'bas' && hud.bas(b.d, gosteri.t);
    gosteriyiYerlestir();
  } catch (h) {
    console.warn('Gösteri açılamadı:', h);
  }
}

if (sahne) {
  $('serbestAc').disabled = true;
  boyutla();
  try {
    const an = +sessionStorage.getItem(DEPO + '-izin');
    if (an && Date.now() - an < 90000) uyar('Kameraya izin verdiysen Kamerayı aç düğmesine bir kez daha bas.');
    sessionStorage.removeItem(DEPO + '-izin');
  } catch {
    /* önemli değil */
  }
  document.fonts?.load('condensed 700 19px "Martian Mono"', 'Aşğı');
  document.fonts?.load('condensed 500 15px "Martian Mono"', 'Aşğı');
  kafayiYukle();
  requestAnimationFrame(kare);
}

// Denemeler için
export const ic = {
  etk,
  hud,
  kam,
  adim,
  yol,
  get sahne() { return sahne; },
  get gosteri() { return gosteri; },
  get takip() { return takip; },
  get ses() { return ses; },
  get ekran() { return ekran; },
  get eller() { return eller; },
  get yuz() { return yuz; },
  get kafa() { return kafa; },
  get kareSure() { return kareSure; },
};
