import io, os, sys, tempfile, unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from helpers import DasarTest, SENIN
import main


class TestMain(DasarTest, unittest.TestCase):
    def test_muat_env(self):
        env = Path(self.folder) / ".env"
        env.write_text("NOTIFIER=mock  # simulasi\nOWNER_WA=0812\n# komentar\n", encoding="utf-8")
        with mock.patch.dict(os.environ, {}, clear=True):
            main.muat_env(env)
            self.assertEqual((os.environ["NOTIFIER"], os.environ["OWNER_WA"]), ("mock", "0812"))

    def test_notifier_default_simulasi(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(type(main.buat_notifier()).__name__, "ConsoleMockNotifier")
        with mock.patch.dict(os.environ, {"NOTIFIER": "whatsapp", "WA_API_URL": "http://x"}, clear=True):
            self.assertEqual(type(main.buat_notifier()).__name__, "WhatsAppService")
        with mock.patch.dict(os.environ, {"NOTIFIER": "pywhatkit", "WA_THREAD": "0"}, clear=True):
            self.assertEqual(type(main.buat_notifier()).__name__, "PyWhatKitNotifier")

    def test_buat_data_memakai_folder_yang_diberikan(self):
        with mock.patch.dict(os.environ, {"OWNER_WA": "0899"}, clear=True):
            d = main.buat_data(Path(self.folder))
        self.assertEqual(d.telepon_owner, "0899")
        self.assertEqual(len(d.pesanan_svc.daftar_menu()), 5)

    def test_cli_alur_pesan_bayar_dapur_laporan(self):
        d = self.buka(SENIN)
        masukan = iter(["2", "7", "3", "1", "MKN01", "2", "tanpa pedas", "4",
                        "5", "1", "TUNAI", "100000", "8", "n", "7", "13", "99", "0"])
        keluar = io.StringIO()
        with mock.patch("builtins.input", lambda *_: next(masukan)), redirect_stdout(keluar):
            self.assertEqual(main.jalankan_cli(d), 0)
        teks = keluar.getvalue()
        self.assertIn("Pesanan #1 dibuat untuk meja 7", teks)
        self.assertIn("STRUK PESANAN #1", teks)
        self.assertIn("tanpa pedas", teks)
        self.assertIn("Meja 7: Dimasak", teks)
        self.assertIn("Nasi Goreng [tanpa pedas] x2", teks)
        self.assertIn("Omzet     : Rp50.000", teks)
        self.assertIn("Pilihan tidak dikenal", teks)

    def test_cli_error_ditampilkan_bukan_crash(self):
        d = self.buka(SENIN)
        masukan = iter(["2", "99", "3", "5", "MKN01", "1", "", "0"])
        keluar = io.StringIO()
        with mock.patch("builtins.input", lambda *_: next(masukan)), redirect_stdout(keluar):
            main.jalankan_cli(d)
        self.assertIn("[Error]", keluar.getvalue())

    def test_gui_tanpa_tkinter_memberi_pesan(self):
        keluar = io.StringIO()
        with mock.patch.object(main, "tk", None), redirect_stdout(keluar):
            self.assertEqual(main.jalankan_gui(self.buka(SENIN)), 1)
        self.assertIn("--cli", keluar.getvalue())


if __name__ == "__main__":
    unittest.main()
