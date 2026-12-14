---
name: hydrogen-ses
description: Kullanıcı bir ses dosyası (mp3, wav, m4a, ogg, opus, flac, aac, ses kaydı, şarkı, sesli mesaj) gönderdiğinde ya da yüklediğinde, dosyayı Antigravity CLI (agy) üzerinden Gemini 4 Hydrogen'a gönderir ve Hydrogen'ın cevabını Türkçe aktarır. Kullanıcı "dinle", "ne diyor", "bu şarkı ne", "hydrogen'a gönder", "attım gönder" dese de demese de, mesajda bir ses dosyası yolu ya da yüklemesi varsa bu skill'i kullan. Ayrıca kullanıcı Hydrogen'a sesle ilgili bir soru sormak istediğinde de kullan.
---

# Ses dosyasını Gemini 4 Hydrogen'a gönder

Kullanıcı bir ses dosyası gönderdiğinde, sesi sen dinleyemediğin için dosyayı Antigravity CLI ile Gemini 4 Hydrogen'a iletir, onun cevabını kullanıcıya aktarırsın. Kullanıcı bunu açıkça istedi: "sana ses gönderdiğimde hydrogen'e gönder".

Betikler bu skill'in `scripts/` klasöründe. Aşağıda `SKILL_DIR` bu SKILL.md'nin bulunduğu klasör demek.

## Adımlar

1. **Dosya yolunu bul.** Yüklenen dosyalar genelde `/root/.claude/uploads/...` altında gelir; mesajda `@"..."` biçiminde de olabilir. Kullanıcı yanında bir soru sorduysa ("bu kim söylüyor?", "sözlerini yaz") onu soru olarak kullan; sormadıysa varsayılan soru yeterli.

2. **Gönder:**
   ```bash
   bash SKILL_DIR/scripts/sor.sh "<ses-dosyası>" ["<isteğe bağlı soru; dosya adı yerine SESDOSYASI yaz>"]
   ```
   Betik gerekiyorsa `agy`yi kurar, dosyayı kopyalar ve Hydrogen'a sorar. 300 saniyeye kadar sürebilir; Bash zaman aşımını buna göre ver.

3. **Çıkış koduna göre devam et:**
   - `0`: Cevabı kullanıcıya aktar (aşağıdaki "Cevabı aktarma" bölümü).
   - `3`: `agy` kurulamadı. Büyük ihtimalle ağ izni eksik: `antigravity.google` ve `antigravity-cli-auto-updater-974169037036.us-central1.run.app` ortamın izinli adreslerinde olmalı. `get_environment` ile bak, eksikse `update_environment` ile ekle ve tekrar dene.
   - `4`: Giriş yapılmamış (bulut konteyneri her oturumda sıfırlandığı için bu normal). "Giriş" bölümüne geç, giriş bitince 2. adımı tekrarla.

## Giriş

1. Girişi arka planda başlat (`run_in_background: true`):
   ```bash
   bash SKILL_DIR/scripts/login.sh
   ```
2. Birkaç saniye bekleyip `~/.cache/hydrogen-ses/login/login.log` dosyasından `https://accounts.google.com/...` bağlantısını oku ve kullanıcıya ver. Bağlantıyı tarayıcıda açıp Google hesabıyla onaylamasını, sonra `antigravity.google/oauth-callback` sayfasındaki kodu buraya yapıştırmasını iste. Kodun tek kullanımlık olduğunu, birkaç dakikada geçersiz olduğunu ve sohbet geçmişinde kalacağını kısaca söyle.
3. Kod gelince ilet ve sonucu bekle:
   ```bash
   printf '%s\n' '<kod>' > ~/.cache/hydrogen-ses/login/in
   ```
   `login.log` içinde `Signed in as ...` ve `LOGIN_EXIT=0` görünce giriş tamamdır.

## Cevabı aktarma

- Hydrogen'ın cevabını Türkçe, kısa maddelerle özetle; neyin Hydrogen'dan geldiğini açıkça belirt ("Hydrogen şunu söyledi: ...").
- Şarkı sözlerini uzun uzun kopyalama: telifli içerik. Türünü, konusunu, nakarattan kısa bir parçayı vermek yeterli.
- Hydrogen'ın söylediklerini sen doğrulayamazsın; emin olmadığın yerde bunu belirt.
- Kullanıcı ardından aynı ses hakkında soru sorarsa `sor.sh`'i aynı dosya ve yeni soruyla tekrar çalıştır; `-c` sayesinde Hydrogen önceki konuşmayı hatırlar.
