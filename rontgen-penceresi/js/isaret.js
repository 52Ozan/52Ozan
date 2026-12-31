// Çizgi katmanı (2B): pencere çerçeveleri, ölçü paneli, yüz işaretleri, kıstırma imleci, yan harfleri.

const BEYAZ = '244,238,248';
const TEK = '"Martian Mono", ui-monospace, monospace';

const cizgi = (c, ...n) => {
  c.beginPath();
  n.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
  c.stroke();
};

// Kenar boyunca cetvel çentikleri, içe doğru
function cetvel(c, x, y, w, h, k, a) {
  const adim = 9 * k;
  c.strokeStyle = `rgba(${BEYAZ},${0.5 * a})`;
  c.lineWidth = 1;
  c.beginPath();
  for (const [uz, f] of [
    [w, (d, b) => [x + d, y, x + d, y + b]],
    [w, (d, b) => [x + d, y + h, x + d, y + h - b]],
    [h, (d, b) => [x, y + d, x + b, y + d]],
    [h, (d, b) => [x + w, y + d, x + w - b, y + d]],
  ])
    for (let i = 1; i * adim < uz - 3; i++) {
      const [x0, y0, x1, y1] = f(i * adim, (i % 5 ? 3.5 : 8) * k);
      c.moveTo(x0, y0);
      c.lineTo(x1, y1);
    }
  c.stroke();
}

export function cerceveCiz(c, p, k, t, secili) {
  const { x, y, w, h } = p;
  const a = p.solma ?? 1;
  if (w < 2 || h < 2) return;
  c.strokeStyle = `rgba(${BEYAZ},${0.82 * a})`;
  c.lineWidth = Math.max(1, 1.1 * k);
  c.strokeRect(x, y, w, h);
  if (w > 40 && h > 40) cetvel(c, x, y, w, h, k, a);
  // Köşe ayraçları dışta durur; tutulurken biraz açılır.
  const ac = (p.tutulu ? 9 : 7) * k;
  const L = Math.min(24 * k, w * 0.4, h * 0.4);
  c.strokeStyle = `rgba(${BEYAZ},${(secili ? 0.98 : 0.75) * a})`;
  c.lineWidth = 3.2 * k;
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
    const kx = (sx < 0 ? x : x + w) + sx * ac;
    const ky = (sy < 0 ? y : y + h) + sy * ac;
    cizgi(c, [kx - sx * L, ky], [kx, ky], [kx, ky - sy * L]);
  }
}

const ortusme = (a, b) => Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) * Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

// Ölçü paneline yer arar: seçili pencerenin sağı, solu, altı, üstü; hepsi doluysa öteki pencerelerin yanı.
// engeller: panelin üstüne gelmemesi gereken kutular; kesin olanlara hiç değmez. onceki: yer değiştirip durmasın diye.
export function panelYeri(secili, pencereler, engeller, w, h, k, W, H, onceki) {
  if (w + 24 > W) return null;
  const pay = 22 * k;
  const kenar = 12;
  const alan = w * h;
  const sigdir = (v, enCok) => Math.min(enCok - kenar, Math.max(kenar, v));
  let iyi = null;
  for (const p of [secili, ...pencereler.filter((q) => q !== secili)]) {
    const yanlar = [
      ['sag', p.x + p.w + pay, sigdir(p.y - 4 * k, H - h)],
      ['sol', p.x - pay - w, sigdir(p.y - 4 * k, H - h)],
      ['alt', sigdir(p.x, W - w), p.y + p.h + pay],
      ['ust', sigdir(p.x, W - w), p.y - pay - h],
    ];
    yanlar.forEach(([yan, x, y], i) => {
      if (x < kenar - 1 || y < kenar - 1 || x + w > W - kenar + 1 || y + h > H - kenar + 1) return;
      const kutu = { x, y, w, h };
      if (engeller.some((e) => e.kesin && ortusme(kutu, e) > 0)) return;
      let ceza = i * 0.04 + (p === secili ? 0 : 0.3);
      for (const e of engeller) ceza += (ortusme(kutu, e) / alan) * 1.5;
      for (const q of pencereler) ceza += ortusme(kutu, q) / alan;
      if (onceki && onceki.p === p && onceki.yan === yan) ceza -= 0.12;
      if (!iyi || ceza < iyi.ceza) iyi = { p, yan, x, y, ceza };
    });
  }
  return iyi && iyi.ceza < 0.75 ? iyi : null;
}

// Dar ekranda satırlar iki sütuna bölünür.
const PANEL = (k, W) => {
  const boy = Math.max(13, 13.5 * k);
  const sutun = W < 560 ? 2 : 1;
  const sw = sutun > 1 ? Math.min(boy * 12.2, (W - 24 - boy * 1.6) / 2) : boy * 12.2;
  return { boy, ara: boy * 1.52, sutun, sw, w: sw * sutun + (sutun - 1) * boy * 1.6 };
};
export const panelBoyu = (k, W, satir) => {
  const { ara, w, sutun } = PANEL(k, W);
  return [w, ara * (Math.ceil(satir / sutun) + 1.35)];
};

export function panelCiz(c, { x, y }, k, W, satirlar, t, canli) {
  const { boy, ara, w, sutun, sw } = PANEL(k, W);
  const kat = Math.ceil(satirlar.length / sutun);
  c.save();
  // Aydınlık odada da okunsun
  c.shadowColor = 'rgba(8,5,12,.95)';
  c.shadowBlur = 7 * k;
  c.strokeStyle = `rgba(${BEYAZ},.8)`;
  c.lineWidth = 1.3 * k;
  c.beginPath();
  for (let i = 0; i <= 64; i++) {
    const u = i / 64;
    const v = Math.sin(u * 46 + t * 7) * (canli ? 0.28 : 0.05) + Math.sin(u * 17 - t * 4.3) * (canli ? 0.2 : 0.03);
    const py = y + ara * 0.42 + v * ara * 0.6;
    i ? c.lineTo(x + u * w, py) : c.moveTo(x, py);
  }
  c.stroke();
  c.font = `500 ${boy}px ${TEK}`;
  c.textBaseline = 'middle';
  satirlar.forEach(([ad, deger], i) => {
    const px = x + Math.floor(i / kat) * (sw + boy * 1.6);
    const py = y + ara * ((i % kat) + 1.5);
    c.textAlign = 'left';
    c.fillStyle = `rgba(${BEYAZ},.76)`;
    c.fillText(ad, px, py);
    c.textAlign = 'right';
    c.fillStyle = `rgb(${BEYAZ})`;
    c.fillText(deger, px + sw, py);
  });
  c.restore();
}

// Yüzdeki ölçü noktaları: n(k) -> ekran noktası
export function yuzCiz(c, n, k, a) {
  if (a < 0.02) return;
  const goz = (p, q) => ({ x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 });
  const solG = goz(n(33), n(133));
  const sagG = goz(n(263), n(362));
  const alin = n(9);
  const cene = n(152);
  c.save();
  c.lineWidth = Math.max(1, 1.1 * k);
  c.strokeStyle = `rgba(${BEYAZ},${0.62 * a})`;
  cizgi(c, [solG.x, solG.y], [sagG.x, sagG.y]);
  cizgi(c, [n(61).x, n(61).y], [n(291).x, n(291).y]);
  cizgi(c, [alin.x, alin.y], [n(1).x, n(1).y], [cene.x, cene.y]);
  // Orta eksen başın üstüne ve çenenin altına kesik çizgiyle uzar.
  const dx = alin.x - cene.x;
  const dy = alin.y - cene.y;
  c.setLineDash([4 * k, 5 * k]);
  c.strokeStyle = `rgba(${BEYAZ},${0.4 * a})`;
  cizgi(c, [alin.x, alin.y], [alin.x + dx * 0.95, alin.y + dy * 0.95]);
  cizgi(c, [cene.x, cene.y], [cene.x - dx * 0.6, cene.y - dy * 0.6]);
  c.setLineDash([]);
  const s = 4.1 * k;
  c.lineWidth = 1.5 * k;
  c.strokeStyle = `rgba(${BEYAZ},${0.95 * a})`;
  c.fillStyle = `rgba(16,10,20,${0.5 * a})`;
  for (const p of [alin, solG, sagG, n(1), n(61), n(291), cene, n(234), n(454)]) {
    c.fillRect(p.x - s, p.y - s, s * 2, s * 2);
    c.strokeRect(p.x - s, p.y - s, s * 2, s * 2);
  }
  c.restore();
}

// Kıstırma imleci: parmaklar yaklaştıkça halka daralır, tutunca dolar.
export function imlecCiz(c, e, k) {
  const { x, y, var: tutuyor } = e.tut;
  const yakin = tutuyor ? 1 : Math.max(0, Math.min(1, (0.62 - e.aciklik) / 0.36));
  if (yakin < 0.04) return;
  const r = (tutuyor ? 11 : 13 + (1 - yakin) * 20) * k;
  c.save();
  c.shadowColor = 'rgba(8,5,12,.8)';
  c.shadowBlur = 5 * k;
  c.strokeStyle = `rgba(${BEYAZ},${tutuyor ? 1 : yakin * 0.75})`;
  c.lineWidth = (tutuyor ? 2.6 : 1.6) * k;
  c.beginPath();
  c.arc(x, y, r, 0, 7);
  c.stroke();
  if (tutuyor) {
    c.fillStyle = `rgb(${BEYAZ})`;
    c.beginPath();
    c.arc(x, y, 3.6 * k, 0, 7);
    c.fill();
  }
  c.restore();
}

// Röntgen filmlerindeki kurşun harf gibi: pencerede hangi el var
export function yanHarfi(c, p, k, yazi) {
  if (!yazi || p.w < 90 || p.h < 90) return;
  c.save();
  c.font = `700 ${Math.max(13, 18 * k)}px ${TEK}`;
  c.textBaseline = 'alphabetic';
  c.textAlign = 'left';
  c.shadowColor = 'rgba(8,5,12,.9)';
  c.shadowBlur = 6 * k;
  c.fillStyle = `rgba(${BEYAZ},.94)`;
  c.fillText(yazi, p.x + 14 * k, p.y + p.h - 14 * k);
  c.restore();
}
