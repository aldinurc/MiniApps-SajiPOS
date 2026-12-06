from datetime import date, datetime

STATUS_DAPUR = ("Diterima", "Dimasak", "Siap")


class ItemPesanan:

    def __init__(self, menu, jumlah, harga=None, nama=None, catatan="",
                 status_dapur="Diterima", harga_modal=None, station=None):
        self.menu = menu
        self.jumlah = jumlah
        self.harga = menu.hitung_harga() if harga is None else harga
        self.nama = menu.nama if nama is None else nama
        self.catatan = catatan
        self.status_dapur = status_dapur
        self.harga_modal = menu.hpp if harga_modal is None else harga_modal
        self.station = menu.station if station is None else station

    @property
    def subtotal(self):
        return self.harga * self.jumlah

    @property
    def modal_total(self):
        return self.harga_modal * self.jumlah

    def ubah_status_dapur(self, status):
        if status not in STATUS_DAPUR:
            raise ValueError(f"Status dapur tidak valid: {status}")
        self.status_dapur = status

    def ke_dict(self):
        return {"kode": self.menu.kode, "nama": self.nama, "harga": self.harga,
                "jumlah": self.jumlah, "catatan": self.catatan,
                "status_dapur": self.status_dapur, "harga_modal": self.harga_modal,
                "station": self.station}


class Pesanan:
    STATUS_BARU = "BARU"
    STATUS_LUNAS = "LUNAS"
    STATUS_BATAL = "BATAL"

    def __init__(self, id_pesanan, nomor_meja, tanggal=None):
        self.id = id_pesanan
        self.nomor_meja = nomor_meja
        self.items = []
        self.status = self.STATUS_BARU
        self.tanggal = tanggal or date.today()
        self.waktu_bayar = None

    def tambah_item(self, menu, jumlah, catatan=""):
        self.items.append(ItemPesanan(menu, jumlah, catatan=catatan))

    @property
    def total(self):
        return sum(i.subtotal for i in self.items)

    @property
    def modal_total(self):
        return sum(i.modal_total for i in self.items)

    @property
    def status_dapur(self):
        if self.status != self.STATUS_LUNAS or not self.items:
            return "-"
        states = {i.status_dapur for i in self.items}
        if states == {"Siap"}:
            return "Siap Diantar"
        return "Diterima" if states == {"Diterima"} else "Dimasak"

    def ke_dict(self):
        return {"id": self.id, "nomor_meja": self.nomor_meja,
                "status": self.status, "tanggal": self.tanggal.isoformat(),
                "waktu_bayar": (self.waktu_bayar.isoformat(timespec="seconds")
                                if self.waktu_bayar else None),
                "items": [i.ke_dict() for i in self.items]}

    @classmethod
    def dari_dict(cls, d, cari_menu):
        p = cls(d["id"], d["nomor_meja"], date.fromisoformat(d["tanggal"]))
        p.status = d.get("status", cls.STATUS_BARU)
        if d.get("waktu_bayar"):
            p.waktu_bayar = datetime.fromisoformat(d["waktu_bayar"])
        for i in d.get("items", []):
            menu = cari_menu(i["kode"], i["nama"], i["harga"])
            p.items.append(ItemPesanan(
                menu, i["jumlah"], i["harga"], i["nama"], i.get("catatan", ""),
                i.get("status_dapur", "Diterima"), i.get("harga_modal", 0.0),
                i.get("station")))
        return p
