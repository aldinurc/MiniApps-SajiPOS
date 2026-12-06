"""Logika bisnis pengaturan menu untuk owner: tambah, ubah, hapus, dan stok."""
from models import Makanan, Minuman
from utils import (valid_kode, valid_nama, valid_harga, valid_stok, valid_pedas,
                   valid_ukuran, valid_jenis, valid_station)

STOK_MAKS = 9999


def normalisasi_resep(resep, kode_valid=None):
    """Validasi & rapikan resep digital (BOM) -> [{"bahan": kode, "jumlah": takaran per porsi}]."""
    hasil, terlihat = [], set()
    for r in resep or []:
        bahan = str(r.get("bahan", "")).strip().upper()
        jumlah = r.get("jumlah")
        if not bahan:
            raise ValueError("Bahan resep tidak boleh kosong")
        if kode_valid is not None and bahan not in kode_valid:
            raise ValueError(f"Bahan '{bahan}' tidak ada di daftar bahan")
        if bahan in terlihat:
            raise ValueError(f"Bahan '{bahan}' muncul dua kali di resep")
        if isinstance(jumlah, bool) or not isinstance(jumlah, (int, float)) or jumlah <= 0:
            raise ValueError(f"Takaran bahan '{bahan}' harus angka lebih dari 0")
        terlihat.add(bahan)
        hasil.append({"bahan": bahan, "jumlah": jumlah})
    return hasil


class MenuService:
    """Satu menu untuk semua hari. Stok = sisa stok nyata: berkurang karena
    penjualan, bertambah lewat tambah_stok, dan bisa dikoreksi (stock opname).

    pencatat_stok(kode, jenis, delta, stok_sebelum) dipanggil setiap stok berubah
    lewat layanan ini (jenis: 'menu_baru' | 'tambah' | 'koreksi') untuk riwayat harian.
    """

    def __init__(self, pesanan_service, pencatat_stok=None, bahan_service=None):
        self._ps = pesanan_service
        self._catat = pencatat_stok
        self._bahan = bahan_service

    def _kode_bahan(self):
        return set(self._bahan.muat()) if self._bahan else None

    def _segarkan_hpp(self, menu):
        if self._bahan:
            menu.perbarui_hpp(self._bahan.biaya_satuan())

    def daftar(self):
        return self._ps.daftar_menu()

    def cari(self, kode):
        return self._ps.cari_menu(kode)

    def _lapor(self, kode, jenis, delta, stok_sebelum):
        if self._catat:
            self._catat(kode, jenis, delta, stok_sebelum)

    @staticmethod
    def _cek(nama=None, harga=None, stok=None):
        if nama is not None and not valid_nama(nama):
            raise ValueError("Nama menu wajib diisi (maksimal 30 karakter)")
        if harga is not None and not valid_harga(harga):
            raise ValueError("Harga harus bilangan bulat 1 - 10.000.000")
        if stok is not None and not valid_stok(stok):
            raise ValueError(f"Stok harus bilangan bulat 0 - {STOK_MAKS}")

    def tambah(self, jenis, kode, nama, harga, stok, resep=None,
               tingkat_pedas=0, ukuran="M", station=None):
        kode = str(kode).strip().upper()
        if not valid_jenis(jenis):
            raise ValueError("Jenis harus Makanan atau Minuman")
        if not valid_kode(kode):
            raise ValueError("Kode 3-6 karakter huruf/angka, contoh MKN04")
        if kode in {m.kode for m in self._ps.daftar_menu()}:
            raise ValueError(f"Kode {kode} sudah dipakai menu lain")
        self._cek(nama, harga, stok)
        resep = normalisasi_resep(resep, self._kode_bahan())
        if station is not None and not valid_station(station):
            raise ValueError("Station harus Dapur Utama atau Bar")
        nama = nama.strip()
        if jenis == "Makanan":
            if not valid_pedas(tingkat_pedas):
                raise ValueError("Tingkat pedas harus 0 - 3")
            menu = Makanan(kode, nama, harga, stok, tingkat_pedas=tingkat_pedas,
                           resep=resep, station=station)
        else:
            if not valid_ukuran(ukuran):
                raise ValueError("Ukuran harus M atau L")
            menu = Minuman(kode, nama, harga, stok, ukuran=ukuran, resep=resep, station=station)
        self._lapor(kode, "menu_baru", stok, 0)
        self._segarkan_hpp(menu)
        self._ps.tambah_menu(menu)
        return menu

    def ubah(self, kode, nama=None, harga=None, tingkat_pedas=None, ukuran=None,
             resep=None, station=None):
        """Ubah sebagian field (stok diubah lewat tambah_stok / koreksi_stok).
        Semua input divalidasi dulu sebelum ada yang diterapkan."""
        menu = self._ps.cari_menu(kode)
        self._cek(nama, harga)
        if tingkat_pedas is not None:
            if not isinstance(menu, Makanan):
                raise ValueError("Tingkat pedas hanya untuk Makanan")
            if not valid_pedas(tingkat_pedas):
                raise ValueError("Tingkat pedas harus 0 - 3")
        if ukuran is not None:
            if not isinstance(menu, Minuman):
                raise ValueError("Ukuran hanya untuk Minuman")
            if not valid_ukuran(ukuran):
                raise ValueError("Ukuran harus M atau L")
        resep_baru = normalisasi_resep(resep, self._kode_bahan()) if resep is not None else None
        if station is not None and not valid_station(station):
            raise ValueError("Station harus Dapur Utama atau Bar")

        if nama is not None:
            menu.nama = nama.strip()
        if harga is not None:
            menu.harga = harga
        if tingkat_pedas is not None:
            menu.tingkat_pedas = tingkat_pedas
        if ukuran is not None:
            menu.ukuran = ukuran
        if resep_baru is not None:
            menu.resep = resep_baru
        if station is not None:
            menu.station = station
        self._segarkan_hpp(menu)
        self._ps.simpan_perubahan()
        return menu

    def tambah_stok(self, kode, jumlah):
        """Tambah stok (belanja/produksi baru). Return sisa stok sekarang."""
        menu = self._ps.cari_menu(kode)
        if isinstance(jumlah, bool) or not isinstance(jumlah, int) or jumlah < 1:
            raise ValueError("Jumlah tambahan stok harus bilangan bulat minimal 1")
        if menu.stok + jumlah > STOK_MAKS:
            raise ValueError(f"Stok melebihi batas {STOK_MAKS} (sisa sekarang {menu.stok})")
        sebelum = menu.stok
        menu.tambah_stok(jumlah)
        self._lapor(kode, "tambah", jumlah, sebelum)
        self._ps.simpan_perubahan()
        return menu.stok

    def koreksi_stok(self, kode, stok_baru):
        """Samakan stok sistem dengan hasil hitung fisik (stock opname)."""
        menu = self._ps.cari_menu(kode)
        if not valid_stok(stok_baru):
            raise ValueError(f"Stok harus bilangan bulat 0 - {STOK_MAKS}")
        sebelum = menu.stok
        menu.stok = stok_baru
        self._lapor(kode, "koreksi", stok_baru - sebelum, sebelum)
        self._ps.simpan_perubahan()
        return menu.stok

    def hapus(self, kode):
        self._ps.hapus_menu(kode)
