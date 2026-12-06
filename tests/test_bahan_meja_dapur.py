import os, sys, unittest
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import DasarTest, SENIN
from models import Pesanan
from services import DapurService


class TestAutoDeduct(DasarTest, unittest.TestCase):
    def test_stok_bahan_terpotong_saat_lunas_saja(self):
        d = self.buka(SENIN)
        p = d.kasir.tambah_ke_meja(1, "MKN01", 2)
        self.assertAlmostEqual(d.bahan_svc.cari("BHN01").stok, 20)
        d.bayar_svc.bayar(p.id, "tunai", 100000)
        b = {x.kode: x.stok for x in d.bahan_svc.daftar()}
        self.assertAlmostEqual(b["BHN01"], 20 - 0.24)
        self.assertAlmostEqual(b["BHN03"], 118)
        self.assertAlmostEqual(b["BHN04"], 8 - 0.04)

    def test_stok_bahan_tidak_negatif_dan_dicatat(self):
        d = self.buka(SENIN)
        d.bahan_svc.stok_opname("BHN03", 1)
        self.jual(d, 1, "MKN01", 2)
        self.assertEqual(d.bahan_svc.cari("BHN03").stok, 0)

    def test_restock_wastage_opname_masuk_log(self):
        d = self.buka(SENIN)
        d.bahan_svc.tambah_stok("BHN02", 5, "belanja pagi")
        d.bahan_svc.catat_wastage("BHN02", 1.5, "busuk")
        selisih = d.bahan_svc.stok_opname("BHN02", 12)
        self.assertAlmostEqual(selisih, 12 - 13.5)
        log = self.baca("log_stok.json")["log"]
        self.assertEqual([l["jenis"] for l in log], ["restock", "wastage", "opname"])
        e = d.ringkasan_hari_ini()["per_bahan"]["BHN02"]
        self.assertEqual((e["stok_awal"], e["restock"], e["wastage"], e["stok_akhir"]), (10, 5, 1.5, 12))
        for salah in (0, -1):
            with self.assertRaises(ValueError):
                d.bahan_svc.tambah_stok("BHN02", salah)
        with self.assertRaises(KeyError):
            d.bahan_svc.tambah_stok("XXX99", 1)

    def test_bahan_baru(self):
        d = self.buka(SENIN)
        b = d.bahan_svc.tambah_bahan("bhn20", "Susu", "liter", 10, 18000, "SUP02")
        self.assertEqual((b.kode, b.supplier.nama), ("BHN20", "CV Minuman Nusantara"))
        with self.assertRaises(ValueError):
            d.bahan_svc.tambah_bahan("BHN20", "Dobel", "kg", 1, 1000)
        with self.assertRaises(ValueError):
            d.bahan_svc.tambah_bahan("BHN21", "X", "kg", 1, 1000, "SUP99")


class TestMeja(DasarTest, unittest.TestCase):
    def test_alur_status_meja(self):
        d = self.buka(SENIN)
        self.assertEqual(d.meja_svc.get(4).status, "Kosong")
        p = d.kasir.tambah_ke_meja(4, "MNM01", 1)
        self.assertEqual(d.meja_svc.get(4).status, "Belum Bayar")
        with self.assertRaises(ValueError):
            d.kasir.kosongkan_meja(4)
        d.bayar_svc.bayar(p.id, "tunai", 50000)
        self.assertEqual(d.meja_svc.get(4).status, "Dimasak")
        d.dapur.ubah_status_item(p.id, "MNM01", "Siap")
        self.assertEqual(d.meja_svc.get(4).status, "Terisi")
        d.kasir.kosongkan_meja(4)
        self.assertEqual(d.meja_svc.get(4).status, "Kosong")

    def test_batal_mengosongkan_meja_dan_tandai_terisi(self):
        d = self.buka(SENIN)
        d.kasir.tandai_terisi(2)
        self.assertEqual(d.meja_svc.get(2).status, "Terisi")
        with self.assertRaises(ValueError):
            d.kasir.tandai_terisi(2)
        p = d.kasir.tambah_ke_meja(3, "MNM01", 1)
        d.pesanan_svc.batalkan(p.id)
        self.assertEqual(d.meja_svc.get(3).status, "Kosong")

    def test_pindah_meja_membawa_pesanan(self):
        d = self.buka(SENIN)
        p = d.kasir.tambah_ke_meja(4, "MKN01", 1)
        d.kasir.pindah_meja(4, 9)
        self.assertEqual((d.meja_svc.get(4).status, d.meja_svc.get(9).status), ("Kosong", "Belum Bayar"))
        self.assertEqual(p.nomor_meja, 9)
        self.assertIs(d.kasir.pesanan_aktif(9), p)
        d.kasir.tandai_terisi(5)
        with self.assertRaises(ValueError):
            d.kasir.pindah_meja(9, 5)
        with self.assertRaises(ValueError):
            d.kasir.pindah_meja(1, 2)

    def test_gabung_meja_memakai_pesanan_induk(self):
        d = self.buka(SENIN)
        p = d.kasir.tambah_ke_meja(4, "MKN01", 1)
        d.kasir.gabung_meja(4, 5)
        self.assertEqual(d.meja_svc.get(5).gabung_ke, 4)
        self.assertEqual(d.meja_svc.get(5).status, "Belum Bayar")
        p2 = d.kasir.tambah_ke_meja(5, "MNM01", 1)
        self.assertIs(p, p2)
        self.assertEqual(len(p.items), 2)
        d.bayar_svc.bayar(p.id, "tunai", 100000)
        self.assertEqual(d.meja_svc.get(5).status, "Dimasak")
        d.pesanan_svc.get_pesanan(p.id)
        d.kasir.kosongkan_meja(5)
        self.assertEqual((d.meja_svc.get(4).status, d.meja_svc.get(5).status), ("Kosong", "Kosong"))
        with self.assertRaises(ValueError):
            d.kasir.gabung_meja(1, 2)


class TestDapur(DasarTest, unittest.TestCase):
    def test_modifier_station_dan_grouping(self):
        d = self.buka(SENIN)
        self.jual(d, 1, "MKN01", 2)
        self.jual(d, 2, "MKN01", 1)
        self.jual(d, 3, "MKN01", 1, catatan="tanpa pedas")
        self.jual(d, 4, "MNM01", 3)
        dapur = d.dapur.antrean_aktif("Dapur Utama")
        bar = d.dapur.antrean_aktif("Bar")
        self.assertEqual((len(dapur), len(bar)), (3, 1))
        self.assertEqual(DapurService.kelompokkan_menu_sama(dapur),
                         {"Nasi Goreng": 3, "Nasi Goreng [tanpa pedas]": 1})
        self.assertEqual(DapurService.kelompokkan_menu_sama(bar), {"Es Teh": 3})

    def test_belum_dibayar_tidak_masuk_antrean(self):
        d = self.buka(SENIN)
        d.kasir.tambah_ke_meja(1, "MKN01", 1)
        self.assertEqual(d.dapur.antrean_aktif(), [])

    def test_timer_prioritas_warna(self):
        self.assertEqual([DapurService.warna_prioritas(s) for s in (60, 400, 900)],
                         ["hijau", "kuning", "merah"])
        d = self.buka(SENIN)
        self.jual(d, 1, "MKN01", 1)
        antrean = d.dapur.antrean_aktif(sekarang=datetime.now() + timedelta(minutes=12))
        self.assertEqual(antrean[0]["prioritas"], "merah")

    def test_live_order_tracking(self):
        d = self.buka(SENIN)
        p = d.kasir.tambah_ke_meja(1, "MKN01", 1)
        self.assertEqual(p.status_dapur, "-")
        d.bayar_svc.bayar(p.id, "tunai", 100000)
        self.assertEqual(p.status_dapur, "Diterima")
        self.assertEqual(d.dapur.ubah_status_item(p.id, "MKN01", "Dimasak"), "Dimasak")
        self.assertEqual(d.dapur.ubah_status_item(p.id, "MKN01", "Siap"), "Siap Diantar")
        self.assertEqual(d.dapur.antrean_aktif(), [])
        d2 = self.buka(SENIN)
        self.assertEqual(d2.pesanan_svc.get_pesanan(p.id).status_dapur, "Siap Diantar")
        with self.assertRaises(ValueError):
            d.dapur.ubah_status_item(p.id, "MKN01", "Gosong")
        with self.assertRaises(KeyError):
            d.dapur.ubah_status_item(p.id, "XXX99", "Siap")

    def test_pendengar_dapur_diberi_tahu(self):
        d = self.buka(SENIN)
        masuk = []
        d.dapur.subscribe(masuk.append)
        self.jual(d, 1, "MKN01", 1)
        self.assertEqual(len(masuk), 1)
        self.assertEqual(masuk[0].status, Pesanan.STATUS_LUNAS)

    def test_catatan_terlalu_panjang(self):
        d = self.buka(SENIN)
        with self.assertRaises(ValueError):
            d.kasir.tambah_ke_meja(1, "MKN01", 1, "x" * 51)
        self.assertEqual(d.pesanan_svc.semua_pesanan(), [])


if __name__ == "__main__":
    unittest.main()
