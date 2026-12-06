"""Entitas PurchaseOrder: draft PO otomatis dan teks pesan untuk supplier."""
from datetime import datetime


class PurchaseOrder:
    def __init__(self, id_po, supplier, item, label=None, dibuat=None, status="draft"):
        self.id = id_po
        self.supplier = supplier
        self.item = dict(item)
        self.label = dict(label or {})
        self.dibuat = dibuat or datetime.now()
        self.status = status

    def setujui(self):
        if self.status != "draft":
            raise ValueError(f"PO berstatus {self.status}, tidak bisa disetujui")
        self.status = "disetujui"

    def tandai_terkirim(self):
        self.status = "terkirim"

    def teks_whatsapp(self):
        baris = [f"Halo {self.supplier.nama}, kami dari Resto Terpadu ingin memesan:"]
        for kode, jumlah in self.item.items():
            baris.append(f"- {self.label.get(kode, kode)}: {jumlah:g}")
        baris += [f"No. PO: {self.id}",
                  "Mohon konfirmasi ketersediaan & jadwal kirim. Terima kasih."]
        return "\n".join(baris)

    def ke_dict(self):
        return {"id": self.id, "dibuat": self.dibuat.isoformat(timespec="seconds"),
                "status": self.status, "id_supplier": self.supplier.id,
                "item": self.item, "label": self.label}

    @classmethod
    def dari_dict(cls, d, daftar_supplier):
        return cls(d["id"], daftar_supplier[d["id_supplier"]], d["item"], d.get("label"),
                   datetime.fromisoformat(d["dibuat"]), d.get("status", "draft"))
