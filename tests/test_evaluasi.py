import os, sys, unittest
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import DasarTest


class TestEvaluasi(DasarTest, unittest.TestCase):
    def test_prediksi_menu_rata_rata_hari_sejenis_plus_20_persen(self):
        senin = date(2026, 11, 16)
        for n, jml in enumerate((10, 12, 8)):
            self.jual(self.buka(date(2026, 11, 16 + 7 * n)), 1, "MKN01", jml)
        d = self.buka(date(2026, 12, 6))
        pred = {p["kode"]: p for p in d.evaluasi.prediksi_menu(date(2026, 12, 7))}
        nasi = pred["MKN01"]
        self.assertEqual((nasi["jenis_hari"], nasi["basis"], nasi["jumlah_data"]), ("hari_biasa", "jenis hari", 3))
        self.assertEqual((nasi["rata_terjual"], nasi["prediksi"]), (10.0, 12))
        self.assertEqual(nasi["saran_tambah"], max(0, 12 - nasi["stok"]))
        self.assertEqual(pred["MKN02"]["prediksi"], 0)

    def test_hari_ini_tidak_dihitung_dan_fallback_pengali(self):
        self.jual(self.buka(date(2026, 12, 8)), 1, "MKN01", 6)
        d = self.buka(date(2026, 12, 9))
        self.jual(d, 1, "MKN01", 50)
        kamis = {p["kode"]: p for p in d.evaluasi.prediksi_menu(date(2026, 12, 10))}["MKN01"]
        self.assertEqual((kamis["basis"], kamis["prediksi"]), ("jenis hari", 8))
        sabtu = {p["kode"]: p for p in d.evaluasi.prediksi_menu(date(2026, 12, 12))}["MKN01"]
        self.assertEqual((sabtu["basis"], sabtu["prediksi"]), ("semua hari", 11))

    def test_tanpa_riwayat(self):
        d = self.buka(date(2026, 12, 7))
        pred = d.evaluasi.prediksi_menu(date(2026, 12, 8))
        self.assertTrue(all(p["prediksi"] == 0 for p in pred))
        self.assertTrue(all(b["prediksi"] == 0 for b in d.evaluasi.prediksi_bahan(date(2026, 12, 8))))

    def test_rata_rata_per_jenis_hari_dari_laporan(self):
        self.jual(self.buka(date(2026, 12, 7)), 1, "MKN01", 4)
        d14 = self.buka(date(2026, 12, 14))
        self.jual(d14, 1, "MKN01", 2)
        self.jual(d14, 2, "MNM01", 5)
        d = self.buka(date(2026, 12, 15))
        rata = d.evaluasi.rata_rata_per_jenis_hari()
        self.assertEqual(rata["hari_biasa"]["jumlah_hari"], 2)
        self.assertEqual(rata["hari_biasa"]["rata_transaksi"], 1.5)
        self.assertEqual(rata["hari_biasa"]["rata_omzet"], (4 * 25000 + 2 * 25000 + 5 * 6000) / 2)
        self.assertGreater(rata["hari_biasa"]["rata_laba"], 0)
        self.assertEqual(rata["hari_libur"]["jumlah_hari"], 0)
        top = d.evaluasi.menu_terlaris("hari_biasa")
        self.assertEqual([t["kode"] for t in top[:2]], ["MKN01", "MNM01"])
        self.assertEqual([r["tanggal"] for r in d.evaluasi.daftar_riwayat("hari_biasa")][1:],
                         ["2026-12-14", "2026-12-07"])
        self.assertEqual(d.evaluasi.daftar_riwayat("hari_libur"), [])
        self.assertEqual(d.evaluasi.daftar_riwayat("hari_biasa")[1]["hari"], "Senin")


if __name__ == "__main__":
    unittest.main()
