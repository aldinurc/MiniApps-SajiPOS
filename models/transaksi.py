from datetime import datetime


class Transaksi:
    def __init__(self, pesanan, metode, subtotal, pajak, total, bayar, waktu=None, service=0):
        self.pesanan = pesanan
        self.metode = metode
        self.subtotal = subtotal
        self.service = service
        self.pajak = pajak
        self.total = total
        self.bayar = bayar
        self.kembalian = bayar - total
        self.waktu = waktu or datetime.now()

    def struk(self):
        baris = [f"=== STRUK PESANAN #{self.pesanan.id} (Meja {self.pesanan.nomor_meja}) ==="]
        for i in self.pesanan.items:
            baris.append(f"{i.nama:<18} x{i.jumlah:<3} Rp{i.subtotal:>9,}")
            if i.catatan:
                baris.append(f"   catatan: {i.catatan}")
        baris += [
            f"Subtotal : Rp{self.subtotal:,}",
            f"Service  : Rp{self.service:,}",
            f"Pajak 10%: Rp{self.pajak:,}",
            f"TOTAL    : Rp{self.total:,}",
            f"Bayar ({self.metode}): Rp{self.bayar:,}",
            f"Kembali  : Rp{self.kembalian:,}",
            self.waktu.strftime("%d-%m-%Y %H:%M:%S"),
        ]
        return "\n".join(baris)

    def ke_dict(self):
        return {"id_pesanan": self.pesanan.id, "metode": self.metode,
                "subtotal": self.subtotal, "service": self.service, "pajak": self.pajak,
                "total": self.total, "bayar": self.bayar, "kembalian": self.kembalian,
                "waktu": self.waktu.isoformat(timespec="seconds")}

    @classmethod
    def dari_dict(cls, d, pesanan):
        return cls(pesanan, d["metode"], d["subtotal"], d["pajak"], d["total"], d["bayar"],
                   datetime.fromisoformat(d["waktu"]), d.get("service", 0))
