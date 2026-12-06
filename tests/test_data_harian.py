import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import DasarTest, SENIN, SELASA, MINGGU
from datetime import date
from models import Pesanan
from services import PenyimpananError


class TestDataHarian(DasarTest, unittest.TestCase):
    def test_membuat_semua_file_awal(self):
        self.buka(SENIN)
        ada = set(os.listdir(self.folder))
        wajib = {"menu.json", "bahan.json", "supplier.json", "meja.json", "laporan.json",
                 "log_stok.json", "purchase_order.json", "shift_kasir.json", "hari_ini.json",
                 "hari_biasa.json", "hari_libur.json"}
        self.assertTrue(wajib <= ada)
        for lama in ("senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "holiday"):
            self.assertNotIn(f"{lama}.json", ada)
        self.assertNotIn("libur_nasional.json", ada)
        self.assertEqual(len(self.baca("meja.json")["meja"]), 50)

    def test_holiday_dan_libur_nasional_satu_file(self):
        isi = self.baca("hari_libur.json")
        self.assertEqual(isi["jenis_hari"], "hari_libur")
        self.assertGreater(len(isi["daftar"]), 20)
        natal = self.buka(date(2026, 12, 25))
        self.assertEqual((natal.kunci, natal.nama_file), ("hari_libur", "hari_libur.json"))
        self.assertEqual(natal.alasan_holiday, "Kelahiran Yesus Kristus (Natal)")
        self.assertEqual(self.buka(MINGGU).nama_file, "hari_libur.json")
        self.assertEqual(self.buka(SENIN).nama_file, "hari_biasa.json")
        self.assertGreater(len(self.baca("hari_libur.json")["daftar"]), 20)
        self.assertEqual(self.baca("hari_libur.json")["riwayat"][0]["tanggal"], "2026-12-13")

    def test_migrasi_file_per_hari_lama_ke_dua_file(self):
        def tulis(nama, isi):
            with open(os.path.join(self.folder, nama), "w", encoding="utf-8") as f:
                json.dump(isi, f)
        def rw(tgl, kunci):
            return {"tanggal": tgl, "jenis_hari": kunci, "hari": kunci.capitalize(), "per_menu": {},
                    "per_bahan": {}, "jumlah_transaksi": 0, "per_jam": {}, "alasan_holiday": None}
        tulis("senin.json", {"jenis_hari": "senin", "hari": "Senin", "riwayat": [rw("2026-11-30", "senin")]})
        tulis("jumat.json", {"jenis_hari": "jumat", "hari": "Jumat", "riwayat": [rw("2026-12-04", "jumat")]})
        tulis("sabtu.json", {"jenis_hari": "sabtu", "hari": "Sabtu", "riwayat": [rw("2026-12-05", "sabtu")]})
        libur = self.baca("hari_libur.json")
        libur.update({"jenis_hari": "holiday", "hari": "Holiday", "riwayat": [rw("2026-12-06", "holiday")]})
        tulis("hari_libur.json", libur)
        tulis("laporan.json", {"laporan": [{"tanggal": "2026-12-05", "jenis_hari": "sabtu"},
                                           {"tanggal": "2026-12-04", "jenis_hari": "jumat"}]})
        self.buka(SENIN)
        ada = set(os.listdir(self.folder))
        for lama in ("senin", "jumat", "sabtu"):
            self.assertNotIn(f"{lama}.json", ada)
        biasa, libur = self.baca("hari_biasa.json"), self.baca("hari_libur.json")
        self.assertEqual([r["tanggal"] for r in biasa["riwayat"]],
                         ["2026-11-30", "2026-12-04", "2026-12-07"])
        self.assertEqual([r["tanggal"] for r in libur["riwayat"]], ["2026-12-05", "2026-12-06"])
        self.assertEqual((libur["jenis_hari"], len(libur["daftar"]) > 20), ("hari_libur", True))
        self.assertEqual({r["jenis_hari"] for r in libur["riwayat"]}, {"hari_libur"})
        self.assertEqual([r["hari"] for r in libur["riwayat"]], ["Sabtu", "Minggu"])
        self.assertEqual({r["tanggal"]: r["jenis_hari"] for r in self.baca("laporan.json")["laporan"]
                          if r["tanggal"] < "2026-12-07"},
                         {"2026-12-05": "hari_libur", "2026-12-04": "hari_biasa"})

    def test_data_tersimpan_dan_dimuat_ulang(self):
        d = self.buka(SENIN)
        p = d.kasir.tambah_ke_meja(5, "MKN01", 2, "tanpa pedas")
        trx = d.bayar_svc.bayar(p.id, "tunai", 100000)
        d.kasir.tambah_ke_meja(6, "MNM01", 3)
        d2 = self.buka(SENIN)
        self.assertEqual(d2.pesanan_svc.cari_menu("MKN01").stok, 18)
        self.assertEqual(d2.pesanan_svc.cari_menu("MNM01").stok, 47)
        self.assertAlmostEqual(d2.bahan_svc.cari("BHN01").stok, 19.76)
        self.assertEqual(d2.kasir.pesanan_aktif(6).total, 18000)
        self.assertEqual(d2.meja_svc.get(5).status, "Dimasak")
        self.assertEqual(d2.meja_svc.get(6).status, "Belum Bayar")
        riwayat = d2.bayar_svc.riwayat(SENIN)
        self.assertEqual((len(riwayat), riwayat[0].total, riwayat[0].service),
                         (1, trx.total, trx.service))
        self.assertIn("catatan: tanpa pedas", riwayat[0].struk())

    def test_stok_porsi_dan_bahan_berlanjut_ke_hari_berikutnya(self):
        d = self.buka(SENIN)
        self.jual(d, 5, "MKN01", 7)
        selasa = self.buka(SELASA)
        self.assertEqual(selasa.pesanan_svc.cari_menu("MKN01").stok, 20)
        self.assertAlmostEqual(selasa.bahan_svc.cari("BHN01").stok, 20 - 0.12 * 7)
        selasa.menu_svc.tambah_stok("MKN01", 10)
        self.assertEqual(self.buka(SELASA).pesanan_svc.cari_menu("MKN01").stok, 30)

    def test_pesanan_baru_sisa_hari_lalu_dibatalkan_meja_dikosongkan(self):
        d = self.buka(SENIN)
        d.kasir.tambah_ke_meja(5, "MKN01", 2)
        selasa = self.buka(SELASA)
        self.assertEqual(selasa.pesanan_svc.cari_menu("MKN01").stok, 20)
        self.assertEqual(selasa.kasir.meja_terisi(), {})
        self.assertEqual(selasa.meja_svc.get(5).status, "Kosong")
        arsip = self.baca("arsip", "2026-12-07.json")
        self.assertEqual(arsip["pesanan"][0]["status"], Pesanan.STATUS_BATAL)
        self.assertEqual(self.baca("laporan.json")["laporan"][0]["jumlah_pesanan_batal"], 1)

    def test_laporan_keuangan_ke_laporan_json(self):
        d = self.buka(SENIN)
        self.jual(d, 5, "MKN01", 2, "TUNAI")
        self.jual(d, 6, "MNM01", 1, "QRIS")
        lap = self.baca("laporan.json")["laporan"]
        self.assertEqual(len(lap), 1)
        l = lap[0]
        self.assertEqual((l["tanggal"], l["jenis_hari"], l["jumlah_transaksi"]), ("2026-12-07", "hari_biasa", 2))
        self.assertEqual((l["omzet"], l["service"], l["pajak"], l["total_diterima"]),
                         (56000, 2800, 5600, 64400))
        self.assertEqual(l["hpp"], round(2 * 5620 + 0.005 * 90000 + 0.02 * 16000 + 0.1 * 3000))
        self.assertEqual(l["laba_kotor"], l["omzet"] - l["hpp"])
        self.assertEqual(l["per_metode"]["QRIS"], {"jumlah": 1, "total": 6900})
        self.assertEqual(l["menu_terlaris"][0]["kode"], "MKN01")

    def test_riwayat_hari_hanya_data_prediksi(self):
        d = self.buka(SENIN)
        self.jual(d, 5, "MKN01", 2)
        r = self.baca("hari_biasa.json")["riwayat"][0]
        self.assertNotIn("omzet", r)
        self.assertEqual(r["per_menu"]["MKN01"]["terjual"], 2)
        b = r["per_bahan"]["BHN01"]
        self.assertAlmostEqual(b["pakai"], 0.24)
        self.assertAlmostEqual(b["stok_akhir"], 19.76)
        self.assertEqual(r["jumlah_transaksi"], 1)
        self.assertEqual(len(r["per_jam"]), 1)

    def test_ringkasan_hari_lama_tersimpan_saat_hari_berganti(self):
        d = self.buka(SENIN)
        self.jual(d, 5, "MKN01", 2)
        d.bahan_svc.tambah_stok("BHN02", 5)
        self.buka(SELASA)
        r = self.baca("hari_biasa.json")["riwayat"]
        self.assertEqual([x["tanggal"] for x in r], ["2026-12-07", "2026-12-08"])
        self.assertEqual(r[0]["per_bahan"]["BHN02"]["restock"], 5)
        self.assertEqual((r[0]["hari"], r[1]["hari"]), ("Senin", "Selasa"))
        self.assertTrue(os.path.exists(os.path.join(self.folder, "arsip", "2026-12-07.json")))

    def test_menu_satu_untuk_semua_hari(self):
        d = self.buka(SENIN)
        d.menu_svc.tambah("Makanan", "MKN09", "Mie Goreng", 23000, 12,
                          [{"bahan": "BHN03", "jumlah": 1}])
        d.menu_svc.ubah("MKN01", harga=27000)
        for tgl in (SELASA, MINGGU):
            x = self.buka(tgl)
            self.assertEqual(x.pesanan_svc.cari_menu("MKN09").nama, "Mie Goreng")
            self.assertEqual(x.pesanan_svc.cari_menu("MKN01").harga, 27000)

    def test_menu_baru_tercatat_sebagai_tambahan_stok(self):
        d = self.buka(SENIN)
        d.menu_svc.tambah("Makanan", "MKN09", "Mie", 23000, 12)
        self.jual(d, 1, "MKN09", 2)
        e = d.ringkasan_hari_ini()["per_menu"]["MKN09"]
        self.assertEqual((e["stok_awal"], e["tambahan"], e["terjual"], e["stok_akhir"]), (0, 14, 2, 12))

    def test_menu_dihapus_pesanan_dan_riwayat_lama_tetap_terbaca(self):
        d = self.buka(SENIN)
        self.jual(d, 1, "MKN03", 1)
        d.menu_svc.hapus("MKN03")
        d2 = self.buka(SENIN)
        self.assertEqual(d2.bayar_svc.riwayat()[0].pesanan.items[0].nama, "Ayam Bakar")
        self.assertEqual(d2.ringkasan_hari_ini()["per_menu"]["MKN03"]["terjual"], 1)

    def test_evaluasi_malam_sekali_per_hari(self):
        d = self.buka(SENIN)
        self.assertFalse(d.sudah_evaluasi_malam())
        from datetime import datetime
        self.assertFalse(d.waktunya_evaluasi_malam(datetime(2026, 12, 7, 21, 59)))
        self.assertTrue(d.waktunya_evaluasi_malam(datetime(2026, 12, 7, 22, 0)))
        d.evaluasi_malam()
        self.assertTrue(self.buka(SENIN).sudah_evaluasi_malam())
        self.assertFalse(self.buka(SELASA).sudah_evaluasi_malam())
        self.assertEqual(self.notifier.terkirim[0]["telepon"], "0811111")
        self.assertIn("LAPORAN TUTUP TOKO", self.notifier.terkirim[0]["teks"])

    def test_file_rusak_memberi_error_jelas(self):
        self.buka(SENIN)
        with open(os.path.join(self.folder, "menu.json"), "w") as f:
            f.write("{rusak")
        with self.assertRaises(PenyimpananError):
            self.buka(SENIN)


if __name__ == "__main__":
    unittest.main()
