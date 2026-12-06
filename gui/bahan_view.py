"""Tab Stok Bahan & Belanja: stok bahan baku, restock/wastage/opname, evaluasi tutup toko, PO supplier."""
import tkinter as tk
from datetime import timedelta
from tkinter import ttk, messagebox

from gui.tema import rp, pesan_error
from services.bahan_service import SATUAN


class BahanView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.bahan = app.data.bahan_svc
        self.predictor = app.data.predictor
        self.kode = None
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=3)
        self.rowconfigure(1, weight=2)
        self._build_daftar()
        self._build_form()
        self._build_po()

    @staticmethod
    def _tree(parent, kolom, tinggi=None):
        t = ttk.Treeview(parent, columns=[k[0] for k in kolom], show="headings", selectmode="browse",
                         **({"height": tinggi} if tinggi else {}))
        for c, teks, w, anchor in kolom:
            t.heading(c, text=teks)
            t.column(c, width=w, anchor=anchor)
        return t

    def _build_daftar(self):
        box = ttk.LabelFrame(self, text="Stok Bahan Baku (sisa nyata)", padding=8)
        box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.tree = self._tree(box, (
            ("kode", "Kode", 65, "w"), ("nama", "Bahan", 130, "w"), ("stok", "Sisa", 70, "e"),
            ("satuan", "Satuan", 60, "w"), ("harga", "Harga beli", 90, "e"),
            ("supplier", "Supplier", 130, "w"), ("prediksi", "Butuh besok", 85, "e"),
            ("status", "Status", 65, "center")))
        self.tree.tag_configure("kritis", foreground="#c62828")
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._pilih)
        ttk.Label(box, foreground="#7a7a7a", text="Stok bahan berkurang otomatis saat pesanan lunas "
                  "(sesuai resep). Butuh besok = prediksi + safety stock 20%.").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))

    def _build_form(self):
        f = ttk.LabelFrame(self, text="Kelola Bahan", padding=8)
        f.grid(row=0, column=1, sticky="nsew")
        f.columnconfigure(1, weight=1)
        self.info_var = tk.StringVar(value="Pilih bahan di daftar untuk restock / wastage / opname.")
        ttk.Label(f, textvariable=self.info_var, style="Head.TLabel", wraplength=330).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))
        self.jml_var, self.alasan_var, self.harga_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        ttk.Label(f, text="Jumlah").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Entry(f, textvariable=self.jml_var, justify="right").grid(row=1, column=1, sticky="ew", pady=2)
        ttk.Label(f, text="Alasan / catatan").grid(row=2, column=0, sticky="w", pady=2)
        ttk.Entry(f, textvariable=self.alasan_var).grid(row=2, column=1, sticky="ew", pady=2)
        bar = ttk.Frame(f)
        bar.grid(row=3, column=0, columnspan=2, sticky="w", pady=4)
        ttk.Button(bar, text="+ Restock", command=self.restock).pack(side="left", padx=(0, 4))
        ttk.Button(bar, text="Wastage", command=self.wastage).pack(side="left", padx=4)
        ttk.Button(bar, text="Opname (stok fisik)", command=self.opname).pack(side="left", padx=4)
        ttk.Label(f, text="Harga beli (Rp)").grid(row=4, column=0, sticky="w", pady=(8, 2))
        ttk.Entry(f, textvariable=self.harga_var, justify="right").grid(row=4, column=1, sticky="ew", pady=(8, 2))
        ttk.Button(f, text="Ubah Harga Beli (HPP ikut berubah)", command=self.ubah_harga).grid(
            row=5, column=0, columnspan=2, sticky="w")

        n = ttk.LabelFrame(f, text="Bahan Baru", padding=6)
        n.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        n.columnconfigure(1, weight=1)
        self.nv = {k: tk.StringVar() for k in ("kode", "nama", "stok", "harga")}
        self.nv["satuan"] = tk.StringVar(value=SATUAN[0])
        self.nv["supplier"] = tk.StringVar()
        for r, (label, kunci) in enumerate((("Kode", "kode"), ("Nama", "nama"), ("Stok awal", "stok"),
                                            ("Harga beli", "harga"))):
            ttk.Label(n, text=label).grid(row=r, column=0, sticky="w", pady=1)
            ttk.Entry(n, textvariable=self.nv[kunci]).grid(row=r, column=1, sticky="ew", pady=1)
        ttk.Label(n, text="Satuan").grid(row=4, column=0, sticky="w", pady=1)
        ttk.Combobox(n, textvariable=self.nv["satuan"], values=SATUAN, width=10).grid(
            row=4, column=1, sticky="w", pady=1)
        ttk.Label(n, text="Supplier").grid(row=5, column=0, sticky="w", pady=1)
        self.cb_supplier = ttk.Combobox(n, textvariable=self.nv["supplier"], state="readonly")
        self.cb_supplier.grid(row=5, column=1, sticky="ew", pady=1)
        ttk.Button(n, text="Tambah Bahan", command=self.tambah_bahan).grid(
            row=6, column=0, columnspan=2, sticky="e", pady=(4, 0))

    def _build_po(self):
        box = ttk.LabelFrame(self, text="Purchase Order ke Supplier", padding=8)
        box.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(8, 0))
        box.rowconfigure(1, weight=1)
        box.columnconfigure(0, weight=1)
        bar = ttk.Frame(box)
        bar.grid(row=0, column=0, sticky="w", pady=(0, 6))
        ttk.Button(bar, text="Evaluasi Tutup Toko Sekarang", style="Accent.TButton",
                   command=self.evaluasi_malam).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Pesan ke Supplier (kirim PO terpilih)",
                   command=self.kirim_po).pack(side="left")
        ttk.Label(bar, foreground="#7a7a7a", text="   Otomatis berjalan pukul 22.00. Laporan + alert dikirim ke WA owner."
                  ).pack(side="left")
        self.tree_po = self._tree(box, (
            ("id", "No. PO", 110, "w"), ("supplier", "Supplier", 160, "w"),
            ("item", "Item", 520, "w"), ("status", "Status", 90, "center")))
        self.tree_po.grid(row=1, column=0, sticky="nsew")

    def _pilih(self, _e=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.kode = sel[0]
        b = self.bahan.cari(self.kode)
        self.info_var.set(f"{b.kode} - {b.nama}: sisa {b.stok:g} {b.satuan}")
        self.harga_var.set(str(int(b.harga_beli)))

    def _angka(self, teks):
        try:
            return float(teks.replace(",", "."))
        except ValueError:
            raise ValueError("Jumlah harus berupa angka")

    def _aksi(self, fungsi, pesan):
        if self.kode is None:
            messagebox.showinfo("Stok Bahan", "Pilih bahan dulu.")
            return
        try:
            hasil = fungsi()
        except (ValueError, KeyError) as e:
            messagebox.showerror("Stok Bahan", pesan_error(e))
            return
        self.jml_var.set("")
        self.app.set_status(pesan.format(hasil=hasil))
        self.app.refresh_all()
        self._pilih()

    def restock(self):
        self._aksi(lambda: self.bahan.tambah_stok(self.kode, self._angka(self.jml_var.get()),
                                                  self.alasan_var.get() or "restock"),
                   f"Restock {self.kode}: sisa {{hasil:g}}.")

    def wastage(self):
        self._aksi(lambda: self.bahan.catat_wastage(self.kode, self._angka(self.jml_var.get()),
                                                    self.alasan_var.get()),
                   f"Wastage {self.kode} dicatat: sisa {{hasil:g}}.")

    def opname(self):
        self._aksi(lambda: self.bahan.stok_opname(self.kode, self._angka(self.jml_var.get())),
                   f"Stok {self.kode} dikoreksi (selisih {{hasil:+g}}).")

    def ubah_harga(self):
        self._aksi(lambda: self.bahan.ubah_bahan(self.kode, harga_beli=int(self._angka(self.harga_var.get()))),
                   f"Harga beli {self.kode} diperbarui.")

    def tambah_bahan(self):
        try:
            sup = self.nv["supplier"].get().split(" - ")[0] or None
            b = self.bahan.tambah_bahan(self.nv["kode"].get(), self.nv["nama"].get(),
                                        self.nv["satuan"].get(), self._angka(self.nv["stok"].get() or "0"),
                                        int(self._angka(self.nv["harga"].get() or "0")), sup)
        except (ValueError, KeyError) as e:
            messagebox.showerror("Bahan Baru", pesan_error(e))
            return
        for k in ("kode", "nama", "stok", "harga"):
            self.nv[k].set("")
        self.app.set_status(f"Bahan {b.nama} ({b.kode}) ditambahkan.")
        self.app.refresh_all()

    def evaluasi_malam(self):
        pos = self.app.data.evaluasi_malam()
        self.app.set_status(f"Evaluasi tutup toko selesai: {len(pos)} draft PO. Laporan dikirim ke WA owner.")
        self.app.refresh_all()

    def kirim_po(self):
        sel = self.tree_po.selection()
        if not sel:
            messagebox.showinfo("PO", "Pilih PO di daftar dulu.")
            return
        try:
            ok = self.predictor.setujui_po(sel[0])
        except (ValueError, KeyError) as e:
            messagebox.showerror("PO", pesan_error(e))
            return
        self.app.set_status(f"PO {sel[0]} " + ("terkirim ke supplier." if ok else "disetujui tapi gagal terkirim."))
        self.refresh()

    def refresh(self):
        besok = self.app.data.tanggal + timedelta(days=1)
        pred = {p["kode"]: p for p in self.predictor.prediksi_semua(besok)}
        terpilih = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for b in self.bahan.daftar():
            p = pred[b.kode]
            kritis = b.stok_kritis(p["prediksi"]) and p["prediksi"] > 0
            self.tree.insert("", "end", iid=b.kode, tags=("kritis",) if kritis else (), values=(
                b.kode, b.nama, f"{b.stok:g}", b.satuan, rp(b.harga_beli),
                b.supplier.nama if b.supplier else "-", f"{p['prediksi']:g}",
                "KRITIS" if kritis else "Aman"))
        if terpilih and self.tree.exists(terpilih[0]):
            self.tree.selection_set(terpilih[0])
        self.cb_supplier.configure(values=[f"{i} - {s.nama}" for i, s in self.bahan.daftar_supplier().items()])
        self.tree_po.delete(*self.tree_po.get_children())
        for po in self.predictor.daftar_po():
            item = ", ".join(po.label.get(k, k) + f" {j:g}" for k, j in po.item.items())
            self.tree_po.insert("", "end", iid=po.id, values=(po.id, po.supplier.nama, item, po.status))
