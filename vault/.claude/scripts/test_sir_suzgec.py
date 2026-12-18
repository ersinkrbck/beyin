#!/usr/bin/env python3
"""_sir_suzgec.py birim testleri (sentetik değerler; hiçbiri gerçek anahtar değil). Çalıştır: python3 test_sir_suzgec.py"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _sir_suzgec import maskele  # noqa: E402

SAHTE_AIZA = "AIza" + "Sy" + "A" * 33
SAHTE_GH = "ghp_" + "a1B2" * 9
SAHTE_SK = "sk-proj-" + "Ab3" * 10
SAHTE_ANT = "sk-ant-api03-" + "x9Y" * 10


class Pozitif(unittest.TestCase):
    def assertMaske(self, metin: str, tur: str, n: int = 1) -> str:
        yeni, sayi = maskele(metin)
        self.assertEqual(sayi, n, yeni)
        self.assertIn(f"[REDACTED:{tur}]", yeni)
        return yeni

    def test_google(self):
        self.assertNotIn(SAHTE_AIZA, self.assertMaske(f"key: {SAHTE_AIZA} burada", "google-api"))

    def test_github(self):
        self.assertMaske(f"push {SAHTE_GH}", "github")

    def test_openai_ve_anthropic(self):
        self.assertMaske(f"x {SAHTE_SK} y", "openai")
        self.assertMaske(f"x {SAHTE_ANT} y", "anthropic")

    def test_ozel_anahtar_blogu_tam(self):
        blok = "-----BEGIN PRIVATE KEY-----\nMIIEvAIBADANBgkqhkiG9w0BAQEFAASC\nabc\n-----END PRIVATE KEY-----"
        yeni = self.assertMaske(f"önce\n{blok}\nsonra", "private-key")
        self.assertNotIn("MIIE", yeni)
        self.assertTrue(yeni.startswith("önce\n") and yeni.endswith("\nsonra"))

    def test_ozel_anahtar_json_kacisli(self):
        metin = '"private_key": "-----BEGIN RSA PRIVATE KEY-----\\nMIIEvAIBADAN\\nQQ==\\n-----END RSA PRIVATE KEY-----\\n",'
        self.assertNotIn("MIIE", self.assertMaske(metin, "private-key"))

    def test_ozel_anahtar_kesik(self):
        self.assertNotIn("MIIE", self.assertMaske('"-----BEGIN PRIVATE KEY-----\\nMIIEvAIBADANBgkq', "private-key"))

    def test_etiketli(self):
        yeni = self.assertMaske("Şifre: Gizli.Deger.123", "etiketli")
        self.assertTrue(yeni.startswith("Şifre: [REDACTED"))
        self.assertMaske("api_key = 'q8Zr2LmN0pX'", "etiketli")
        self.assertMaske("parolası: hunter2hunter2", "etiketli")

    def test_atama(self):
        self.assertMaske("export OPENAI_API_KEY=abcd1234efgh5678", "atama")
        self.assertMaske('DB_PASSWORD="s3cr3t-pass"', "atama")

    def test_url_parola(self):
        yeni = self.assertMaske("postgres://kullanici:CokGizli99@localhost:5432/db", "url-parola")
        self.assertIn("kullanici:", yeni)
        self.assertIn("@localhost", yeni)

    def test_jwt(self):
        self.assertMaske("Bearer eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0.SflKxwRJSMeKKF2QT4", "jwt")


class Negatif(unittest.TestCase):
    def assertTemiz(self, metin: str) -> None:
        yeni, sayi = maskele(metin)
        self.assertEqual((yeni, sayi), (metin, 0))

    def test_disk_temizligi(self):
        self.assertTemiz("knowledge/concepts/kok-disk-temizligi-ve-yedek-arsiv-plani.md")

    def test_ortam_adi(self):
        self.assertTemiz("GITHUB_TOKEN ortamdan okunur; token: GITHUB_TOKEN")
        self.assertTemiz("API_KEY=$OPENAI_API_KEY")
        self.assertTemiz("password: <parolan>")
        self.assertTemiz('secret = process.env.SECRET_VALUE')

    def test_gunluk_metin(self):
        self.assertTemiz("Şifre: değiştirilmedi.")
        self.assertTemiz("user@host's password: \nreceived incremental file list")
        self.assertTemiz("token sayısı 200000, input_tokens=12345678 oldu")
        self.assertTemiz("sk-learn pipeline ve sklearn-tutorial-notes")
        self.assertTemiz("https://example.com/a:b@c değil, yol")

    def test_zaten_maskeli(self):
        self.assertTemiz("api_key: [REDACTED:etiketli]")


if __name__ == "__main__":
    unittest.main(verbosity=1)
