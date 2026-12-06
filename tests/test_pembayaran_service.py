import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import Makanan, Pesanan
from services import PesananService, PembayaranService, hitung_tagihan
from utils.qris import buat_payload_qris, verifikasi_payload


class TestPembayaran(unittest.TestCase):
    def setUp(self):
        self.ps = PesananService([Makanan("MKN01", "Nasi", 20000, 10)])
        self.bs = PembayaranService(self.ps)
        self.p = self.ps.buat_pesanan(1)
        self.ps.tambah_item(self.p.id, "MKN01", 2)

    def test_tagihan_service_dan_pajak(self):
        self.assertEqual(hitung_tagihan(40000), (2000, 4000, 46000))

    def test_bayar_tunai_sukses(self):
        t = self.bs.bayar(self.p.id, "tunai", 50000)
        self.assertEqual((t.subtotal, t.service, t.pajak, t.total), (40000, 2000, 4000, 46000))
        self.assertEqual(t.kembalian, 4000)
        self.assertEqual(self.p.status, Pesanan.STATUS_LUNAS)
        self.assertIsNotNone(self.p.waktu_bayar)
        self.assertIn("Service", t.struk())

    def test_uang_kurang(self):
        with self.assertRaises(ValueError):
            self.bs.bayar(self.p.id, "tunai", 10000)

    def test_metode_salah(self):
        with self.assertRaises(ValueError):
            self.bs.bayar(self.p.id, "kredit", 50000)

    def test_non_tunai_nominal_terkunci(self):
        for metode in ("qris", "e-wallet", "debit"):
            with self.assertRaises(ValueError):
                self.bs.bayar(self.p.id, metode, 50000)
        t = self.bs.bayar(self.p.id, "e-wallet", 46000)
        self.assertEqual((t.metode, t.kembalian), ("E-WALLET", 0))

    def test_tidak_bisa_bayar_dua_kali(self):
        self.bs.bayar(self.p.id, "qris", 46000)
        with self.assertRaises(ValueError):
            self.bs.bayar(self.p.id, "qris", 46000)

    def test_qris_dinamis_nominal_terkunci(self):
        payload = buat_payload_qris(46000, "ORD1")
        self.assertTrue(verifikasi_payload(payload))
        self.assertIn("540546000", payload)
        self.assertFalse(verifikasi_payload(payload.replace("46000", "40000")))


if __name__ == "__main__":
    unittest.main()
