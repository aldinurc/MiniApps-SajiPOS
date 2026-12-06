import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.kalender import kunci_hari, alasan_holiday, label_tanggal


class TestKalender(unittest.TestCase):
    def test_senin_sampai_jumat_hari_biasa(self):
        hasil = [kunci_hari(date(2026, 12, d)) for d in range(7, 12)]
        self.assertEqual(hasil, ["hari_biasa"] * 5)
        self.assertIsNone(alasan_holiday(date(2026, 12, 7)))

    def test_sabtu_dan_minggu_hari_libur(self):
        self.assertEqual(kunci_hari(date(2026, 12, 12)), "hari_libur")
        self.assertEqual(alasan_holiday(date(2026, 12, 12)), "Hari Sabtu")
        self.assertEqual(kunci_hari(date(2026, 12, 6)), "hari_libur")
        self.assertEqual(alasan_holiday(date(2026, 12, 6)), "Hari Minggu")

    def test_libur_nasional_hari_kerja_adalah_hari_libur(self):
        libur = {"2026-12-25": "Natal"}
        self.assertEqual(kunci_hari(date(2026, 12, 25), libur), "hari_libur")
        self.assertEqual(alasan_holiday(date(2026, 12, 25), libur), "Natal")
        self.assertEqual(kunci_hari(date(2026, 12, 25)), "hari_biasa")

    def test_label(self):
        self.assertEqual(label_tanggal(date(2026, 12, 5)), "Sabtu, 05 Des 2026")


if __name__ == "__main__":
    unittest.main()
