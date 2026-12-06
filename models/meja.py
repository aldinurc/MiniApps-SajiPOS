"""Entitas Meja: status denah, gabung meja, pindah meja (tanpa reservasi)."""


class Meja:
    KOSONG = "Kosong"
    TERISI = "Terisi"
    DIMASAK = "Dimasak"
    BELUM_BAYAR = "Belum Bayar"
    STATUS = (KOSONG, TERISI, DIMASAK, BELUM_BAYAR)

    def __init__(self, nomor, status=KOSONG, id_pesanan=None, gabung_ke=None, gabungan=None):
        self.nomor = nomor
        self.status = status
        self.id_pesanan = id_pesanan
        self.gabung_ke = gabung_ke
        self.gabungan = list(gabungan or [])

    def atur_status(self, status):
        if status not in self.STATUS:
            raise ValueError(f"Status meja tidak valid: {status}")
        self.status = status

    def tandai_terisi(self):
        if self.status != self.KOSONG:
            raise ValueError(f"Meja {self.nomor} sedang tidak kosong")
        self.status = self.TERISI

    def pasang_pesanan(self, id_pesanan):
        """Pesanan dibuat tetapi belum dibayar."""
        self.id_pesanan = id_pesanan
        self.status = self.BELUM_BAYAR

    def kosongkan(self):
        self.status = self.KOSONG
        self.id_pesanan = None
        self.gabung_ke = None
        self.gabungan = []

    def pindah_ke(self, tujuan):
        if self.status == self.KOSONG:
            raise ValueError(f"Meja {self.nomor} kosong, tidak ada yang dipindah")
        if tujuan.status != self.KOSONG:
            raise ValueError(f"Meja tujuan {tujuan.nomor} tidak kosong")
        tujuan.status, tujuan.id_pesanan = self.status, self.id_pesanan
        tujuan.gabungan = list(self.gabungan)
        self.kosongkan()

    def gabung(self, lain):
        """Gabungkan meja kosong lain ke meja ini (meja ini jadi induk)."""
        if self.status == self.KOSONG:
            raise ValueError("Meja induk harus sedang terisi")
        if lain.status != self.KOSONG:
            raise ValueError(f"Meja {lain.nomor} harus kosong untuk digabung")
        lain.status, lain.id_pesanan, lain.gabung_ke = self.status, self.id_pesanan, self.nomor
        self.gabungan.append(lain.nomor)

    def ke_dict(self):
        return {"nomor": self.nomor, "status": self.status, "id_pesanan": self.id_pesanan,
                "gabung_ke": self.gabung_ke, "gabungan": self.gabungan}

    @classmethod
    def dari_dict(cls, d):
        return cls(d["nomor"], d.get("status", cls.KOSONG), d.get("id_pesanan"),
                   d.get("gabung_ke"), d.get("gabungan"))
