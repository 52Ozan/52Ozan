---
name: astra-sor
description: Kullanıcı bir soruyu GPT Astra 6.3'e (OpenAI'ın gpt-6.3-astra modeline) sormak istediğinde, soruyu OpenAI API üzerinden Astra'ya gönderir ve cevabını Türkçe aktarır. Kullanıcı "Astra'ya sor", "astra ne diyor", "bunu GPT'ye sor", "Astra'ya gönder" dediğinde ya da Astra'nın görüşünü istediğinde kullan. Kullanıcı Astra'yı anmadıkça kendiliğinden kullanma.
---

# GPT Astra 6.3'e sor

Kullanıcı istediğinde soruyu OpenAI'ın `gpt-6.3-astra` modeline gönderir, cevabını aktarırsın. Kullanıcı bunu "istediğimde sor" diye açıkça istedi; Astra'ya yalnızca o isteyince başvur.

API anahtarı ortamın (52Ozan) network secret'ı olarak `api.openai.com` için kayıtlı; proxy her isteğe kendisi ekler. Anahtarı sohbette isteme, ortam değişkenine yazma.

Betik bu skill'in `scripts/` klasöründe. Aşağıda `SKILL_DIR` bu SKILL.md'nin bulunduğu klasör demek.

## Adımlar

1. **Soruyu hazırla.** Kullanıcının Astra'ya sormak istediği şeyi olduğu gibi al. Bir dosya ya da önceki bir metin hakkındaysa ilgili metni soruya ekle; Astra bu konuşmayı görmüyor.

2. **Gönder:**
   ```bash
   bash SKILL_DIR/scripts/sor.sh "<soru>"
   ```
   Aynı konu hakkında devam sorusuysa `-c` ekle; Astra önceki cevabını hatırlar:
   ```bash
   bash SKILL_DIR/scripts/sor.sh -c "<devam sorusu>"
   ```
   300 saniyeye kadar sürebilir; Bash zaman aşımını buna göre ver. Başka bir model gerekirse `ASTRA_MODEL=<model>` ile çalıştır.

3. **Çıkış koduna göre devam et:**
   - `0`: Cevabı aktar (aşağıda).
   - `5`: OpenAI hesabında kredi bitti. Kullanıcıya https://platform.openai.com/settings/organization/billing/ adresinden kredi eklemesini söyle.
   - `6`: Anahtar geçersiz. `request_credential` ile `api.openai.com` için güvenli formu yeniden aç (anahtar `sk-` ile başlar), sonra tekrar dene.
   - `7`: Başka bir API hatası; stderr'deki mesajı kullanıcıya kısaca aktar.
   - Proxy `api.openai.com`'u reddederse ortamda network secret yok demektir: `get_environment` ile bak, yoksa `request_credential` ile iste.

## Cevabı aktarma

- Cevabın Astra'dan geldiğini açıkça belirt ("Astra şunu söyledi: ...").
- Kısaysa olduğu gibi, uzunsa Türkçe kısa maddelerle aktar. Astra başka dilde cevap verdiyse Türkçeye çevir.
- Astra'nın söylediklerini sen doğrulamış sayılmazsın; yanlış ya da şüpheli bir şey görürsen bunu ayrıca belirt.
