#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ui.py testleri — genişlik, kırpma, layout eşikleri."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ui


class GenislikTesti(unittest.TestCase):
    def test_ascii(self):
        self.assertEqual(ui.display_width("abc"), 3)

    def test_emoji_cift_hucre(self):
        # 🗄 ve 💣 geniş karakter — 2 hücre
        self.assertEqual(ui.display_width("🗄"), 2)
        self.assertEqual(ui.display_width("💣💣"), 4)

    def test_ansi_sayilmaz(self):
        self.assertEqual(ui.display_width("\x1b[1;31mabc\x1b[0m"), 3)

    def test_bos(self):
        self.assertEqual(ui.display_width(""), 0)


class KirpmaTesti(unittest.TestCase):
    def test_kisa_degismez(self):
        self.assertEqual(ui.truncate("abc", 10), "abc")

    def test_uzun_kirpilir(self):
        s = ui.truncate("a" * 50, 10)
        self.assertLessEqual(ui.display_width(s), 10)
        self.assertTrue(s.endswith("…"))

    def test_emoji_sinir(self):
        s = ui.truncate("🗄🗄🗄🗄🗄", 5)
        self.assertLessEqual(ui.display_width(s), 5)


class DoldurmaTesti(unittest.TestCase):
    def test_sol(self):
        self.assertEqual(ui.pad("ab", 5), "ab   ")

    def test_sag(self):
        self.assertEqual(ui.pad("ab", 5, ">"), "   ab")

    def test_orta(self):
        self.assertEqual(ui.display_width(ui.pad("ab", 6, "^")), 6)


class LayoutTesti(unittest.TestCase):
    """Resize matrisi: 50 → 200 kolon."""

    def test_esikler(self):
        for kolon in range(50, 201, 5):
            k, hucre = ui.layout_plan(19, kolon)
            self.assertGreaterEqual(k, 1)
            self.assertLessEqual(k, 4)
            self.assertGreaterEqual(hucre, 12)
            # Kutu genişliği terminali aşmamalı
            self.assertLessEqual(k * hucre + 6, kolon + 12)

    def test_genis_terminal_dort_kolon(self):
        self.assertEqual(ui.layout_plan(19, 140)[0], 4)

    def test_dar_terminal_tek_kolon(self):
        self.assertEqual(ui.layout_plan(19, 40)[0], 1)

    def test_hucre_okunur_kalir(self):
        """Hücre genişliği hiçbir zaman MIN_HUCRE altına inmez."""
        for kolon in range(40, 201, 5):
            _, hucre = ui.layout_plan(19, kolon)
            self.assertGreaterEqual(hucre, ui.MIN_HUCRE)


class ImlecTesti(unittest.TestCase):
    def test_goto(self):
        self.assertEqual(ui.goto(5), "\x1b[5;1H")
        self.assertEqual(ui.goto(5, 3), "\x1b[5;3H")

    def test_clear_line(self):
        self.assertEqual(ui.clear_line(), "\x1b[2K")


if __name__ == "__main__":
    unittest.main()
