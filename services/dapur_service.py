"""Kitchen Display System: antrean per stasiun, timer prioritas warna, Smart Prep Grouping."""
from datetime import datetime

from models import Pesanan


class DapurService:
    HIJAU_BATAS = 5 * 60
    KUNING_BATAS = 10 * 60

    def __init__(self, pesanan_service, meja_service=None):
        self._ps = pesanan_service
        self._meja = meja_service
        self._pendengar = []

    def subscribe(self, callback):
        """Dipakai layar dapur untuk refresh otomatis saat ada pesanan baru dibayar."""
        self._pendengar.append(callback)

    def notifikasi_pesanan_baru(self, pesanan):
        for cb in self._pendengar:
            cb(pesanan)

    @classmethod
    def warna_prioritas(cls, detik):
        if detik < cls.HIJAU_BATAS:
            return "hijau"
        return "kuning" if detik < cls.KUNING_BATAS else "merah"

    def antrean_aktif(self, station=None, sekarang=None):
        """Item pesanan LUNAS yang belum Siap, terlama di atas."""
        sekarang = sekarang or datetime.now()
        antrean = []
        for p in self._ps.semua_pesanan():
            if p.status != Pesanan.STATUS_LUNAS:
                continue
            mulai = p.waktu_bayar or sekarang
            detik = max(0.0, (sekarang - mulai).total_seconds())
            for idx, it in enumerate(p.items):
                if it.status_dapur == "Siap" or (station and it.station != station):
                    continue
                antrean.append({"id_pesanan": p.id, "nomor_meja": p.nomor_meja, "indeks": idx,
                                "kode": it.menu.kode, "nama": it.nama, "jumlah": it.jumlah,
                                "catatan": it.catatan, "station": it.station,
                                "status_dapur": it.status_dapur, "detik": detik,
                                "prioritas": self.warna_prioritas(detik)})
        antrean.sort(key=lambda q: -q["detik"])
        return antrean

    @staticmethod
    def kelompokkan_menu_sama(antrean):
        """Gabungkan menu & catatan yang sama dari meja berbeda -> dimasak sekaligus."""
        hasil = {}
        for q in antrean:
            kunci = q["nama"] + (f" [{q['catatan']}]" if q["catatan"] else "")
            hasil[kunci] = hasil.get(kunci, 0) + q["jumlah"]
        return hasil

    def ubah_status_item(self, id_pesanan, kode, status, indeks=None):
        """Ubah status dapur item (semua item berkode sama, atau satu item bila indeks diisi).
        Return status pesanan (Diterima / Dimasak / Siap Diantar)."""
        pesanan = self._ps.get_pesanan(id_pesanan)
        ditemukan = False
        for idx, it in enumerate(pesanan.items):
            if (indeks is None and it.menu.kode == kode) or idx == indeks:
                it.ubah_status_dapur(status)
                ditemukan = True
        if not ditemukan:
            raise KeyError(f"Item {kode} tidak ada di pesanan #{id_pesanan}")
        self._ps.simpan_perubahan()
        if pesanan.status_dapur == "Siap Diantar" and self._meja:
            self._meja.atur_status(pesanan.nomor_meja, "Terisi")
        return pesanan.status_dapur
