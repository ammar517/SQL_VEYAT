#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""i18n testleri — anahtar eşitliği, eksik anahtar, kalıcılık."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import i18n


class AnahtarTesti(unittest.TestCase):
    def test_anahtar_setleri_esit(self):
        """tr ve en aynı anahtarlara sahip olmalı — kaçak anahtar olmasın."""
        tr = i18n.anahtar_seti("tr")
        en = i18n.anahtar_seti("en")
        self.assertEqual(tr - en, set(), f"en'de eksik: {sorted(tr - en)}")
        self.assertEqual(en - tr, set(), f"tr'de eksik: {sorted(en - tr)}")

    def test_anahtarlar_bos_degil(self):
        for dil in i18n.DILLER:
            for anahtar, deger in i18n._sozluk_yukle(dil).items():
                self.assertTrue(str(deger).strip(), f"{dil}:{anahtar} boş")


class CeviriTesti(unittest.TestCase):
    def tearDown(self):
        i18n.set_language("tr", kaydet=False)

    def test_ceviri(self):
        i18n.set_language("en", kaydet=False)
        self.assertEqual(i18n.t("menu.title"), "MAIN MENU")
        i18n.set_language("tr", kaydet=False)
        self.assertEqual(i18n.t("menu.title"), "ANA MENÜ")

    def test_bilinmeyen_anahtar_kendini_dondurur(self):
        self.assertEqual(i18n.t("yok.boyle.anahtar"), "yok.boyle.anahtar")

    def test_format(self):
        i18n.set_language("tr", kaydet=False)
        self.assertIn("40", i18n.t("resize.too_small", cols=40, rows=12))

    def test_eksik_kaydi(self):
        i18n.t("test.eksik.anahtar")
        self.assertIn("test.eksik.anahtar", i18n.missing_keys())


if __name__ == "__main__":
    unittest.main()
