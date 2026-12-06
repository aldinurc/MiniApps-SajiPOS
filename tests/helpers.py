"""Fixture bersama: folder data sementara berisi seed + daftar libur dari data/hari_libur.json."""
import json
import os
import shutil
import sys
import tempfile
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from data_awal import bahan_awal, data_awal, supplier_awal
from services import ConsoleMockNotifier, DataHarian

SENIN, SELASA, RABU = date(2026, 12, 7), date(2026, 12, 8), date(2026, 12, 9)
SABTU, MINGGU = date(2026, 12, 12), date(2026, 12, 13)


class DasarTest:
    """Mixin untuk unittest.TestCase: folder sementara + helper membuka DataHarian."""

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="resto_")
        self.notifier = ConsoleMockNotifier(cetak=False)
        sumber = os.path.join(ROOT, "data", "hari_libur.json")
        with open(sumber, encoding="utf-8") as f:
            libur = json.load(f)
        with open(os.path.join(self.folder, "hari_libur.json"), "w", encoding="utf-8") as f:
            json.dump({"jenis_hari": "hari_libur", "hari": "Hari Libur",
                       "cuti_bersama_ikut_holiday": libur["cuti_bersama_ikut_holiday"],
                       "daftar": libur["daftar"], "riwayat": []}, f)

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    def buka(self, tanggal):
        return DataHarian(self.folder, tanggal, data_awal, bahan_awal, supplier_awal,
                          notifier=self.notifier, telepon_owner="0811111")

    def baca(self, *nama):
        with open(os.path.join(self.folder, *nama), encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def jual(d, meja, kode, jumlah, metode="TUNAI", catatan=""):
        d.menu_svc.tambah_stok(kode, jumlah)
        p = d.kasir.tambah_ke_meja(meja, kode, jumlah, catatan)
        from services import hitung_tagihan
        total = hitung_tagihan(p.total)[2]
        return d.bayar_svc.bayar(p.id, metode, total if metode != "TUNAI" else 10_000_000)
