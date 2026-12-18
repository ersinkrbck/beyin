#!/bin/sh
# Ollama servisi kalkınca embedding modelini belleğe al (systemd ExecStartPost).
# Soğuk yükleme 5,3 s ölçüldü (2026-09-14); recall hook'u 4 s bekler, o yüzden önden ısıt.
MODEL="${BEYIN_EMBED_MODEL:-nomic-embed-text}"
for _ in $(seq 1 30); do
  curl -sf -m 2 http://127.0.0.1:11434/api/tags >/dev/null && break
  sleep 1
done
curl -sf -m 120 http://127.0.0.1:11434/api/embed \
  -H 'Content-Type: application/json' \
  -d "{\"model\":\"$MODEL\",\"input\":\"isinma\"}" >/dev/null || exit 0
