"""Tab Semua Pesanan (hari ini) + Live Order Tracking (Diterima -> Dimasak -> Siap Diantar)."""
from tkinter import ttk

from gui.tema import rp
from models import Pesanan


class DaftarView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        cols = ("id", "meja", "status", "dapur", "item", "total")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", selectmode="browse")
        for c, teks, w, anchor in (("id", "ID", 55, "center"), ("meja", "Meja", 60, "center"),
                                   ("status", "Status", 80, "center"),
                                   ("dapur", "Status Dapur", 110, "center"), ("item", "Item", 500, "w"),
                                   ("total", "Total (sebelum pajak)", 150, "e")):
            self.tree.heading(c, text=teks)
            self.tree.column(c, width=w, anchor=anchor)
        self.tree.tag_configure(Pesanan.STATUS_BARU, foreground="#b35c00")
        self.tree.tag_configure(Pesanan.STATUS_LUNAS, foreground="#2e7d32")
        self.tree.tag_configure(Pesanan.STATUS_BATAL, foreground="#9e9e9e")
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<Double-1>", self._buka)
        ttk.Label(self, text="Klik dua kali pesanan berstatus BARU untuk melanjutkannya di tab Kasir. "
                             "Status Dapur berubah saat koki menandai pesanan di tab Dapur.",
                  foreground="#7a7a7a").grid(row=1, column=0, sticky="w", pady=(8, 0))

    def _buka(self, _event):
        sel = self.tree.selection()
        if not sel:
            return
        p = self.app.pesanan_svc.get_pesanan(int(sel[0]))
        if p.status == Pesanan.STATUS_BARU:
            self.app.buka_di_kasir(p.nomor_meja)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for p in reversed(self.app.pesanan_svc.semua_pesanan(self.app.data.tanggal)):
            items = ", ".join(f"{i.nama} x{i.jumlah}" + (f" ({i.catatan})" if i.catatan else "")
                              for i in p.items) or "-"
            self.tree.insert("", "end", iid=str(p.id), tags=(p.status,),
                             values=(f"#{p.id}", p.nomor_meja, p.status, p.status_dapur, items, rp(p.total)))
