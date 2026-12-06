"""Entitas bahan baku & supplier."""


class Supplier:
    def __init__(self, id_supplier, nama, whatsapp):
        self.id = id_supplier
        self.nama = nama
        self.whatsapp = whatsapp

    def ke_dict(self):
        return {"id": self.id, "nama": self.nama, "whatsapp": self.whatsapp}

    @classmethod
    def dari_dict(cls, d):
        return cls(d["id"], d["nama"], d["whatsapp"])


class Bahan:
    def __init__(self, kode, nama, satuan, stok, harga_beli, supplier=None):
        self.kode = kode
        self.nama = nama
        self.satuan = satuan
        self.stok = float(stok)
        self.harga_beli = float(harga_beli)
        self.supplier = supplier

    def kurangi_stok(self, jumlah):
        """Kurangi stok; tidak pernah negatif. Return jumlah yang benar-benar terpotong."""
        if jumlah < 0:
            raise ValueError("Jumlah pemotongan tidak boleh negatif")
        terpotong = min(jumlah, self.stok)
        self.stok -= terpotong
        return terpotong

    def tambah_stok(self, jumlah):
        if jumlah <= 0:
            raise ValueError("Jumlah penambahan harus lebih dari 0")
        self.stok += jumlah

    def set_stok(self, stok):
        if stok < 0:
            raise ValueError("Stok tidak boleh negatif")
        self.stok = float(stok)

    def stok_kritis(self, kebutuhan):
        return self.stok < kebutuhan

    def ke_dict(self):
        return {"kode": self.kode, "nama": self.nama, "satuan": self.satuan,
                "stok": round(self.stok, 4), "harga_beli": self.harga_beli,
                "id_supplier": self.supplier.id if self.supplier else None}

    @classmethod
    def dari_dict(cls, d, daftar_supplier=None):
        return cls(d["kode"], d["nama"], d["satuan"], d["stok"], d["harga_beli"],
                   (daftar_supplier or {}).get(d.get("id_supplier")))
