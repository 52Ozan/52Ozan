// Görüntünün ekrana yerleşimi. Döner: tuvalin sayfadaki yeri (x, y, w, h), ölçek (s)
// ve görüntünün tuvalin dışında kalan sol ve üst payı (kx, ky).

// Çekim: iki el de kadrajda kalsın diye görüntü en çok `kirpma` oranında taşar, gerisi boş bırakılır.
export function sigdir(W, H, vw, vh, kirpma = 1.25) {
  const az = Math.min(W / vw, H / vh);
  const s = Math.min(Math.max(W / vw, H / vh), az * kirpma);
  const w = Math.min(W, vw * s);
  const h = Math.min(H, vh * s);
  return { x: (W - w) / 2, y: (H - h) / 2, w, h, s, kx: (vw * s - w) / 2, ky: (vh * s - h) / 2, vw, vh };
}

// Giriş: görüntü alanı tümüyle kaplar; odak (0-1) elden geldiğince ortada kalır.
export function kapla(alan, vw, vh, odakX = 0.5, odakY = 0.5) {
  const s = Math.max(alan.w / vw, alan.h / vh);
  const pay = (gorunen, tam, odak) => Math.min(tam - gorunen, Math.max(0, tam * odak - gorunen / 2));
  return { ...alan, s, kx: pay(alan.w, vw * s, odakX), ky: pay(alan.h, vh * s, odakY), vw, vh };
}

// Görüntünün tuvale düşen bölümü, doku ölçüsüyle: [x0, y0, en, boy]. Aynalıysa sağdan sola okunur.
export function dokuYeri({ w, h, s, kx, ky, vw, vh, ayna }) {
  const [x0, en] = [kx / (vw * s), w / (vw * s)];
  return [ayna ? 1 - x0 : x0, ky / (vh * s), ayna ? -en : en, h / (vh * s)];
}
