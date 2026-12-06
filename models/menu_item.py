class MenuItem:
    JENIS = "Menu"
    STATION_DEFAULT = "Dapur Utama"

    def __init__(self, kode, nama, harga, stok=0, resep=None, station=None):
        self.kode = kode
        self.nama = nama
        self.harga = harga
        self.stok = stok
        self.resep = [dict(r) for r in (resep or [])]
        self.station = station or self.STATION_DEFAULT
        self.hpp = 0.0

    def hitung_harga(self):
        return self.harga

    def kurangi_stok(self, jumlah):
        if jumlah > self.stok:
            raise ValueError(f"Stok {self.nama} tidak cukup (sisa {self.stok})")
        self.stok -= jumlah

    def tambah_stok(self, jumlah):
        self.stok += jumlah

    def kebutuhan_bahan(self, porsi=1):
        """{kode_bahan: jumlah} untuk `porsi` porsi menu ini."""
        hasil = {}
        for r in self.resep:
            hasil[r["bahan"]] = hasil.get(r["bahan"], 0) + r["jumlah"] * porsi
        return hasil

    def hitung_hpp(self, biaya):
        return sum(r["jumlah"] * biaya.get(r["bahan"], 0.0) for r in self.resep)

    def perbarui_hpp(self, biaya):
        self.hpp = self.hitung_hpp(biaya)
        return self.hpp

    def margin(self):
        return self.hitung_harga() - self.hpp

    def resep_teks(self, info_bahan=None):
        """info_bahan: {kode: (nama, satuan)} supaya tampil sebagai 'Telur: 1 butir'."""
        if not self.resep:
            return "(belum ada resep)"
        baris = []
        for r in self.resep:
            nama, satuan = (info_bahan or {}).get(r["bahan"], (r["bahan"], ""))
            baris.append(f"- {nama}: {r['jumlah']:g} {satuan}".rstrip())
        return "\n".join(baris)

    def ke_dict(self):
        return {"kode": self.kode, "jenis": self.JENIS, "nama": self.nama,
                "harga": self.harga, "stok": self.stok, "station": self.station,
                "resep": [dict(r) for r in self.resep]}

    def __str__(self):
        return f"[{self.kode}] {self.nama:<18} Rp{self.hitung_harga():>8,} (stok {self.stok})"
