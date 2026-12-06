import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Makanan, Pesanan
from services import PesananService, KasirService


class TestKasirService(unittest.TestCase):
    def setUp(self):
        self.nasi = Makanan("MKN01", "Nasi", 20000, 5)
        self.ps = PesananService([self.nasi])
        self.ks = KasirService(self.ps)

    def test_tambah_pertama_membuat_pesanan(self):
        p = self.ks.tambah_ke_meja(4, "MKN01", 2)
        self.assertEqual(p.nomor_meja, 4)
        self.assertEqual(self.nasi.stok, 3)
        self.assertIs(self.ks.pesanan_aktif(4), p)

    def test_tambah_kedua_memakai_pesanan_yang_sama(self):
        p1 = self.ks.tambah_ke_meja(4, "MKN01", 1)
        p2 = self.ks.tambah_ke_meja(4, "MKN01", 1)
        self.assertIs(p1, p2)
        self.assertEqual(len(self.ps.semua_pesanan()), 1)
        self.assertEqual(p1.total, 40000)

    def test_gagal_tidak_membuat_pesanan_kosong(self):
        with self.assertRaises(ValueError):
            self.ks.tambah_ke_meja(4, "MKN01", 9)
        with self.assertRaises(KeyError):
            self.ks.tambah_ke_meja(4, "XXX99", 1)
        self.assertEqual(self.ps.semua_pesanan(), [])

    def test_meja_setelah_batal_bisa_dipakai_lagi(self):
        p = self.ks.tambah_ke_meja(4, "MKN01", 1)
        self.ps.batalkan(p.id)
        self.assertIsNone(self.ks.pesanan_aktif(4))
        p2 = self.ks.tambah_ke_meja(4, "MKN01", 1)
        self.assertNotEqual(p.id, p2.id)
        self.assertEqual(p2.status, Pesanan.STATUS_BARU)

    def test_meja_invalid(self):
        with self.assertRaises(ValueError):
            self.ks.tambah_ke_meja(99, "MKN01", 1)


if __name__ == "__main__":
    unittest.main()
