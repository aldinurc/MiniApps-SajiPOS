import tkinter as tk
from tkinter import ttk, messagebox

from gui.dialog import BayarDialog
from gui.tema import MEJA_DIPILIH, MEJA_WARNA, rp, pesan_error
from models import Makanan, Minuman
from services.pembayaran_service import PAJAK, SERVICE, hitung_tagihan
from utils.qr_generator import qr_tersedia, simpan_qr, url_pesan_meja

KOLOM_MEJA = 5


class KasirView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.pesanan_svc = app.pesanan_svc
        self.kasir = app.kasir
        self.meja_svc = app.data.meja_svc
        self.meja_dipilih = None
        self.meja_label = {}

        self.columnconfigure(0, weight=0)
        self.columnconfigure(1, weight=3)
        self.columnconfigure(2, weight=2)
        self.rowconfigure(0, weight=1)
        self._build_panel_meja()
        self._build_panel_menu()
        self._build_panel_pesanan()

    def _build_panel_meja(self):
        box = ttk.LabelFrame(self, text="1. Pilih Meja", padding=10)
        box.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        grid = tk.Frame(box, bg=self.app.bg)
        grid.pack()
        for n in sorted(self.meja_svc.status_semua()):
            lbl = tk.Label(grid, text=str(n), width=4, height=1, bd=1, relief="solid",
                           cursor="hand2", font=self.app.fonts.meja, pady=6)
            lbl.grid(row=(n - 1) // KOLOM_MEJA, column=(n - 1) % KOLOM_MEJA, padx=2, pady=2)
            lbl.bind("<Button-1>", lambda e, nomor=n: self.pilih_meja(nomor))
            self.meja_label[n] = lbl

        legend = tk.Frame(box, bg=self.app.bg)
        legend.pack(pady=(10, 0), anchor="w")
        for teks, (bg, fg) in list(MEJA_WARNA.items()) + [("Dipilih", MEJA_DIPILIH)]:
            kotak = tk.Frame(legend, bg=self.app.bg)
            kotak.pack(anchor="w")
            tk.Label(kotak, text="  ", bg=bg, bd=1, relief="solid").pack(side="left")
            tk.Label(kotak, text=teks, bg=self.app.bg).pack(side="left", padx=(3, 10))

    def _build_panel_menu(self):
        box = ttk.LabelFrame(self, text="2. Menu & Tambah Pesanan", padding=10)
        box.grid(row=0, column=1, sticky="nsew", padx=4)
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)

        cols = ("kode", "nama", "harga", "stok", "ket")
        self.tree_menu = ttk.Treeview(box, columns=cols, show="headings", selectmode="browse")
        for c, teks, w, anchor in (("kode", "Kode", 70, "w"), ("nama", "Nama Menu", 170, "w"),
                                   ("harga", "Harga", 100, "e"), ("stok", "Sisa Stok", 75, "center"),
                                   ("ket", "Keterangan", 100, "w")):
            self.tree_menu.heading(c, text=teks)
            self.tree_menu.column(c, width=w, anchor=anchor)
        self.tree_menu.tag_configure("menipis", foreground="#c62828")
        self.tree_menu.tag_configure("habis", foreground="#9e9e9e")
        self.tree_menu.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree_menu.yview)
        self.tree_menu.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree_menu.bind("<Double-1>", lambda e: self.tambah_item())

        aksi = ttk.Frame(box)
        aksi.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Label(aksi, text="Jumlah:").pack(side="left")
        self.jumlah_var = tk.StringVar(value="1")
        ttk.Spinbox(aksi, from_=1, to=99, width=5, textvariable=self.jumlah_var).pack(
            side="left", padx=(6, 12))
        ttk.Label(aksi, text="Catatan:").pack(side="left")
        self.catatan_var = tk.StringVar()
        ttk.Entry(aksi, textvariable=self.catatan_var, width=22).pack(side="left", padx=(6, 12))
        self.btn_tambah = ttk.Button(aksi, text="+ Tambah ke Pesanan",
                                     style="Accent.TButton", command=self.tambah_item)
        self.btn_tambah.pack(side="left")
        ttk.Label(box, text="Tip: klik dua kali pada menu untuk menambah cepat. "
                            "Catatan = modifier menu (mis. tanpa pedas).",
                  foreground="#7a7a7a").grid(row=2, column=0, columnspan=2,
                                             sticky="w", pady=(8, 0))

    def _build_panel_pesanan(self):
        box = ttk.LabelFrame(self, text="3. Pesanan Saat Ini", padding=10)
        box.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        box.rowconfigure(1, weight=1)
        box.columnconfigure(0, weight=1)

        self.lbl_pesanan = ttk.Label(box, text="", style="Head.TLabel")
        self.lbl_pesanan.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))

        cols = ("menu", "qty", "catatan", "sub")
        self.tree_pesanan = ttk.Treeview(box, columns=cols, show="headings", selectmode="none")
        for c, teks, w, anchor in (("menu", "Menu", 120, "w"), ("qty", "Qty", 40, "center"),
                                   ("catatan", "Catatan", 90, "w"), ("sub", "Subtotal", 90, "e")):
            self.tree_pesanan.heading(c, text=teks)
            self.tree_pesanan.column(c, width=w, anchor=anchor)
        self.tree_pesanan.grid(row=1, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree_pesanan.yview)
        self.tree_pesanan.configure(yscrollcommand=sb.set)
        sb.grid(row=1, column=1, sticky="ns")

        tot = ttk.Frame(box)
        tot.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        tot.columnconfigure(1, weight=1)
        self.var_sub = tk.StringVar(value=rp(0))
        self.var_service = tk.StringVar(value=rp(0))
        self.var_pajak = tk.StringVar(value=rp(0))
        self.var_total = tk.StringVar(value=rp(0))
        for i, (teks, var) in enumerate((("Subtotal", self.var_sub),
                                         (f"Service {int(SERVICE * 100)}%", self.var_service),
                                         (f"Pajak {int(PAJAK * 100)}%", self.var_pajak))):
            ttk.Label(tot, text=teks).grid(row=i, column=0, sticky="w")
            ttk.Label(tot, textvariable=var).grid(row=i, column=1, sticky="e")
        ttk.Label(tot, text="TOTAL", style="Head.TLabel").grid(
            row=3, column=0, sticky="w", pady=(6, 0))
        ttk.Label(tot, textvariable=self.var_total, style="Total.TLabel").grid(
            row=3, column=1, sticky="e", pady=(6, 0))

        tombol = ttk.Frame(box)
        tombol.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        tombol.columnconfigure(0, weight=1)
        tombol.columnconfigure(1, weight=1)
        self.btn_bayar = ttk.Button(tombol, text="Bayar", style="Accent.TButton",
                                    command=self.buka_pembayaran)
        self.btn_bayar.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.btn_batal = ttk.Button(tombol, text="Batalkan Pesanan", style="Danger.TButton",
                                    command=self.batalkan_pesanan)
        self.btn_batal.grid(row=0, column=1, sticky="ew", padx=(4, 0))
        self.btn_qr = ttk.Button(tombol, text="QR Meja (pesan bersama)", command=self.tampilkan_qr_meja)
        self.btn_qr.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))

    def pilih_meja(self, nomor):
        self.meja_dipilih = nomor
        induk = self.meja_svc.get(nomor).gabung_ke
        if induk:
            self.app.set_status(f"Meja {nomor} digabung ke meja {induk} - pesanan memakai meja {induk}.")
        aktif = self.kasir.pesanan_aktif(nomor)
        if induk:
            pass
        elif aktif:
            self.app.set_status(f"Meja {nomor} dipilih - melanjutkan pesanan "
                                f"#{aktif.id}. Silakan tambah menu.")
        else:
            self.app.set_status(f"Meja {nomor} dipilih - pilih menu untuk memulai pesanan baru.")
        self.app.refresh_all()

    def tambah_item(self):
        if self.meja_dipilih is None:
            messagebox.showwarning("Pilih meja", "Pilih nomor meja terlebih dahulu.")
            return
        sel = self.tree_menu.selection()
        if not sel:
            messagebox.showwarning("Pilih menu", "Pilih menu yang ingin ditambahkan.")
            return
        try:
            jumlah = int(self.jumlah_var.get())
        except ValueError:
            messagebox.showerror("Gagal", "Jumlah harus berupa angka")
            return

        kode = sel[0]
        try:
            pesanan = self.kasir.tambah_ke_meja(self.meja_dipilih, kode, jumlah,
                                                self.catatan_var.get())
        except (ValueError, KeyError) as e:
            messagebox.showerror("Gagal", pesan_error(e))
            return

        nama = self.pesanan_svc.cari_menu(kode).nama
        self.app.set_status(f"{nama} x{jumlah} ditambahkan ke pesanan "
                            f"#{pesanan.id} (Meja {pesanan.nomor_meja}).")
        self.jumlah_var.set("1")
        self.catatan_var.set("")
        self.app.refresh_all()

    def tampilkan_qr_meja(self):
        if self.meja_dipilih is None:
            messagebox.showwarning("Pilih meja", "Pilih nomor meja terlebih dahulu.")
            return
        url = url_pesan_meja(self.meja_dipilih)
        path = self.app.qr_dir / f"meja_{self.meja_dipilih}.png"
        tersimpan = qr_tersedia() and simpan_qr(url, str(path))
        messagebox.showinfo(
            "QR Meja",
            f"Tautan pesan bersama meja {self.meja_dipilih}:\n{url}\n\n"
            + (f"Gambar QR: {path}" if tersimpan else "Pasang 'qrcode[pil]' untuk membuat gambar QR.")
            + "\n\n(Simulasi: pemesanan real-time dari banyak HP butuh server web. "
              "Di sini semua item satu meja masuk ke satu keranjang yang sama.)")

    def buka_pembayaran(self):
        p = self._pesanan_aktif()
        if p is None or not p.items:
            messagebox.showwarning("Belum ada pesanan",
                                   "Tambahkan minimal satu menu sebelum membayar.")
            return
        BayarDialog(self.app, p)

    def selesai_bayar(self):
        self.meja_dipilih = None

    def batalkan_pesanan(self):
        p = self._pesanan_aktif()
        if p is None:
            messagebox.showwarning("Belum ada pesanan", "Tidak ada pesanan aktif di meja ini.")
            return
        if not messagebox.askyesno("Batalkan pesanan",
                                   f"Batalkan pesanan #{p.id} (Meja {p.nomor_meja})?\n"
                                   "Stok menu akan dikembalikan."):
            return
        try:
            self.pesanan_svc.batalkan(p.id)
        except (ValueError, KeyError) as e:
            messagebox.showerror("Gagal", pesan_error(e))
            return
        self.app.set_status(f"Pesanan #{p.id} dibatalkan, stok dikembalikan.")
        self.app.refresh_all()

    def _pesanan_aktif(self):
        if self.meja_dipilih is None:
            return None
        return self.kasir.pesanan_aktif(self.meja_dipilih)

    def refresh(self):
        self.refresh_meja()
        self.refresh_menu()
        self.refresh_pesanan()

    def refresh_meja(self):
        status = self.meja_svc.status_semua()
        for n, lbl in self.meja_label.items():
            bg, fg = MEJA_DIPILIH if n == self.meja_dipilih else MEJA_WARNA[status[n]]
            lbl.configure(bg=bg, fg=fg)

    def refresh_menu(self):
        terpilih = self.tree_menu.selection()
        self.tree_menu.delete(*self.tree_menu.get_children())
        for m in self.pesanan_svc.daftar_menu():
            if isinstance(m, Makanan):
                ket = f"Pedas: {m.tingkat_pedas}"
            elif isinstance(m, Minuman):
                ket = f"Ukuran {m.ukuran}"
            else:
                ket = "-"
            tag = ()
            if m.stok == 0:
                tag = ("habis",)
            elif m.stok <= 5:
                tag = ("menipis",)
            self.tree_menu.insert("", "end", iid=m.kode, tags=tag,
                                  values=(m.kode, m.nama, rp(m.hitung_harga()), m.stok, ket))
        if terpilih and self.tree_menu.exists(terpilih[0]):
            self.tree_menu.selection_set(terpilih[0])

    def refresh_pesanan(self):
        self.tree_pesanan.delete(*self.tree_pesanan.get_children())
        if self.meja_dipilih is None:
            self.lbl_pesanan.configure(text="Belum ada meja dipilih")
            p = None
        else:
            p = self.kasir.pesanan_aktif(self.meja_dipilih)
            if p:
                self.lbl_pesanan.configure(text=f"Meja {self.meja_dipilih}  -  Pesanan #{p.id}")
            else:
                self.lbl_pesanan.configure(text=f"Meja {self.meja_dipilih}  -  Pesanan baru")

        subtotal = p.total if p else 0
        service, pajak, total = hitung_tagihan(subtotal)
        if p:
            for i in p.items:
                self.tree_pesanan.insert("", "end",
                                         values=(i.nama, i.jumlah, i.catatan, rp(i.subtotal)))
        self.var_sub.set(rp(subtotal))
        self.var_service.set(rp(service))
        self.var_pajak.set(rp(pajak))
        self.var_total.set(rp(total))

        ada_item = bool(p and p.items)
        self.btn_bayar.state(["!disabled"] if ada_item else ["disabled"])
        self.btn_batal.state(["!disabled"] if p else ["disabled"])
        self.btn_tambah.state(["!disabled"] if self.meja_dipilih is not None else ["disabled"])
