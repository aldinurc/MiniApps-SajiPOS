import os, sys, unittest
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import DasarTest, SENIN, SELASA, SABTU, MINGGU
from services import LaporanService


def suntik_riwayat(d, tanggal, per_bahan=None, per_menu=None):
    """Tambahkan ringkasan harian buatan ke file riwayat (simulasi data beberapa minggu)."""
    kunci = d.kunci_untuk(tanggal)
    d.riwayat.simpan_ringkasan(kunci, {
        "tanggal": tanggal.isoformat(), "jenis_hari": kunci, "hari": kunci.capitalize(),
        "alasan_holiday": None, "jumlah_transaksi": 1, "per_jam": {},
        "per_menu": {k: {"nama": k, "terjual": v, "pendapatan": 0} for k, v in (per_menu or {}).items()},
        "per_bahan": {k: {"nama": k, "satuan": "kg", "stok_awal": 0, "pakai": v, "restock": 0,
                          "wastage": 0, "koreksi": 0, "stok_akhir": 0}
                      for k, v in (per_bahan or {}).items()}})


class TestShift(DasarTest, unittest.TestCase):
    def test_modal_kas_keluar_masuk_dan_selisih(self):
        d = self.buka(SENIN)
        s = d.shift_svc
        s.buka_shift("Rina", 200000)
        with self.assertRaises(ValueError):
            s.buka_shift("Budi", 100000)
        self.jual(d, 1, "MKN01", 2, "TUNAI")
        self.jual(d, 2, "MNM01", 1, "QRIS")
        s.catat_kas("keluar", 15000, "beli es batu")
        s.catat_kas("masuk", 5000, "titip uang")
        r = s.ringkasan_berjalan()
        self.assertEqual((r["penjualan_tunai"], r["uang_seharusnya"]), (57500, 200000 + 57500 - 15000 + 5000))
        rekap = s.tutup_shift(240000)
        self.assertEqual(rekap["uang_seharusnya"], 247500)
        self.assertEqual(rekap["selisih"], -7500)
        self.assertIsNone(s.shift_aktif())
        with self.assertRaises(ValueError):
            s.catat_kas("masuk", 1000)
        tersimpan = self.baca("shift_kasir.json")["shift"][0]
        self.assertEqual((tersimpan["uang_fisik"], tersimpan["penjualan_tunai"]), (240000, 57500))

    def test_validasi_shift(self):
        d = self.buka(SENIN)
        for modal in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                d.shift_svc.buka_shift("Rina", modal)
        with self.assertRaises(ValueError):
            d.shift_svc.buka_shift(" ", 1000)
        with self.assertRaises(ValueError):
            d.shift_svc.tutup_shift(1000)
        d.shift_svc.buka_shift("Rina", 1000)
        with self.assertRaises(ValueError):
            d.shift_svc.catat_kas("keluar", 0)


class TestPrediktor(DasarTest, unittest.TestCase):
    def test_prediksi_hari_sejenis_plus_safety_stock_20_persen(self):
        d = self.buka(SENIN)
        for n, pakai in enumerate((10, 12, 8)):
            suntik_riwayat(d, date(2026, 11, 21) - timedelta(days=7 * n), {"BHN02": pakai})
        p = {x["kode"]: x for x in d.predictor.prediksi_semua(SABTU)}["BHN02"]
        self.assertEqual((p["jenis_hari"], p["basis"], p["rata_pakai"], p["prediksi"]),
                         ("hari_libur", "jenis hari", 10.0, 12.0))
        self.assertEqual(p["saran_beli"], 2.0)

    def test_tanpa_riwayat_jenis_hari_pakai_rata_rata_x_pengali(self):
        d = self.buka(SENIN)
        suntik_riwayat(d, date(2026, 12, 1), {"BHN02": 5})
        suntik_riwayat(d, date(2026, 12, 2), {"BHN02": 5})
        sabtu = {x["kode"]: x for x in d.predictor.prediksi_semua(SABTU)}["BHN02"]
        self.assertEqual((sabtu["basis"], sabtu["prediksi"]), ("semua hari", round(5 * 1.4 * 1.2, 2)))
        libur = {x["kode"]: x for x in d.predictor.prediksi_semua(MINGGU)}["BHN02"]
        self.assertEqual(libur["prediksi"], round(5 * 1.4 * 1.2, 2))
        biasa = {x["kode"]: x for x in d.predictor.prediksi_semua(SELASA)}["BHN02"]
        self.assertEqual((biasa["jenis_hari"], biasa["basis"], biasa["prediksi"]),
                         ("hari_biasa", "jenis hari", 6.0))

    def test_tanpa_riwayat_tidak_ada_alert(self):
        d = self.buka(SENIN)
        self.assertEqual(d.predictor.evaluasi_malam(), [])

    def test_stok_kritis_buat_po_notifikasi_dan_persetujuan_owner(self):
        d = self.buka(SENIN)
        suntik_riwayat(d, date(2026, 11, 28), {"BHN02": 11, "BHN09": 0.5})
        suntik_riwayat(d, date(2026, 11, 21), {"BHN02": 11, "BHN09": 0.5})
        d2 = self.buka(date(2026, 12, 11))
        pos = d2.evaluasi_malam()
        self.assertEqual(len(pos), 1)
        po = pos[0]
        self.assertEqual((po.supplier.id, po.item), ("SUP01", {"BHN02": 3.2}))
        self.assertEqual(len(self.notifier.terkirim), 2)
        laporan, alert = self.notifier.terkirim[0], self.notifier.terkirim[1]
        self.assertIn("LAPORAN TUTUP TOKO", laporan["teks"])
        self.assertIn("Daging ayam", alert["teks"])
        self.assertEqual(alert["tombol"], [f"Pesan ke Supplier: {po.id}"])
        self.assertEqual(d2.predictor.daftar_po()[0].status, "draft")
        self.assertTrue(d2.predictor.setujui_po(po.id))
        kirim = self.notifier.terkirim[-1]
        self.assertEqual(kirim["telepon"], "081200000001")
        self.assertIn("Daging ayam (kg): 3.2", kirim["teks"])
        self.assertEqual(self.baca("purchase_order.json")["purchase_order"][0]["status"], "terkirim")
        with self.assertRaises(ValueError):
            d2.predictor.setujui_po(po.id)
        with self.assertRaises(KeyError):
            d2.predictor.setujui_po("PO-TIDAKADA")

    def test_evaluasi_ulang_mengganti_draft_bukan_menggandakan(self):
        d = self.buka(date(2026, 12, 11))
        suntik_riwayat(d, date(2026, 11, 28), {"BHN02": 20})
        d.predictor.evaluasi_malam()
        d.predictor.evaluasi_malam()
        self.assertEqual(len(self.baca("purchase_order.json")["purchase_order"]), 1)

    def test_stok_aman_hanya_laporan(self):
        d = self.buka(date(2026, 12, 11))
        suntik_riwayat(d, date(2026, 11, 28), {"BHN02": 1})
        d.evaluasi_malam()
        self.assertEqual(len(self.notifier.terkirim), 1)
        self.assertEqual(self.notifier.terkirim[0]["tombol"], [])


class TestLaporan(DasarTest, unittest.TestCase):
    def test_food_cost_dan_omzet(self):
        d = self.buka(SENIN)
        self.jual(d, 1, "MKN01", 4)
        self.assertEqual(d.laporan_svc.get_omzet_harian(SENIN), 100000)
        fc = d.laporan_svc.get_ringkasan_food_cost(SENIN)
        self.assertEqual((fc["hpp"], fc["laba_kotor"], fc["food_cost_persen"]), (22480, 77520, 22.5))
        self.assertEqual(d.laporan_svc.get_omzet_harian(SELASA), 0)

    def test_menu_engineering_matrix(self):
        d = self.buka(SENIN)
        suntik_riwayat(d, date(2026, 12, 1), per_menu={"MKN01": 30, "MKN02": 30, "MKN03": 1,
                                                       "MNM01": 1, "MNM02": 40})
        m = {x["kode"]: x for x in d.laporan_svc.get_menu_engineering_matrix()}
        self.assertEqual(m["MNM02"]["kategori"], "Plowhorse")
        self.assertEqual(m["MKN01"]["kategori"], "Star")
        self.assertEqual(m["MNM01"]["kategori"], "Dog")
        self.assertTrue({x["kategori"] for x in m.values()} <= {"Star", "Plowhorse", "Puzzle", "Dog"})

    def test_teks_tutup_toko(self):
        d = self.buka(SENIN)
        self.jual(d, 1, "MKN01", 2)
        teks = LaporanService.teks_tutup_toko(d.laporan_hari_ini())
        self.assertIn("Omzet     : Rp50.000", teks)
        self.assertIn("Nasi Goreng (2)", teks)


if __name__ == "__main__":
    unittest.main()
