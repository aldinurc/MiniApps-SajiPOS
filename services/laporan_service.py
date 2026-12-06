"""Laporan owner: omzet, Food Cost (HPP), laba kotor, Menu Engineering Matrix, tutup toko.

Laporan harian disimpan di laporan.json (satu entri per tanggal, diperbarui tiap ada perubahan).
"""
from datetime import datetime

from models import Pesanan
from utils.kalender import nama_hari
from utils.formatter import rupiah


class LaporanService:
    def __init__(self, penyimpanan, riwayat_service, pesanan_service):
        self._p = penyimpanan
        self._riwayat = riwayat_service
        self._ps = pesanan_service

    @staticmethod
    def susun_laporan(tanggal, kunci, alasan, transaksi, pesanan):
        trx = [t for t in transaksi if t.pesanan.tanggal == tanggal]
        omzet = sum(t.subtotal for t in trx)
        hpp = round(sum(t.pesanan.modal_total for t in trx))
        per_metode, terjual = {}, {}
        for t in trx:
            pm = per_metode.setdefault(t.metode, {"jumlah": 0, "total": 0})
            pm["jumlah"] += 1
            pm["total"] += t.total
            for i in t.pesanan.items:
                e = terjual.setdefault(i.menu.kode, {"kode": i.menu.kode, "nama": i.nama,
                                                     "terjual": 0, "pendapatan": 0})
                e["terjual"] += i.jumlah
                e["pendapatan"] += i.subtotal
        return {
            "tanggal": tanggal.isoformat(), "hari": nama_hari(tanggal), "jenis_hari": kunci,
            "alasan_holiday": alasan, "jumlah_transaksi": len(trx),
            "jumlah_pesanan_batal": sum(1 for p in pesanan
                                        if p.tanggal == tanggal and p.status == Pesanan.STATUS_BATAL),
            "omzet": omzet, "service": sum(t.service for t in trx), "pajak": sum(t.pajak for t in trx),
            "total_diterima": sum(t.total for t in trx),
            "hpp": hpp, "laba_kotor": omzet - hpp,
            "food_cost_persen": round(hpp / omzet * 100, 1) if omzet else 0.0,
            "per_metode": per_metode,
            "menu_terlaris": sorted(terjual.values(), key=lambda x: -x["terjual"])[:5],
            "diperbarui": datetime.now().isoformat(timespec="seconds"),
        }

    def simpan_laporan(self, laporan):
        daftar = [r for r in self._p.muat_koleksi("laporan") if r["tanggal"] != laporan["tanggal"]]
        daftar.append(laporan)
        daftar.sort(key=lambda r: r["tanggal"])
        self._p.simpan_koleksi("laporan", daftar)

    def semua(self, kunci=None):
        daftar = self._p.muat_koleksi("laporan")
        return [r for r in daftar if kunci is None or r["jenis_hari"] == kunci]

    def laporan_tanggal(self, tanggal):
        return next((r for r in self.semua() if r["tanggal"] == tanggal.isoformat()), None)

    def get_omzet_harian(self, tanggal):
        """Omzet = penjualan bersih (subtotal, sebelum service & PB1)."""
        r = self.laporan_tanggal(tanggal)
        return r["omzet"] if r else 0

    def get_ringkasan_food_cost(self, tanggal):
        r = self.laporan_tanggal(tanggal)
        if not r:
            return {"omzet": 0, "hpp": 0, "laba_kotor": 0, "food_cost_persen": 0.0}
        return {k: r[k] for k in ("omzet", "hpp", "laba_kotor", "food_cost_persen")}

    def get_menu_engineering_matrix(self):
        """Star / Plowhorse / Puzzle / Dog: popularitas (terjual) vs margin per porsi.

        Popularitas dari riwayat harian; margin = harga jual - HPP resep saat ini.
        """
        terjual = {}
        for r in self._riwayat.semua():
            for kode, e in r["per_menu"].items():
                terjual[kode] = terjual.get(kode, 0) + e["terjual"]
        menu = self._ps.daftar_menu()
        if not menu:
            return []
        baris = [{"kode": m.kode, "nama": m.nama, "terjual": terjual.get(m.kode, 0),
                  "margin": round(m.margin())} for m in menu]
        rata_terjual = sum(b["terjual"] for b in baris) / len(baris)
        rata_margin = sum(b["margin"] for b in baris) / len(baris)
        label = {(True, True): "Star", (True, False): "Plowhorse",
                 (False, True): "Puzzle", (False, False): "Dog"}
        for b in baris:
            b["kategori"] = label[(b["terjual"] >= rata_terjual and b["terjual"] > 0,
                                   b["margin"] >= rata_margin)]
        return sorted(baris, key=lambda b: -b["terjual"])

    @staticmethod
    def teks_tutup_toko(laporan):
        baris = [f"LAPORAN TUTUP TOKO - {laporan['hari']}, {laporan['tanggal']}",
                 f"Transaksi : {laporan['jumlah_transaksi']}",
                 f"Omzet     : {rupiah(laporan['omzet'])}",
                 f"HPP       : {rupiah(laporan['hpp'])} ({laporan['food_cost_persen']}%)",
                 f"Laba kotor: {rupiah(laporan['laba_kotor'])}",
                 f"Diterima  : {rupiah(laporan['total_diterima'])} (termasuk service & pajak)"]
        if laporan["menu_terlaris"]:
            baris.append("Terlaris  : " + ", ".join(
                f"{m['nama']} ({m['terjual']})" for m in laporan["menu_terlaris"][:3]))
        return "\n".join(baris)
