from .menu_item import MenuItem


class Makanan(MenuItem):
    JENIS = "Makanan"
    STATION_DEFAULT = "Dapur Utama"

    def __init__(self, kode, nama, harga, stok=0, tingkat_pedas=0, resep=None, station=None):
        super().__init__(kode, nama, harga, stok, resep, station)
        self.tingkat_pedas = tingkat_pedas

    def ke_dict(self):
        d = super().ke_dict()
        d["tingkat_pedas"] = self.tingkat_pedas
        return d

    def __str__(self):
        return super().__str__() + f" | pedas: {self.tingkat_pedas}"


class Minuman(MenuItem):
    JENIS = "Minuman"
    STATION_DEFAULT = "Bar"
    TAMBAHAN_LARGE = 3000

    def __init__(self, kode, nama, harga, stok=0, ukuran="M", resep=None, station=None):
        super().__init__(kode, nama, harga, stok, resep, station)
        self.ukuran = ukuran

    def hitung_harga(self):
        return self.harga + (self.TAMBAHAN_LARGE if self.ukuran == "L" else 0)

    def ke_dict(self):
        d = super().ke_dict()
        d["ukuran"] = self.ukuran
        return d

    def __str__(self):
        return super().__str__() + f" | ukuran: {self.ukuran}"


def menu_dari_dict(d):
    """Bangun objek Makanan / Minuman / MenuItem dari data JSON."""
    umum = {"resep": d.get("resep"), "station": d.get("station")}
    stok = d.get("stok", 0)
    if d.get("jenis") == "Makanan":
        return Makanan(d["kode"], d["nama"], d["harga"], stok,
                       tingkat_pedas=d.get("tingkat_pedas", 0), **umum)
    if d.get("jenis") == "Minuman":
        return Minuman(d["kode"], d["nama"], d["harga"], stok,
                       ukuran=d.get("ukuran", "M"), **umum)
    return MenuItem(d["kode"], d["nama"], d["harga"], stok, **umum)
