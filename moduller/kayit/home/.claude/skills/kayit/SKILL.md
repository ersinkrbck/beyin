---
name: kayit
description: Bu oturumda kalıcı olarak neyin yazıldığını gösterir — hafıza dosyaları, CLAUDE.md'ler, CHANGELOG'lar. Kullanıcı "/kayit", "bu oturumda ne kaydettin", "neyi hafızaya yazdın" dediğinde çalışır. Salt okunur: bu beceri hiçbir şey yazmaz, düzeltmez, silmez.
---

# /kayit — bu oturumda ne kaydedildi

Amaç: kullanıcının **görmediği** bir şeyin diske yazılmamış olması. Hafıza yazımı
sessiz bir işlem; bu komut onu görünür kılar.

**Bu beceri hiçbir dosyayı değiştirmez.** Çelişki, bayatlık veya eksik görürsen
*söyle*, düzeltme. Düzeltmeyi kullanıcı kendi yapar veya ayrıca ister.

## 1. Oturum başlangıcını bul

Oturum kimliği (UUID) sistem isteminde verilen scratchpad yolunun içinde:
`/tmp/claude-*/<proje-slug>/<UUID>/scratchpad`

```bash
SID=<scratchpad yolundaki UUID>
T=$(ls $HOME/.claude/projects/*/$SID.jsonl 2>/dev/null | head -1)
BASLANGIC=$(stat -c '%w' "$T" | cut -d'.' -f1)
echo "oturum başlangıcı: $BASLANGIC"
```

`%w` boş dönerse (dosya sistemi birth time tutmuyorsa) yedek yol:
`ls -t $HOME/.claude/projects/*/*.jsonl | head -1` ile en son yazılan
transkripti al. Yedek yolu kullandıysan çıktıda **belirt** — paralel oturum varsa
yanlış dosyayı seçmiş olabilirsin.

## 2. O andan sonra değişen kalıcı dosyaları tara

Üçü de kalıcı yazıdır, üçüne de bak. **Sadece geçerli dizine değil, hepsine bak** —
oturum sırasında başka projenin dosyasına yazılmış olabilir.

```bash
find $HOME/.claude/projects/*/memory -name '*.md' -newermt "$BASLANGIC"
find $HOME -maxdepth 3 \( -name 'CLAUDE.md' -o -name 'CHANGELOG.md' \) \
     -newermt "$BASLANGIC" 2>/dev/null | sort -u
```

`-maxdepth 2` yerine 3 ve `sort -u`: `~/.claude/CLAUDE.md` iki ayrı taramada
çıkıp listede tekrarlanıyordu.

Ayrıca `~/.claude/skills/` ve `~/.claude/settings.json` değiştiyse onu da say.

## 3. BEN mi yazdım, paralel oturum mu — ayır

⚠ `-newermt` "bu zaman aralığında değişti" der, "bunu sen yazdın" demez. Kullanıcı aynı anda
**ikinci bir oturum** açmış olabilir; o oturumun yazdığı dosyalar da bu listeye düşer.

Ayırt etme yolu: **bu oturumda ne yazdığımı kendi bağlamımdan biliyorum.** Listede olup
benim yazmadığım dosya varsa onu ayrı başlığa koy:

```
BAŞKA OTURUM YAZMIŞ (bilgi için)
  ~ <proje>/<dosya>.md   19:32
```

Emin değilsem uydurma — "bu dosyanın kim tarafından yazıldığından emin değilim" de.
Bazı dosyalarda `metadata.originSessionId` var, ipucu olarak kullanılabilir ama
çoğunda yok.

## 4. Yeni mi, güncelleme mi ayır

Frontmatter'daki `modified:` alanı dosyanın **içeriğinin** en son ne zaman
güncellendiğini söyler; `mtime` dosyaya en son ne zaman dokunulduğunu.

- `modified` bu oturumdan önceyse ama `mtime` bu oturumdaysa → **güncelleme**
- ikisi de bu oturumdaysa → dosya **bu oturumda oluşturuldu ya da içeriği değişti**

## 5. Göster

Tablo, dosya başına tek satır. Dosyanın tam içeriğini dökme — `description`
alanını ya da eklenen bölümün başlığını yaz. Kullanıcı isterse tam metni ayrıca verirsin.

```
Bu oturumda yazılanlar (başlangıç: 07 Eyl 15:34)

HAFIZA
  + api-anahtarlari-dosyada        [feedback]  anahtarlar sohbete girmez, .env'e elle yazılır
  ~ git-yok-elle-yedek-aliniyor    [project]   modified alanı eklendi

CLAUDE.md
  ~ ~/.claude/CLAUDE.md            bölüm 3'e "modified alanını güncelle" kuralı

BECERİ
  + ~/.claude/skills/kayit/
```

`+` yeni · `~` güncellendi

## 6. Hiçbir şey yazılmadıysa

Tek satır: **"Bu oturumda kalıcı hiçbir şey yazılmadı."** Uzatma, özür dileme,
"ama şunu yazabilirdim" diye liste sunma. Kullanıcı sorarsa söylersin.

## 7. Fark ettiğin sorunları en sona ekle

Tararken çelişki, bayat bilgi veya `modified` alanı eksik dosya görürsen kısa bir
**"göze çarpanlar"** başlığı altında yaz. Yine düzeltme — kullanıcı kendi halleder.
