"""Tab Evaluasi Owner: rata-rata per jenis hari, riwayat harian, prediksi bahan & menu."""
import tkinter as tk
from datetime import timedelta
from tkinter import ttk

from gui.tema import rp
from utils.kalender import KUNCI_DATA, LABEL_KUNCI, label_tanggal

SEMUA = "Semua hari"


class EvaluasiView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.ev = app.data.evaluasi
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(1, weight=1)
        self._build_rata()
        self._build_riwayat()
        self._build_prediksi()

    @staticmethod
    def _tree(parent, kolom, tinggi=None):
        t = ttk.Treeview(parent, columns=[k[0] for k in kolom], show="headings",
                         selectmode="browse", **({"height": tinggi} if tinggi else {}))
        for c, teks, w, anchor in kolom:
            t.heading(c, text=teks)
            t.column(c, width=w, anchor=anchor)
        return t

    def _build_rata(self):
        box = ttk.LabelFrame(self, text="Rata-rata per Jenis Hari (hari yang sudah selesai)", padding=8)
        box.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 8))
        box.columnconfigure(0, weight=1)
        self.tree_rata = self._tree(box, (
            ("hari", "Jenis hari", 90, "w"), ("n", "Jumlah hari", 80, "center"),
            ("trx", "Rata2 transaksi", 110, "e"), ("omzet", "Rata2 omzet", 110, "e"),
            ("laba", "Rata2 laba kotor", 120, "e")), 2)
        self.tree_rata.grid(row=0, column=0, sticky="ew")

    def _build_riwayat(self):
        box = ttk.LabelFrame(self, text="Riwayat Harian (data/laporan.json)", padding=8)
        box.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        box.rowconfigure(1, weight=1)
        box.columnconfigure(0, weight=1)
        atas = ttk.Frame(box)
        atas.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Label(atas, text="Tampilkan:").pack(side="left")
        self.filter_var = tk.StringVar(value=SEMUA)
        self.opsi = {SEMUA: None, **{LABEL_KUNCI[k]: k for k in KUNCI_DATA}}
        cb = ttk.Combobox(atas, textvariable=self.filter_var, values=list(self.opsi),
                          state="readonly", width=12)
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.lbl_terlaris = ttk.Label(atas, text="", foreground="#7a7a7a")
        self.lbl_terlaris.pack(side="left", padx=10)
        self.tree_riwayat = self._tree(box, (
            ("tgl", "Tanggal", 90, "w"), ("hari", "Hari", 65, "w"), ("trx", "Trx", 45, "center"),
            ("omzet", "Omzet", 95, "e"), ("hpp", "HPP", 85, "e"), ("laba", "Laba kotor", 95, "e"),
            ("fc", "FC %", 50, "e")))
        self.tree_riwayat.grid(row=1, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree_riwayat.yview)
        self.tree_riwayat.configure(yscrollcommand=sb.set)
        sb.grid(row=1, column=1, sticky="ns")

    def _build_prediksi(self):
        box = ttk.LabelFrame(self, text="Prediksi Kebutuhan Besok", padding=8)
        box.grid(row=0, column=1, rowspan=2, sticky="nsew")
        box.rowconfigure(2, weight=1)
        box.rowconfigure(4, weight=1)
        box.columnconfigure(0, weight=1)
        self.lbl_besok = ttk.Label(box, text="", style="Head.TLabel")
        self.lbl_besok.grid(row=0, column=0, sticky="w")
        ttk.Label(box, text="Bahan baku").grid(row=1, column=0, sticky="w", pady=(6, 2))
        self.tree_bahan = self._tree(box, (
            ("nama", "Bahan", 100, "w"), ("rata", "Rata2", 50, "e"), ("pred", "Prediksi", 60, "e"),
            ("stok", "Sisa", 50, "e"), ("beli", "Saran beli", 65, "e")))
        self.tree_bahan.tag_configure("kurang", foreground="#c62828")
        self.tree_bahan.grid(row=2, column=0, sticky="nsew")
        ttk.Label(box, text="Menu (porsi)").grid(row=3, column=0, sticky="w", pady=(6, 2))
        self.tree_menu = self._tree(box, (
            ("nama", "Menu", 100, "w"), ("rata", "Rata2", 50, "e"), ("pred", "Prediksi", 60, "e"),
            ("stok", "Sisa", 50, "e"), ("tambah", "Saran +", 65, "e")))
        self.tree_menu.tag_configure("kurang", foreground="#c62828")
        self.tree_menu.grid(row=4, column=0, sticky="nsew")
        ttk.Label(box, justify="left", foreground="#7a7a7a", wraplength=360,
                  text="Prediksi = rata-rata pada hari sejenis (maks 8 hari terakhir) + safety stock 20%. "
                       "Bila belum ada riwayat jenis hari itu: rata-rata semua hari x pengali "
                       "(hari libur 1,4). Hari ini tidak dihitung."
                  ).grid(row=5, column=0, sticky="w", pady=(8, 0))

    def refresh(self):
        self.tree_rata.delete(*self.tree_rata.get_children())
        for k, r in self.ev.rata_rata_per_jenis_hari().items():
            self.tree_rata.insert("", "end", iid=k, values=(
                LABEL_KUNCI[k], r["jumlah_hari"], f"{r['rata_transaksi']:.1f}",
                rp(r["rata_omzet"]), rp(r["rata_laba"])))
        kunci = self.opsi[self.filter_var.get()]
        self.tree_riwayat.delete(*self.tree_riwayat.get_children())
        for i, r in enumerate(self.ev.daftar_riwayat(kunci)):
            self.tree_riwayat.insert("", "end", iid=str(i), values=(
                r["tanggal"], r["hari"], r["jumlah_transaksi"], rp(r["omzet"]), rp(r["hpp"]),
                rp(r["laba_kotor"]), r["food_cost_persen"]))
        top = self.ev.menu_terlaris(kunci, 3)
        self.lbl_terlaris.configure(text="Terlaris: " + (", ".join(
            f"{t['nama']} ({t['terjual']})" for t in top if t["terjual"]) or "-"))

        besok = self.app.data.tanggal + timedelta(days=1)
        self.lbl_besok.configure(
            text=f"{label_tanggal(besok)} ({LABEL_KUNCI[self.app.data.kunci_untuk(besok)]})")
        self.tree_bahan.delete(*self.tree_bahan.get_children())
        for p in self.ev.prediksi_bahan(besok):
            self.tree_bahan.insert("", "end", iid=p["kode"], tags=("kurang",) if p["saran_beli"] else (),
                                   values=(f"{p['nama']} ({p['satuan']})", f"{p['rata_pakai']:g}",
                                           f"{p['prediksi']:g}", f"{p['stok']:g}",
                                           f"{p['saran_beli']:g}" if p["saran_beli"] else "-"))
        self.tree_menu.delete(*self.tree_menu.get_children())
        for p in self.ev.prediksi_menu(besok):
            self.tree_menu.insert("", "end", iid=p["kode"], tags=("kurang",) if p["saran_tambah"] else (),
                                  values=(p["nama"], f"{p['rata_terjual']:g}", p["prediksi"], p["stok"],
                                          p["saran_tambah"] or "-"))
