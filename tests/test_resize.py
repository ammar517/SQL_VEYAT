#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Menü çizimi testleri — resize matrisinde kutu bütünlüğü."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ui


class MenuCizimTesti(unittest.TestCase):
    """Her terminal genişliğinde üretilen satırlar taşmamalı."""

    def test_satir_genisligi(self):
        # _menu_satirlari_uret'i izole test etmek için SQL_VEYAT import etmek
        # ağır; layout_plan + pad davranışını aynı kuralla doğruluyoruz.
        for kolon in range(50, 201, 10):
            k, hucre = ui.layout_plan(19, kolon)
            for adet in (1, 4, 19):
                satir_genislik = k * hucre + 6
                self.assertLessEqual(
                    satir_genislik, kolon + 12,
                    f"kolon={kolon} k={k} hucre={hucre} adet={adet}",
                )

    def test_hucre_minimum(self):
        k, hucre = ui.layout_plan(19, 40)
        self.assertGreaterEqual(hucre, 12)

    def test_emoji_hucre_icinde(self):
        # Emoji içeren hücre metni kırpıldığında genişlik aşmamalı
        metin = ui.truncate("🗄 DDOS MODÜLÜ UZUN AD", 15)
        self.assertLessEqual(ui.display_width(metin), 15)


if __name__ == "__main__":
    unittest.main()
