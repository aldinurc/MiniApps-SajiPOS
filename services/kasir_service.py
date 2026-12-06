from models import Pesanan
from utils import valid_meja, valid_jumlah


class KasirService:

    def __init__(self, pesanan_service, meja_service=None):
        self._ps = pesanan_service
        self._meja = meja_service

    def _induk(self, nomor_meja):
        return self._meja.induk(nomor_meja) if self._meja else nomor_meja

    def meja_terisi(self):
        return {
            p.nomor_meja: p
            for p in self._ps.semua_pesanan()
            if p.status == Pesanan.STATUS_BARU
        }

    def pesanan_aktif(self, nomor_meja):
        return self.meja_terisi().get(self._induk(nomor_meja))

    def tambah_ke_meja(self, nomor_meja, kode, jumlah, catatan=""):
        if not valid_meja(nomor_meja):
            raise ValueError("Nomor meja tidak valid (1-50)")
        if not valid_jumlah(jumlah):
            raise ValueError("Jumlah tidak valid (1-99)")
        catatan = self._ps.validasi_catatan(catatan)
        nomor_meja = self._induk(nomor_meja)
        menu = self._ps.cari_menu(kode)
        if jumlah > menu.stok:
            raise ValueError(f"Stok {menu.nama} tidak cukup (sisa {menu.stok})")

        pesanan = self.pesanan_aktif(nomor_meja) or self._ps.buat_pesanan(nomor_meja)
        self._ps.tambah_item(pesanan.id, menu.kode, jumlah, catatan)
        return pesanan

    def _butuh_meja(self):
        if self._meja is None:
            raise ValueError("Manajemen meja tidak aktif")
        return self._meja

    def tandai_terisi(self, nomor_meja):
        self._butuh_meja().tandai_terisi(nomor_meja)

    def kosongkan_meja(self, nomor_meja):
        meja = self._butuh_meja()
        if self.pesanan_aktif(nomor_meja):
            raise ValueError("Masih ada pesanan yang belum dibayar. Bayar/batalkan dulu.")
        meja.kosongkan(meja.induk(nomor_meja))

    def pindah_meja(self, dari, tujuan):
        id_pesanan = self._butuh_meja().pindah(dari, tujuan)
        if id_pesanan is not None:
            self._ps.get_pesanan(id_pesanan).nomor_meja = tujuan
            self._ps.simpan_perubahan()

    def gabung_meja(self, induk, lain):
        self._butuh_meja().gabung(induk, lain)
