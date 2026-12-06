from datetime import datetime


class ShiftKasir:
    def __init__(self, id_shift, kasir, modal_awal, dibuka=None):
        self.id = id_shift
        self.kasir = kasir
        self.modal_awal = int(modal_awal)
        self.dibuka = dibuka or datetime.now()
        self.mutasi = []
        self.ditutup = None
        self.penjualan_tunai = 0
        self.uang_fisik = None

    @property
    def aktif(self):
        return self.ditutup is None

    def catat_kas(self, jenis, jumlah, catatan=""):
        if not self.aktif:
            raise ValueError("Shift sudah ditutup")
        if jenis not in ("masuk", "keluar") or jumlah <= 0:
            raise ValueError("Jenis harus 'masuk'/'keluar' dan nominal lebih dari 0")
        self.mutasi.append({"jenis": jenis, "jumlah": int(jumlah), "catatan": catatan,
                            "waktu": datetime.now().isoformat(timespec="seconds")})

    def kas_masuk(self):
        return sum(m["jumlah"] for m in self.mutasi if m["jenis"] == "masuk")

    def kas_keluar(self):
        return sum(m["jumlah"] for m in self.mutasi if m["jenis"] == "keluar")

    def uang_seharusnya(self, penjualan_tunai=None):
        tunai = self.penjualan_tunai if penjualan_tunai is None else penjualan_tunai
        return self.modal_awal + tunai + self.kas_masuk() - self.kas_keluar()

    def tutup(self, uang_fisik, penjualan_tunai):
        if not self.aktif:
            raise ValueError("Shift sudah ditutup")
        if uang_fisik < 0:
            raise ValueError("Uang fisik tidak boleh negatif")
        self.penjualan_tunai = int(penjualan_tunai)
        self.uang_fisik = int(uang_fisik)
        self.ditutup = datetime.now()

    def selisih(self):
        if self.uang_fisik is None:
            raise ValueError("Shift belum ditutup")
        return self.uang_fisik - self.uang_seharusnya()

    def ke_dict(self):
        return {"id": self.id, "kasir": self.kasir, "modal_awal": self.modal_awal,
                "dibuka": self.dibuka.isoformat(timespec="seconds"), "mutasi": self.mutasi,
                "ditutup": self.ditutup.isoformat(timespec="seconds") if self.ditutup else None,
                "penjualan_tunai": self.penjualan_tunai, "uang_fisik": self.uang_fisik}

    @classmethod
    def dari_dict(cls, d):
        s = cls(d["id"], d["kasir"], d["modal_awal"], datetime.fromisoformat(d["dibuka"]))
        s.mutasi = d.get("mutasi", [])
        s.ditutup = datetime.fromisoformat(d["ditutup"]) if d.get("ditutup") else None
        s.penjualan_tunai = d.get("penjualan_tunai", 0)
        s.uang_fisik = d.get("uang_fisik")
        return s
