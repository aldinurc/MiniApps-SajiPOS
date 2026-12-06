"""Inventori bahan baku: Auto-Deduct dari resep, restock, wastage, dan stock opname."""
from datetime import datetime

from models import Bahan, Supplier
from utils import valid_kode, valid_nama, valid_harga, valid_jumlah_bahan

SATUAN = ("kg", "gram", "liter", "ml", "butir", "buah", "pcs", "kantong", "sdm")


class BahanService:
    """pencatat(kode, jenis, delta, stok_sebelum) dipanggil tiap stok bahan berubah
    (jenis: 'bahan_baru' | 'auto_deduct' | 'restock' | 'wastage' | 'opname'),
    dipakai untuk riwayat harian yang menjadi dasar prediksi."""

    def __init__(self, penyimpanan, pencatat=None, on_ubah=None):
        self._p = penyimpanan
        self._catat = pencatat
        self._on_ubah = on_ubah

    def daftar_supplier(self):
        return {d["id"]: Supplier.dari_dict(d) for d in self._p.muat_koleksi("supplier")}

    def muat(self):
        sup = self.daftar_supplier()
        return {d["kode"]: Bahan.dari_dict(d, sup) for d in self._p.muat_koleksi("bahan")}

    def _simpan(self, bahan):
        self._p.simpan_koleksi("bahan", [b.ke_dict() for b in bahan.values()])

    def daftar(self):
        return list(self.muat().values())

    def cari(self, kode):
        bahan = self.muat()
        if kode not in bahan:
            raise KeyError(f"Bahan '{kode}' tidak ditemukan")
        return bahan[kode]

    def biaya_satuan(self):
        """{kode: harga beli per satuan} untuk menghitung HPP."""
        return {k: b.harga_beli for k, b in self.muat().items()}

    def info_bahan(self):
        """{kode: (nama, satuan)} untuk menampilkan resep."""
        return {k: (b.nama, b.satuan) for k, b in self.muat().items()}

    def _lapor(self, kode, jenis, delta, sebelum):
        if self._catat:
            self._catat(kode, jenis, delta, sebelum)

    def _selesai(self):
        if self._on_ubah:
            self._on_ubah()

    def _log(self, kode, jenis, jumlah, catatan=""):
        self._p.simpan_koleksi("log_stok", self._p.muat_koleksi("log_stok") + [{
            "waktu": datetime.now().isoformat(timespec="seconds"), "kode": kode,
            "jenis": jenis, "jumlah": round(jumlah, 4), "catatan": catatan}])

    def tambah_bahan(self, kode, nama, satuan, stok, harga_beli, id_supplier=None):
        kode = str(kode).strip().upper()
        bahan = self.muat()
        if not valid_kode(kode):
            raise ValueError("Kode bahan 3-6 karakter huruf/angka, contoh BHN20")
        if kode in bahan:
            raise ValueError(f"Kode {kode} sudah dipakai bahan lain")
        if not valid_nama(nama):
            raise ValueError("Nama bahan wajib diisi (maksimal 30 karakter)")
        if not str(satuan).strip():
            raise ValueError("Satuan wajib diisi")
        if not valid_jumlah_bahan(stok):
            raise ValueError("Stok harus angka 0 atau lebih")
        if not valid_harga(harga_beli):
            raise ValueError("Harga beli harus bilangan bulat 1 - 10.000.000")
        supplier = self.daftar_supplier().get(id_supplier) if id_supplier else None
        if id_supplier and supplier is None:
            raise ValueError(f"Supplier {id_supplier} tidak ditemukan")
        b = Bahan(kode, nama.strip(), str(satuan).strip(), stok, harga_beli, supplier)
        self._lapor(kode, "bahan_baru", stok, 0)
        bahan[kode] = b
        self._simpan(bahan)
        self._selesai()
        return b

    def ubah_bahan(self, kode, nama=None, harga_beli=None, id_supplier=None):
        bahan = self.muat()
        b = bahan[kode] if kode in bahan else self.cari(kode)
        if nama is not None and not valid_nama(nama):
            raise ValueError("Nama bahan wajib diisi (maksimal 30 karakter)")
        if harga_beli is not None and not valid_harga(harga_beli):
            raise ValueError("Harga beli harus bilangan bulat 1 - 10.000.000")
        supplier = None
        if id_supplier:
            supplier = self.daftar_supplier().get(id_supplier)
            if supplier is None:
                raise ValueError(f"Supplier {id_supplier} tidak ditemukan")
        if nama is not None:
            b.nama = nama.strip()
        if harga_beli is not None:
            b.harga_beli = float(harga_beli)
        if id_supplier:
            b.supplier = supplier
        self._simpan(bahan)
        self._selesai()
        return b

    def potong_dari_pesanan(self, pesanan):
        """Auto-Deduct: potong stok bahan sesuai resep tiap item. Return {kode: terpotong}."""
        bahan = self.muat()
        butuh = {}
        for item in pesanan.items:
            for kode, jumlah in item.menu.kebutuhan_bahan(item.jumlah).items():
                butuh[kode] = butuh.get(kode, 0) + jumlah
        terpotong = {}
        for kode, jumlah in butuh.items():
            if kode not in bahan:
                continue
            sebelum = bahan[kode].stok
            nyata = bahan[kode].kurangi_stok(jumlah)
            terpotong[kode] = nyata
            self._lapor(kode, "auto_deduct", -nyata, sebelum)
        if terpotong:
            self._simpan(bahan)
        return terpotong

    def tambah_stok(self, kode, jumlah, catatan="restock"):
        bahan = self.muat()
        b = bahan[kode] if kode in bahan else self.cari(kode)
        if isinstance(jumlah, bool) or not isinstance(jumlah, (int, float)) or jumlah <= 0:
            raise ValueError("Jumlah restock harus angka lebih dari 0")
        sebelum = b.stok
        b.tambah_stok(jumlah)
        self._lapor(kode, "restock", jumlah, sebelum)
        self._simpan(bahan)
        self._log(kode, "restock", jumlah, catatan)
        self._selesai()
        return b.stok

    def catat_wastage(self, kode, jumlah, alasan=""):
        bahan = self.muat()
        b = bahan[kode] if kode in bahan else self.cari(kode)
        if isinstance(jumlah, bool) or not isinstance(jumlah, (int, float)) or jumlah <= 0:
            raise ValueError("Jumlah wastage harus angka lebih dari 0")
        sebelum = b.stok
        nyata = b.kurangi_stok(jumlah)
        self._lapor(kode, "wastage", -nyata, sebelum)
        self._simpan(bahan)
        self._log(kode, "wastage", -nyata, alasan)
        self._selesai()
        return b.stok

    def stok_opname(self, kode, stok_fisik):
        """Samakan stok sistem dengan hasil hitung fisik. Return selisih."""
        bahan = self.muat()
        b = bahan[kode] if kode in bahan else self.cari(kode)
        if not valid_jumlah_bahan(stok_fisik):
            raise ValueError("Stok fisik harus angka 0 atau lebih")
        sebelum = b.stok
        b.set_stok(stok_fisik)
        selisih = b.stok - sebelum
        self._lapor(kode, "opname", selisih, sebelum)
        self._simpan(bahan)
        self._log(kode, "opname", selisih, "stock opname")
        self._selesai()
        return selisih
