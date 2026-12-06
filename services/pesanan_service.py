from datetime import date

from models import Pesanan
from utils import valid_kode, valid_jumlah, valid_meja

CATATAN_MAKS = 50


class PesananService:
    def __init__(self, daftar_menu=None, on_ubah=None, tanggal=None,
                 biaya_bahan=None, meja_service=None):
        self._menu = {m.kode: m for m in (daftar_menu or [])}
        self._pesanan = {}
        self._counter = 0
        self._on_ubah = on_ubah
        self._tanggal = tanggal
        self._biaya_bahan = biaya_bahan
        self._meja = meja_service

    def tanggal_sekarang(self):
        return self._tanggal or date.today()

    def simpan_perubahan(self):
        if self._on_ubah:
            self._on_ubah()

    def tambah_menu(self, menu):
        self._menu[menu.kode] = menu
        self.simpan_perubahan()

    def muat_menu(self, daftar_menu):
        self._menu = {m.kode: m for m in daftar_menu}

    def menu_dipakai_pesanan_aktif(self, kode):
        return any(p.status == Pesanan.STATUS_BARU
                   and any(i.menu.kode == kode for i in p.items)
                   for p in self._pesanan.values())

    def hapus_menu(self, kode):
        if kode not in self._menu:
            raise KeyError(f"Menu '{kode}' tidak ditemukan")
        if self.menu_dipakai_pesanan_aktif(kode):
            raise ValueError("Menu masih dipakai pesanan aktif (BARU). "
                             "Bayar/batalkan pesanan itu dulu.")
        del self._menu[kode]
        self.simpan_perubahan()

    def daftar_menu(self):
        return list(self._menu.values())

    def cari_menu(self, kode):
        if not valid_kode(kode) or kode not in self._menu:
            raise KeyError(f"Menu '{kode}' tidak ditemukan")
        return self._menu[kode]

    def buat_pesanan(self, nomor_meja):
        if not valid_meja(nomor_meja):
            raise ValueError("Nomor meja tidak valid (1-50)")
        self._counter += 1
        p = Pesanan(self._counter, nomor_meja, self.tanggal_sekarang())
        self._pesanan[p.id] = p
        if self._meja:
            self._meja.pasang_pesanan(nomor_meja, p.id)
        self.simpan_perubahan()
        return p

    def muat_pesanan(self, daftar_pesanan):
        self._pesanan = {p.id: p for p in daftar_pesanan}
        self._counter = max(self._pesanan, default=0)

    @staticmethod
    def validasi_catatan(catatan):
        catatan = (catatan or "").strip()
        if len(catatan) > CATATAN_MAKS:
            raise ValueError(f"Catatan maksimal {CATATAN_MAKS} karakter")
        return catatan

    def tambah_item(self, id_pesanan, kode, jumlah, catatan=""):
        if not valid_jumlah(jumlah):
            raise ValueError("Jumlah tidak valid (1-99)")
        catatan = self.validasi_catatan(catatan)
        pesanan = self.get_pesanan(id_pesanan)
        if pesanan.status != Pesanan.STATUS_BARU:
            raise ValueError("Pesanan sudah tidak bisa diubah")
        menu = self.cari_menu(kode)
        menu.kurangi_stok(jumlah)
        if self._biaya_bahan:
            menu.perbarui_hpp(self._biaya_bahan())
        pesanan.tambah_item(menu, jumlah, catatan)
        self.simpan_perubahan()
        return pesanan

    def batalkan(self, id_pesanan):
        pesanan = self.get_pesanan(id_pesanan)
        if pesanan.status != Pesanan.STATUS_BARU:
            raise ValueError("Hanya pesanan BARU yang bisa dibatalkan")
        for i in pesanan.items:
            i.menu.tambah_stok(i.jumlah)
        pesanan.status = Pesanan.STATUS_BATAL
        if self._meja:
            self._meja.lepas_pesanan(pesanan.nomor_meja, pesanan.id)
        self.simpan_perubahan()

    def get_pesanan(self, id_pesanan):
        if id_pesanan not in self._pesanan:
            raise KeyError(f"Pesanan #{id_pesanan} tidak ada")
        return self._pesanan[id_pesanan]

    def semua_pesanan(self, tanggal=None):
        return [p for p in self._pesanan.values()
                if tanggal is None or p.tanggal == tanggal]
