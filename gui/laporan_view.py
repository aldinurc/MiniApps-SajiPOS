"""Tab Laporan Owner (hari ini): omzet, Food Cost (HPP), laba kotor, Menu Engineering Matrix."""
import tkinter as tk
from tkinter import ttk

from gui.tema import rp
from services.laporan_service import LaporanService


class LaporanView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.data = app.data
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)

        kartu = ttk.Frame(self)
        kartu.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.var = {}
        for i, (kunci, judul) in enumerate((("omzet", "Omzet"), ("hpp", "HPP (Food Cost)"),
                                            ("laba", "Laba Kotor"), ("fc", "Food Cost %"),
                                            ("trx", "Transaksi"), ("diterima", "Total Diterima"))):
            f = ttk.LabelFrame(kartu, text=judul, padding=8)
            f.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            kartu.columnconfigure(i, weight=1)
            self.var[kunci] = tk.StringVar(value="-")
            ttk.Label(f, textvariable=self.var[kunci], style="Total.TLabel").pack()

        kiri = ttk.LabelFrame(self, text="Transaksi Hari Ini", padding=8)
        kiri.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        kiri.rowconfigure(0, weight=1)
        kiri.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(kiri, columns=("waktu", "id", "meja", "metode", "subtotal", "service",
                                                "pajak", "total"), show="headings", selectmode="browse")
        for c, teks, w, anchor in (("waktu", "Waktu", 130, "w"), ("id", "Pesanan", 65, "center"),
                                   ("meja", "Meja", 50, "center"), ("metode", "Metode", 80, "center"),
                                   ("subtotal", "Subtotal", 95, "e"), ("service", "Service", 80, "e"),
                                   ("pajak", "Pajak", 80, "e"), ("total", "Total", 95, "e")):
            self.tree.heading(c, text=teks)
            self.tree.column(c, width=w, anchor=anchor)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(kiri, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns")

        kanan = ttk.LabelFrame(self, text="Menu Engineering Matrix", padding=8)
        kanan.grid(row=1, column=1, sticky="nsew")
        kanan.rowconfigure(0, weight=1)
        kanan.columnconfigure(0, weight=1)
        self.tree_matrix = ttk.Treeview(kanan, columns=("nama", "terjual", "margin", "kategori"),
                                        show="headings", selectmode="browse")
        for c, teks, w, anchor in (("nama", "Menu", 130, "w"), ("terjual", "Terjual", 60, "center"),
                                   ("margin", "Margin/porsi", 90, "e"), ("kategori", "Kategori", 85, "center")):
            self.tree_matrix.heading(c, text=teks)
            self.tree_matrix.column(c, width=w, anchor=anchor)
        self.tree_matrix.tag_configure("Star", foreground="#2e7d32")
        self.tree_matrix.tag_configure("Dog", foreground="#9e9e9e")
        self.tree_matrix.grid(row=0, column=0, sticky="nsew")
        ttk.Label(kanan, foreground="#7a7a7a", wraplength=340, justify="left",
                  text="Star = laris & margin tinggi, Plowhorse = laris tapi margin rendah, "
                       "Puzzle = margin tinggi tapi kurang laris, Dog = keduanya rendah. "
                       "Popularitas dari seluruh riwayat penjualan."
                  ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        bawah = ttk.Frame(self)
        bawah.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Button(bawah, text="Kirim Laporan ke WA Owner", style="Accent.TButton",
                   command=self.kirim).pack(side="left")
        ttk.Label(bawah, foreground="#7a7a7a",
                  text="   Laporan harian juga tersimpan otomatis di data/laporan.json").pack(side="left")

    def kirim(self):
        teks = LaporanService.teks_tutup_toko(self.data.laporan_hari_ini())
        ok = self.data.notifier.kirim_pesan(self.data.telepon_owner, teks)
        self.app.set_status("Laporan dikirim ke WA owner." if ok else "Laporan gagal dikirim.")

    def refresh(self):
        lap = self.data.laporan_hari_ini()
        self.var["omzet"].set(rp(lap["omzet"]))
        self.var["hpp"].set(rp(lap["hpp"]))
        self.var["laba"].set(rp(lap["laba_kotor"]))
        self.var["fc"].set(f"{lap['food_cost_persen']}%")
        self.var["trx"].set(str(lap["jumlah_transaksi"]))
        self.var["diterima"].set(rp(lap["total_diterima"]))
        self.tree.delete(*self.tree.get_children())
        for t in reversed(self.app.bayar_svc.riwayat(self.data.tanggal)):
            self.tree.insert("", "end", values=(
                t.waktu.strftime("%d-%m-%Y %H:%M:%S"), f"#{t.pesanan.id}", t.pesanan.nomor_meja, t.metode,
                rp(t.subtotal), rp(t.service), rp(t.pajak), rp(t.total)))
        self.tree_matrix.delete(*self.tree_matrix.get_children())
        for b in self.data.laporan_svc.get_menu_engineering_matrix():
            self.tree_matrix.insert("", "end", iid=b["kode"], tags=(b["kategori"],),
                                    values=(b["nama"], b["terjual"], rp(b["margin"]), b["kategori"]))
