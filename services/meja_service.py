"""Denah meja: status, gabung meja, pindah meja. Disimpan di meja.json."""
from models import Meja

JUMLAH_MEJA = 50


class MejaService:
    def __init__(self, penyimpanan):
        self._p = penyimpanan

    def _muat(self):
        return {m.nomor: m for m in (Meja.dari_dict(d) for d in self._p.muat_koleksi("meja"))}

    def _simpan(self, meja):
        self._p.simpan_koleksi("meja", [m.ke_dict() for m in meja.values()])

    @staticmethod
    def _ambil(meja, nomor):
        if nomor not in meja:
            raise KeyError(f"Meja {nomor} tidak ditemukan")
        return meja[nomor]

    def daftar(self):
        return list(self._muat().values())

    def status_semua(self):
        return {m.nomor: m.status for m in self._muat().values()}

    def get(self, nomor):
        return self._ambil(self._muat(), nomor)

    def induk(self, nomor):
        """Nomor meja induk bila `nomor` digabung ke meja lain; selain itu nomor itu sendiri."""
        m = self.get(nomor)
        return m.gabung_ke or nomor

    def _ubah(self, nomor, fungsi):
        meja = self._muat()
        fungsi(self._ambil(meja, nomor), meja)
        self._simpan(meja)

    def tandai_terisi(self, nomor):
        self._ubah(nomor, lambda m, _: m.tandai_terisi())

    def pasang_pesanan(self, nomor, id_pesanan):
        def f(m, meja):
            m.pasang_pesanan(id_pesanan)
            for g in m.gabungan:
                meja[g].status, meja[g].id_pesanan = m.status, id_pesanan
        self._ubah(nomor, f)

    def atur_status(self, nomor, status):
        def f(m, meja):
            m.atur_status(status)
            for g in m.gabungan:
                meja[g].atur_status(status)
        self._ubah(nomor, f)

    def kosongkan(self, nomor):
        def f(m, meja):
            for g in m.gabungan:
                meja[g].kosongkan()
            m.kosongkan()
        self._ubah(nomor, f)

    def lepas_pesanan(self, nomor, id_pesanan):
        """Pesanan dibatalkan -> meja kosong kembali (bila memang masih memegang pesanan itu)."""
        if self.get(nomor).id_pesanan == id_pesanan:
            self.kosongkan(nomor)

    def pindah(self, dari, ke):
        """Pindah meja. Return id_pesanan yang ikut berpindah."""
        meja = self._muat()
        asal, tujuan = self._ambil(meja, dari), self._ambil(meja, ke)
        if asal.gabung_ke:
            raise ValueError(f"Meja {dari} adalah meja gabungan; pindahkan meja induknya")
        id_pesanan = asal.id_pesanan
        asal.pindah_ke(tujuan)
        self._simpan(meja)
        return id_pesanan

    def gabung(self, induk, lain):
        meja = self._muat()
        self._ambil(meja, induk).gabung(self._ambil(meja, lain))
        self._simpan(meja)

    def reset_semua(self):
        meja = self._muat()
        for m in meja.values():
            m.kosongkan()
        self._simpan(meja)
