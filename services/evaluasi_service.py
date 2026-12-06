"""Evaluasi untuk owner: riwayat harian, rata-rata per jenis hari, menu terlaris, prediksi."""
import math

from utils.kalender import KUNCI_DATA
from utils.prediksi import prediksi_kebutuhan


class EvaluasiService:
    def __init__(self, riwayat_service, laporan_service, pesanan_service, predictor,
                 kunci_untuk, hari_ini):
        self._riwayat = riwayat_service
        self._laporan = laporan_service
        self._ps = pesanan_service
        self._predictor = predictor
        self._kunci_untuk = kunci_untuk
        self._hari_ini = hari_ini

    def daftar_riwayat(self, kunci=None):
        """Laporan harian (keuangan), terbaru di atas."""
        return list(reversed(self._laporan.semua(kunci)))

    def _selesai(self, daftar):
        batas = self._hari_ini.isoformat()
        return [r for r in daftar if r["tanggal"] < batas]

    def rata_rata_per_jenis_hari(self):
        """-> {kunci: {jumlah_hari, rata_transaksi, rata_omzet, rata_laba}}."""
        hasil = {}
        for k in KUNCI_DATA:
            hari = self._selesai(self._laporan.semua(k))
            n = len(hari)
            rata = lambda f: sum(r[f] for r in hari) / n if n else 0
            hasil[k] = {"jumlah_hari": n, "rata_transaksi": rata("jumlah_transaksi"),
                        "rata_omzet": rata("omzet"), "rata_laba": rata("laba_kotor")}
        return hasil

    def menu_terlaris(self, kunci=None, top=5):
        total = {}
        for r in self._riwayat.semua(kunci):
            for kode, e in r["per_menu"].items():
                t = total.setdefault(kode, {"kode": kode, "nama": e["nama"], "terjual": 0, "pendapatan": 0})
                t["terjual"] += e["terjual"]
                t["pendapatan"] += e["pendapatan"]
        return sorted(total.values(), key=lambda x: -x["terjual"])[:top]

    def prediksi_menu(self, tanggal):
        """Prediksi porsi terjual per menu pada `tanggal` (hari sejenis + safety stock 20%)."""
        kunci = self._kunci_untuk(tanggal)
        lengkap = self._selesai(self._riwayat.semua())

        def terjual(daftar, kode):
            return [r["per_menu"][kode]["terjual"] for r in daftar if kode in r["per_menu"]]

        hasil = []
        for m in self._ps.daftar_menu():
            sejenis = terjual([r for r in lengkap if r["jenis_hari"] == kunci], m.kode)
            semua = terjual(lengkap, m.kode)
            rata, pred, basis = prediksi_kebutuhan(sejenis, semua, kunci)
            pred = math.ceil(pred - 1e-9)
            hasil.append({"kode": m.kode, "nama": m.nama, "jenis_hari": kunci, "basis": basis,
                          "jumlah_data": len(sejenis) or len(semua), "rata_terjual": round(rata, 1),
                          "prediksi": pred, "stok": m.stok, "saran_tambah": max(0, pred - m.stok)})
        return hasil

    def prediksi_bahan(self, tanggal):
        return self._predictor.prediksi_semua(tanggal)
