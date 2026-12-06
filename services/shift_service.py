from models import ShiftKasir


class ShiftService:
    def __init__(self, penyimpanan, pembayaran_service):
        self._p = penyimpanan
        self._bayar = pembayaran_service

    def _muat(self):
        return [ShiftKasir.dari_dict(d) for d in self._p.muat_koleksi("shift")]

    def _simpan(self, daftar):
        self._p.simpan_koleksi("shift", [s.ke_dict() for s in daftar])

    def shift_aktif(self):
        return next((s for s in self._muat() if s.aktif), None)

    def semua(self):
        return self._muat()

    def buka_shift(self, kasir, modal_awal):
        if not str(kasir).strip():
            raise ValueError("Nama kasir wajib diisi")
        if isinstance(modal_awal, bool) or not isinstance(modal_awal, int) or modal_awal < 0:
            raise ValueError("Modal awal harus bilangan bulat 0 atau lebih")
        if self.shift_aktif():
            raise ValueError("Masih ada shift yang belum ditutup")
        daftar = self._muat()
        shift = ShiftKasir(f"SHF-{len(daftar) + 1:04d}", str(kasir).strip(), modal_awal)
        daftar.append(shift)
        self._simpan(daftar)
        return shift

    def catat_kas(self, jenis, jumlah, catatan=""):
        daftar = self._muat()
        shift = next((s for s in daftar if s.aktif), None)
        if shift is None:
            raise ValueError("Tidak ada shift yang terbuka")
        shift.catat_kas(jenis, jumlah, catatan)
        self._simpan(daftar)

    def penjualan_tunai_sejak(self, waktu):
        return sum(t.total for t in self._bayar.riwayat()
                   if t.metode == "TUNAI" and t.waktu >= waktu)

    def ringkasan_berjalan(self):
        s = self.shift_aktif()
        if not s:
            return None
        tunai = self.penjualan_tunai_sejak(s.dibuka)
        return {"id": s.id, "kasir": s.kasir, "modal_awal": s.modal_awal,
                "penjualan_tunai": tunai, "kas_masuk": s.kas_masuk(),
                "kas_keluar": s.kas_keluar(), "uang_seharusnya": s.uang_seharusnya(tunai)}

    def tutup_shift(self, uang_fisik):
        daftar = self._muat()
        shift = next((s for s in daftar if s.aktif), None)
        if shift is None:
            raise ValueError("Tidak ada shift yang terbuka")
        if isinstance(uang_fisik, bool) or not isinstance(uang_fisik, int):
            raise ValueError("Uang fisik harus bilangan bulat")
        tunai = self.penjualan_tunai_sejak(shift.dibuka)
        shift.tutup(uang_fisik, tunai)
        self._simpan(daftar)
        return {"id": shift.id, "kasir": shift.kasir, "modal_awal": shift.modal_awal,
                "penjualan_tunai": tunai, "kas_masuk": shift.kas_masuk(),
                "kas_keluar": shift.kas_keluar(), "uang_seharusnya": shift.uang_seharusnya(),
                "uang_fisik": uang_fisik, "selisih": shift.selisih()}
