---
title: Rüya turu — haftalık hafıza bakımı
created: {{TODAY}}
modified: {{TODAY}}
type: tool
status: active
tags: [hafıza, bakım, cron]
---
# Rüya turu

Oturum içinde yazılan hafıza iki şeyi göremez: oturumlar arasında tekrar eden düzeltmeyi ve bayatlayan kuralı.
`ruya.py` haftada bir son 7 günün transkriptlerini ve hafıza dosyalarını birlikte okur, kanıtlı öneri yazar.
**Hiçbir şeyi uygulamaz.** Rapor: `🔮 850-Companion/Ruya/YYYY-MM-DD.md`, `status: bekliyor`.

## Raporda ne var

| Bölüm | Kaynak |
|---|---|
| Thread yoklaması | 30+ gündür durumu yazılmamış ve projesinde oturum açılmamış konular (⏸️ için 90+). Model kullanılmaz |
| Zamanlanmış işler | crontab: süresi geçmiş (`# SON: YYYY-MM-DD`), tek seferlik, 30+ gündür `# DURDURULDU YYYY-MM-DD`, komutu olmayan, logu hata veren ya da susan satırlar. Model kullanılmaz |
| Öneriler | en az iki oturumda görülen düzeltme, tercih ya da araç hatası; birebir alıntıyla |
| Yazılı ama uyulmayan | kural var, oturumlarda çiğnenmiş |
| Bayatlık | hafıza dosyalarında diskte olmayan yollar |

Vault'ta açılan oturum bekleyen raporu tek satırla söyler. "rüya raporunu işle" dediğinde öneriler tek tek
doğrulanıp onayına sunulur (`Kurallar.md`).

## Kurulum

`crontab -e` ile (Pazar 05:00, makine o saatte açık olmalı):

```
0 5 * * 0 {{PYTHON3}} "{{VAULT_PATH}}/.claude/scripts/ruya.py" >> "{{VAULT_PATH}}/.claude/scripts/.state/ruya.log" 2>&1
```

Önce dene, model çağırmaz: `python3 "{{VAULT_PATH}}/.claude/scripts/ruya.py" --kuru`.

## Ayarlar (ortam değişkeni, cron satırının başına yazılabilir)

- `BEYIN_RUYA_MODEL`: varsayılan `sonnet`.
- `BEYIN_CLAUDE`: `claude` yolu; boşsa PATH, sonra bilinen kurulum yerleri aranır.
- `BEYIN_PROJE_KOKLERI`: birden çok Claude hesabı kullanıyorsan ek `projects` dizinleri, virgülle.

## Gizlilik

Transkript yalnız Claude'a gider, `BEYIN_MODEL_RUNNER` başka olsa bile. Rapor yazılmadan önce sır süzgecinden geçer.
`BEYIN_GIZLI_DIZINLER`'deki oturumlar da rapora girer: özetleri zaten vault'ta.
