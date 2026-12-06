"""Baca/tulis semua file JSON di folder data/.

    menu.json              satu menu untuk semua hari (harga, resep BOM, SISA stok porsi)
    bahan.json             bahan baku: satuan, sisa stok, harga beli, supplier
    supplier.json          kontak & nomor WhatsApp supplier
    meja.json              denah meja & statusnya
    hari_ini.json          pesanan & transaksi hari berjalan (+ pelacak stok hari itu)
    arsip/<tanggal>.json   salinan pesanan & transaksi hari yang sudah lewat
    hari_biasa.json        riwayat harian Senin-Jumat (untuk prediksi)
    hari_libur.json        riwayat harian Sabtu, Minggu & tanggal merah (untuk prediksi);
                           juga berisi daftar tanggal merah / libur nasional
    laporan.json           laporan harian owner (omzet, HPP, laba kotor, tutup toko)
    log_stok.json          mutasi stok bahan manual (restock, wastage, opname)
    purchase_order.json    PO ke supplier
    shift_kasir.json       modal laci, kas masuk/keluar, dan tutup shift
"""
import json
import os
from pathlib import Path

from utils.kalender import KUNCI_DATA, KUNCI_LAMA, LABEL_KUNCI, NAMA_FILE, nama_hari
from datetime import date

FOLDER_DEFAULT = Path(__file__).resolve().parent.parent / "data"
FILE_HARI_INI = "hari_ini.json"
FOLDER_ARSIP = "arsip"

KOLEKSI = {
    "menu": ("menu.json", "menu"),
    "bahan": ("bahan.json", "bahan"),
    "supplier": ("supplier.json", "supplier"),
    "meja": ("meja.json", "meja"),
    "laporan": ("laporan.json", "laporan"),
    "log_stok": ("log_stok.json", "log"),
    "purchase_order": ("purchase_order.json", "purchase_order"),
    "shift": ("shift_kasir.json", "shift"),
}


class PenyimpananError(Exception):
    pass


class PenyimpananJSON:
    def __init__(self, folder=FOLDER_DEFAULT):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _baca(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            raise PenyimpananError(f"{Path(path).name} rusak (bukan JSON valid): {e}") from e

    @staticmethod
    def _tulis(path, data):
        """Tulis atomik: ke file sementara dulu, baru ditukar, supaya aman saat crash."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, path)

    def ada_koleksi(self, nama):
        return (self.folder / KOLEKSI[nama][0]).exists()

    def muat_koleksi(self, nama):
        file, kunci = KOLEKSI[nama]
        path = self.folder / file
        return self._baca(path).get(kunci, []) if path.exists() else []

    def simpan_koleksi(self, nama, daftar):
        file, kunci = KOLEKSI[nama]
        self._tulis(self.folder / file, {kunci: daftar})

    def muat_hari_ini(self):
        path = self.folder / FILE_HARI_INI
        return self._baca(path) if path.exists() else {}

    def simpan_hari_ini(self, data):
        self._tulis(self.folder / FILE_HARI_INI, data)

    def arsipkan(self, tanggal, data):
        self._tulis(self.folder / FOLDER_ARSIP / f"{tanggal.isoformat()}.json", data)

    def _path_riwayat(self, kunci):
        if kunci not in KUNCI_DATA:
            raise ValueError(f"Kunci data tidak dikenal: {kunci}")
        return self.folder / f"{NAMA_FILE[kunci]}.json"

    def ada_riwayat(self, kunci):
        return self._path_riwayat(kunci).exists()

    def muat_riwayat(self, kunci):
        return self._baca(self._path_riwayat(kunci))

    def simpan_riwayat(self, kunci, data):
        self._tulis(self._path_riwayat(kunci), data)

    def muat_libur(self):
        """-> {'YYYY-MM-DD': keterangan}. File tidak ada -> {} (Sabtu & Minggu tetap hari libur)."""
        if not self.ada_riwayat("hari_libur"):
            return {}
        isi = self.muat_riwayat("hari_libur")
        cuti_ikut = isi.get("cuti_bersama_ikut_holiday", True)
        hasil = {}
        for item in isi.get("daftar", []):
            if item.get("jenis") == "Cuti Bersama" and not cuti_ikut:
                continue
            hasil[item["tanggal"]] = item.get("keterangan", "Libur")
        return hasil

    def migrasi_format_lama(self):
        """Gabungkan senin..jumat -> hari_biasa.json dan sabtu + holiday -> hari_libur.json.

        Aman dipanggil berulang: tidak berbuat apa-apa bila tidak ada data format lama.
        Entri riwayat & laporan lama diberi jenis_hari baru; file lama dihapus setelah
        file baru berhasil ditulis. Return True bila ada yang dimigrasi.
        """
        file_lama = {k: self.folder / f"{k}.json" for k in KUNCI_LAMA if k != "holiday"}
        file_lama = {k: p for k, p in file_lama.items() if p.exists()}
        path_libur = self.folder / "hari_libur.json"
        libur = self._baca(path_libur) if path_libur.exists() else None
        libur_lama = bool(libur) and libur.get("jenis_hari") == "holiday"
        if not file_lama and not libur_lama:
            return False

        dasar = {"hari_biasa": {}, "hari_libur": libur or {}}
        path_biasa = self.folder / "hari_biasa.json"
        if path_biasa.exists():
            dasar["hari_biasa"] = self._baca(path_biasa)
        riwayat = {k: list(dasar[k].get("riwayat", [])) for k in dasar}
        for k, p in file_lama.items():
            riwayat[KUNCI_LAMA[k]] += self._baca(p).get("riwayat", [])
        for kunci, data in dasar.items():
            per_tanggal = {}
            for r in riwayat[kunci]:
                r = dict(r, jenis_hari=kunci, hari=nama_hari(date.fromisoformat(r["tanggal"])))
                per_tanggal[r["tanggal"]] = r
            data.update({"jenis_hari": kunci, "hari": LABEL_KUNCI[kunci],
                         "riwayat": [per_tanggal[t] for t in sorted(per_tanggal)]})
            self._tulis(self.folder / f"{NAMA_FILE[kunci]}.json", data)
        if self.ada_koleksi("laporan"):
            daftar = self.muat_koleksi("laporan")
            for r in daftar:
                r["jenis_hari"] = KUNCI_LAMA.get(r.get("jenis_hari"), r.get("jenis_hari"))
            self.simpan_koleksi("laporan", daftar)
        for p in file_lama.values():
            p.unlink()
        return True
