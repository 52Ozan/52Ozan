#!/usr/bin/env bash
# Bir ses dosyasını Antigravity CLI (agy) üzerinden Gemini 4 Hydrogen'a gönderir
# ve cevabı yazdırır.
# Kullanım: sor.sh <ses-dosyası> [soru]
# Çıkış kodları: 0 tamam, 2 dosya yok, 3 agy kurulamadı, 4 giriş yapılmamış
set -uo pipefail

SES="${1:-}"
SORU="${2:-Bu klasördeki SESDOSYASI ses dosyasını dinle ve içeriğini Türkçe anlat: ne tür bir ses, kim/ne söylüyor, ne anlatılıyor? Şarkıysa türünü, konusunu ve nakaratını kısaca söyle.}"
MODEL="${HYDROGEN_MODEL:-gemini-4-hydrogen-low}"
WORK="${HYDROGEN_WORKDIR:-$HOME/.cache/hydrogen-ses}"

if [ -z "$SES" ] || [ ! -f "$SES" ]; then
  echo "HATA: ses dosyası bulunamadı: $SES" >&2; exit 2
fi

export PATH="$HOME/.local/bin:$PATH"

# 1) agy yoksa resmi kurulum betiğiyle kur
if ! command -v agy >/dev/null 2>&1; then
  echo "agy kurulu değil, kuruluyor..." >&2
  if ! curl -fsSL https://antigravity.google/cli/install.sh | bash >&2; then
    echo "HATA: agy kurulamadı (ağ izinleri: antigravity.google ve antigravity-cli-auto-updater-974169037036.us-central1.run.app gerekli)" >&2
    exit 3
  fi
fi

# 2) Giriş yapılmış mı?
if ! timeout 60 agy models 2>/dev/null | grep -q hydrogen; then
  echo "GIRIS_GEREKLI: agy'ye giriş yapılmamış. login.sh ile girişi başlat." >&2
  exit 4
fi

# 3) Dosyayı çalışma klasörüne basit bir adla kopyala (agy yalnızca çalıştığı klasörü görür)
mkdir -p "$WORK"
uzanti="${SES##*.}"
ad="ses_$(date +%s).${uzanti}"
cp "$SES" "$WORK/$ad"

# 4) Hydrogen'a sor (-c: aynı konuşmanın devamı)
cd "$WORK"
timeout 300 agy -c -p "${SORU//SESDOSYASI/$ad}" --model "$MODEL" 2>&1 \
  | grep -v '^\[agent-proxy\]\|^- lh3\|^If a host\|^Use the Read'
