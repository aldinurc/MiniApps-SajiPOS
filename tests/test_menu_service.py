import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import DasarTest, SENIN
from models import Makanan
from services import PesananService, MenuService, KasirService


class TestMenuService(unittest.TestCase):
    def setUp(self):
        self.disimpan = 0
        self.catatan = []
        self.ps = PesananService([Makanan("MKN01", "Nasi", 20000, 10)], on_ubah=self._simpan)
        self.ms = MenuService(self.ps, pencatat_stok=lambda *a: self.catatan.append(a))
        self.ks = KasirService(self.ps)

    def _simpan(self):
        self.disimpan += 1

    def test_tambah_makanan_dan_minuman_dengan_station(self):
        m = self.ms.tambah("Makanan", "mkn02", "Mie", 15000, 5,
                           [{"bahan": "bhn01", "jumlah": 0.1}], tingkat_pedas=2)
        self.assertEqual((m.kode, m.tingkat_pedas, m.stok, m.station), ("MKN02", 2, 5, "Dapur Utama"))
        self.assertEqual(m.resep, [{"bahan": "BHN01", "jumlah": 0.1}])
        n = self.ms.tambah("Minuman", "MNM01", "Teh", 5000, 9, ukuran="L")
        self.assertEqual((n.hitung_harga(), n.station), (8000, "Bar"))
        self.assertEqual(self.ms.tambah("Minuman", "MNM02", "Kopi", 9000, 5, station="Dapur Utama").station,
                         "Dapur Utama")
        self.assertEqual(self.catatan[0], ("MKN02", "menu_baru", 5, 0))

    def test_validasi_tambah(self):
        for args in [("Makanan", "MKN01", "Dobel", 1000, 1), ("Makanan", "M!", "X", 1000, 1),
                     ("Makanan", "MKN09", " ", 1000, 1), ("Makanan", "MKN09", "X", 0, 1),
                     ("Makanan", "MKN09", "X", 1000, -1), ("Snack", "MKN09", "X", 1000, 1)]:
            with self.assertRaises(ValueError):
                self.ms.tambah(*args)
        for resep in ([{"bahan": "BHN01", "jumlah": 0}],
                      [{"bahan": "BHN01", "jumlah": 1}, {"bahan": "bhn01", "jumlah": 2}]):
            with self.assertRaises(ValueError):
                self.ms.tambah("Makanan", "MKN09", "X", 1000, 1, resep)
        with self.assertRaises(ValueError):
            self.ms.tambah("Makanan", "MKN09", "X", 1000, 1, station="Gudang")
        self.assertEqual(len(self.ms.daftar()), 1)
        self.assertEqual(self.catatan, [])

    def test_ubah_harga_tidak_mengubah_pesanan_lama(self):
        p = self.ks.tambah_ke_meja(1, "MKN01", 2)
        self.ms.ubah("MKN01", nama="Nasi Spesial", harga=30000)
        self.assertEqual((p.total, p.items[0].nama), (40000, "Nasi"))
        self.assertEqual(self.ks.tambah_ke_meja(2, "MKN01", 1).total, 30000)

    def test_ubah_tidak_valid_tidak_menerapkan_apa_pun(self):
        with self.assertRaises(ValueError):
            self.ms.ubah("MKN01", nama="Baru", harga=-5)
        self.assertEqual(self.ps.cari_menu("MKN01").nama, "Nasi")
        with self.assertRaises(ValueError):
            self.ms.ubah("MKN01", ukuran="L")

    def test_tambah_stok_dan_koreksi(self):
        self.ks.tambah_ke_meja(1, "MKN01", 4)
        self.assertEqual(self.ms.tambah_stok("MKN01", 10), 16)
        self.assertEqual(self.ms.koreksi_stok("MKN01", 12), 12)
        self.assertEqual(self.catatan[0], ("MKN01", "tambah", 10, 6))
        self.assertEqual(self.catatan[1], ("MKN01", "koreksi", -4, 16))
        for salah in (0, -3, 2.5):
            with self.assertRaises(ValueError):
                self.ms.tambah_stok("MKN01", salah)
        with self.assertRaises(ValueError):
            self.ms.tambah_stok("MKN01", 9999)
        with self.assertRaises(ValueError):
            self.ms.koreksi_stok("MKN01", -1)

    def test_hapus_diblok_jika_dipakai_pesanan_aktif(self):
        p = self.ks.tambah_ke_meja(1, "MKN01", 1)
        with self.assertRaises(ValueError):
            self.ms.hapus("MKN01")
        self.ps.batalkan(p.id)
        self.ms.hapus("MKN01")
        with self.assertRaises(KeyError):
            self.ms.hapus("MKN01")


class TestMenuDenganBahan(DasarTest, unittest.TestCase):
    def test_resep_divalidasi_terhadap_bahan_dan_hpp_dihitung(self):
        d = self.buka(SENIN)
        self.assertAlmostEqual(d.pesanan_svc.cari_menu("MKN01").hpp, 5620)
        with self.assertRaises(ValueError):
            d.menu_svc.tambah("Makanan", "MKN09", "X", 20000, 5, [{"bahan": "XXX99", "jumlah": 1}])
        m = d.menu_svc.tambah("Makanan", "MKN09", "Telur Dadar", 12000, 5,
                              [{"bahan": "BHN03", "jumlah": 2}, {"bahan": "BHN04", "jumlah": 0.02}])
        self.assertAlmostEqual(m.hpp, 2 * 2200 + 0.02 * 18000)
        d.bahan_svc.ubah_bahan("BHN03", harga_beli=3000)
        d.menu_svc.ubah("MKN09", resep=[{"bahan": "BHN03", "jumlah": 2}])
        self.assertAlmostEqual(d.pesanan_svc.cari_menu("MKN09").hpp, 6000)
        self.assertIn("Telur: 2 butir", m.resep_teks(d.bahan_svc.info_bahan()))


if __name__ == "__main__":
    unittest.main()
