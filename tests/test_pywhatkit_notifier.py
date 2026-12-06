import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services import PyWhatKitNotifier


class PengirimPalsu:
    """Pengganti pywhatkit: mencatat panggilan, bisa dipaksa error."""

    def __init__(self, error=False):
        self.panggilan, self.error = [], error

    def __call__(self, nomor, teks, wait_time, close_time):
        if self.error:
            raise RuntimeError("browser tidak login")
        self.panggilan.append((nomor, teks, wait_time, close_time))


class TestPyWhatKitNotifier(unittest.TestCase):
    def buat(self, **kw):
        self.palsu = PengirimPalsu(kw.pop("error", False))
        return PyWhatKitNotifier(jeda_antar_pesan=0, pengirim=self.palsu, **kw)

    def test_sinkron_nomor_diformat_internasional(self):
        n = self.buat(thread=False)
        self.assertTrue(n.kirim_pesan("0812-3456-789", "halo"))
        self.assertEqual(self.palsu.panggilan[0][:2], ("+628123456789", "halo"))

    def test_tombol_menjadi_teks(self):
        n = self.buat(thread=False)
        n.kirim_pesan("081200000099", "ALERT", ["Pesan ke Supplier: PO-1"])
        teks = self.palsu.panggilan[0][1]
        self.assertTrue(teks.startswith("ALERT"))
        self.assertIn("- Pesan ke Supplier: PO-1", teks)

    def test_error_mengembalikan_false_dan_dicatat(self):
        n = self.buat(thread=False, error=True)
        self.assertFalse(n.kirim_pesan("081200000099", "halo"))
        self.assertEqual(len(n.gagal), 1)

    def test_nomor_kosong_ditolak(self):
        n = self.buat(thread=False)
        self.assertFalse(n.kirim_pesan("", "halo"))
        self.assertEqual(self.palsu.panggilan, [])

    def test_thread_pesan_terkirim_berurutan(self):
        n = self.buat(thread=True)
        for i in range(3):
            self.assertTrue(n.kirim_pesan("081200000099", f"pesan {i}"))
        n.tunggu_selesai()
        self.assertEqual([p[1] for p in self.palsu.panggilan], ["pesan 0", "pesan 1", "pesan 2"])

    def test_thread_error_tidak_mematikan_pekerja(self):
        n = self.buat(thread=True, error=True)
        n.kirim_pesan("081200000099", "a")
        n.tunggu_selesai()
        self.palsu.error = False
        n.kirim_pesan("081200000099", "b")
        n.tunggu_selesai()
        self.assertEqual([p[1] for p in self.palsu.panggilan], ["b"])


if __name__ == "__main__":
    unittest.main()
