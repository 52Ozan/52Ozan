#!/usr/bin/env bash
# GPT Astra 6.3'e (OpenAI API) soru gönderir, cevabı yazdırır.
# Kullanım: sor.sh [-c] "<soru>"
#   -c : önceki konuşmanın devamı (son cevabın kimliğiyle)
# Anahtar ortamın network secret'ı olarak kayıtlı; proxy Authorization başlığına koyar.
# Çıkış kodları: 0 tamam, 2 kullanım hatası, 5 kredi bitti, 6 anahtar geçersiz, 7 diğer API hatası
set -euo pipefail

MODEL="${ASTRA_MODEL:-gpt-6.3-astra}"
STATE_DIR="$HOME/.cache/astra-sor"
mkdir -p "$STATE_DIR"

devam=0
if [ "${1:-}" = "-c" ]; then devam=1; shift; fi
soru="${1:-}"
[ -n "$soru" ] || { echo "Kullanım: sor.sh [-c] \"<soru>\"" >&2; exit 2; }

onceki=""
if [ "$devam" = 1 ] && [ -f "$STATE_DIR/last_id" ]; then onceki="$(cat "$STATE_DIR/last_id")"; fi

istek="$(python3 -c '
import json, sys
body = {"model": sys.argv[1], "input": sys.argv[2]}
if sys.argv[3]: body["previous_response_id"] = sys.argv[3]
print(json.dumps(body))
' "$MODEL" "$soru" "$onceki")"

cevap="$(curl -sS --max-time 300 https://api.openai.com/v1/responses \
  -H "Authorization: Bearer proxy-injected" \
  -H "Content-Type: application/json" \
  --data-binary "$istek")"

printf '%s' "$cevap" | python3 -c '
import json, sys
d = json.load(sys.stdin)
err = d.get("error")
if err:
    print("HATA:", err.get("code"), "-", err.get("message"), file=sys.stderr)
    code = err.get("code") or ""
    if code in ("credit_balance_exhausted", "insufficient_quota") or err.get("type") == "insufficient_quota":
        sys.exit(5)
    if code == "invalid_api_key":
        sys.exit(6)
    sys.exit(7)
open(sys.argv[1], "w").write(d.get("id", ""))
parcalar = [c["text"] for o in d.get("output", []) for c in (o.get("content") or []) if c.get("type") == "output_text"]
print("\n".join(parcalar) if parcalar else "(boş cevap, durum: %s)" % d.get("status"))
' "$STATE_DIR/last_id"
