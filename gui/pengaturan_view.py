"""Tab Pengaturan Menu (owner): satu menu untuk semua hari.

Tambah / ubah / hapus menu, harga, station, resep digital (BOM, dari daftar bahan baku),
dan kelola stok porsi:
    - Tambah stok  : stok bertambah (belanja / produksi baru)
    - Koreksi stok : samakan dengan hasil hitung fisik (stock opname)
Stok yang tampil selalu SISA stok nyata dan berlanjut antar hari.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from gui.tema import rp, pesan_error
from models import Makanan, Minuman
from utils.validasi import JENIS_MENU, STATION, UKURAN_MINUMAN


class PengaturanView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.svc = app.data.menu_svc
        self.bahan_svc = app.data.bahan_svc
        self.kode_edit = None
        self._resep = []
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)
        self._build_daftar()
        self._build_form()
        self.menu_baru()

    def _build_daftar(self):
        box = ttk.LabelFrame(self, text="Daftar Menu (berlaku untuk semua hari)", padding=10)
        box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        cols = ("kode", "jenis", "nama", "harga", "hpp", "stok", "station")
        self.tree = ttk.Treeview(box, columns=cols, show="headings", selectmode="browse")
        for c, teks, w, anchor in (("kode", "Kode", 60, "w"), ("jenis", "Jenis", 70, "w"),
                                   ("nama", "Nama", 130, "w"), ("harga", "Harga", 85, "e"),
                                   ("hpp", "HPP", 80, "e"), ("stok", "Sisa", 50, "center"),
                                   ("station", "Station", 90, "w")):
            self.tree.heading(c, text=teks)
            self.tree.column(c, width=w, anchor=anchor)
        self.tree.tag_configure("menipis", foreground="#c62828")
        self.tree.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.grid(row=0, column=1, sticky="ns")
        self.tree.bind("<<TreeviewSelect>>", self._pilih)
        ttk.Label(box, text="Sisa stok berkurang karena penjualan dan tidak di-reset tiap hari.\n"
                            "Perubahan harga tidak mengubah pesanan yang sudah dibuat.",
                  foreground="#7a7a7a").grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))

    def _build_form(self):
        self.form = ttk.LabelFrame(self, text="", padding=10)
        self.form.grid(row=0, column=1, sticky="nsew")
        f = self.form
        f.columnconfigure(1, weight=1)

        self.jenis_var = tk.StringVar(value=JENIS_MENU[0])
        self.kode_var = tk.StringVar()
        self.nama_var = tk.StringVar()
        self.harga_var = tk.StringVar()
        self.stok_var = tk.StringVar()
        self.pedas_var = tk.StringVar(value="0")
        self.ukuran_var = tk.StringVar(value="M")
        self.station_var = tk.StringVar(value=STATION[0])
        self.jml_stok_var = tk.StringVar()

        r = 0
        ttk.Label(f, text="Jenis").grid(row=r, column=0, sticky="w", pady=3)
        self.cb_jenis = ttk.Combobox(f, textvariable=self.jenis_var, values=JENIS_MENU,
                                     state="readonly", width=14)
        self.cb_jenis.grid(row=r, column=1, sticky="ew", pady=3)
        self.cb_jenis.bind("<<ComboboxSelected>>", lambda e: self._atur_jenis())
        r += 1
        ttk.Label(f, text="Kode").grid(row=r, column=0, sticky="w", pady=3)
        self.ent_kode = ttk.Entry(f, textvariable=self.kode_var, width=12)
        self.ent_kode.grid(row=r, column=1, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Nama").grid(row=r, column=0, sticky="w", pady=3)
        ttk.Entry(f, textvariable=self.nama_var).grid(row=r, column=1, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Harga (Rp)").grid(row=r, column=0, sticky="w", pady=3)
        ttk.Entry(f, textvariable=self.harga_var, justify="right").grid(
            row=r, column=1, sticky="ew", pady=3)
        r += 1
        self.lbl_stok = ttk.Label(f, text="Stok awal")
        self.lbl_stok.grid(row=r, column=0, sticky="w", pady=3)
        self.ent_stok = ttk.Entry(f, textvariable=self.stok_var, justify="right")
        self.ent_stok.grid(row=r, column=1, sticky="ew", pady=3)
        r += 1
        ttk.Label(f, text="Tingkat pedas (0-3)").grid(row=r, column=0, sticky="w", pady=3)
        self.sp_pedas = ttk.Spinbox(f, from_=0, to=3, width=5, textvariable=self.pedas_var)
        self.sp_pedas.grid(row=r, column=1, sticky="w", pady=3)
        r += 1
        ttk.Label(f, text=f"Ukuran (L +{rp(Minuman.TAMBAHAN_LARGE)})").grid(
            row=r, column=0, sticky="w", pady=3)
        self.cb_ukuran = ttk.Combobox(f, textvariable=self.ukuran_var,
                                      values=UKURAN_MINUMAN, state="readonly", width=5)
        self.cb_ukuran.grid(row=r, column=1, sticky="w", pady=3)
        r += 1
        ttk.Label(f, text="Station dapur").grid(row=r, column=0, sticky="w", pady=3)
        self.cb_station = ttk.Combobox(f, textvariable=self.station_var, values=STATION,
                                       state="readonly", width=14)
        self.cb_station.grid(row=r, column=1, sticky="w", pady=3)
        r += 1

        self.box_stok = ttk.LabelFrame(f, text="Kelola Stok", padding=6)
        self.box_stok.grid(row=r, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        ttk.Label(self.box_stok, text="Jumlah").pack(side="left")
        self._kontrol_stok = [
            ttk.Entry(self.box_stok, textvariable=self.jml_stok_var, width=7, justify="right"),
            ttk.Button(self.box_stok, text="+ Tambah Stok", command=self.tambah_stok),
            ttk.Button(self.box_stok, text="Koreksi Stok", command=self.koreksi_stok)]
        self._kontrol_stok[0].pack(side="left", padx=6)
        self._kontrol_stok[1].pack(side="left", padx=2)
        self._kontrol_stok[2].pack(side="left", padx=2)
        r += 1

        ttk.Label(f, text="Resep", style="Head.TLabel").grid(
            row=r, column=0, columnspan=2, sticky="w", pady=(10, 2))
        r += 1
        self.lbl_hpp = ttk.Label(f, text="", foreground="#7a7a7a")
        self.lbl_hpp.grid(row=r, column=0, columnspan=2, sticky="w")
        r += 1
        self.tree_resep = ttk.Treeview(f, columns=("bahan", "jumlah", "satuan"),
                                       show="headings", height=4, selectmode="browse")
        for c, teks, w, anchor in (("bahan", "Bahan", 150, "w"), ("jumlah", "Per porsi", 70, "e"),
                                   ("satuan", "Satuan", 70, "w")):
            self.tree_resep.heading(c, text=teks)
            self.tree_resep.column(c, width=w, anchor=anchor)
        self.tree_resep.grid(row=r, column=0, columnspan=2, sticky="ew")
        r += 1
        add = ttk.Frame(f)
        add.grid(row=r, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.bahan_var = tk.StringVar()
        self.jml_var = tk.StringVar()
        self.cb_bahan = ttk.Combobox(add, textvariable=self.bahan_var, state="readonly", width=24)
        self.cb_bahan.pack(side="left", padx=(0, 4))
        ttk.Entry(add, textvariable=self.jml_var, width=7, justify="right").pack(side="left", padx=4)
        ttk.Button(add, text="+ Bahan", command=self.tambah_bahan).pack(side="left", padx=4)
        ttk.Button(add, text="Hapus bahan", command=self.hapus_bahan).pack(side="left")
        r += 1
        ttk.Label(f, text="Pilih bahan (dari tab Stok Bahan), isi takaran per porsi, klik + Bahan",
                  foreground="#7a7a7a").grid(row=r, column=0, columnspan=2, sticky="w")
        r += 1

        tombol = ttk.Frame(f)
        tombol.grid(row=r, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        for i in range(3):
            tombol.columnconfigure(i, weight=1)
        self.btn_simpan = ttk.Button(tombol, text="Tambah Menu", style="Accent.TButton",
                                     command=self.simpan)
        self.btn_simpan.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(tombol, text="Menu Baru", command=self.menu_baru).grid(
            row=0, column=1, sticky="ew", padx=4)
        self.btn_hapus = ttk.Button(tombol, text="Hapus Menu", style="Danger.TButton",
                                    command=self.hapus)
        self.btn_hapus.grid(row=0, column=2, sticky="ew", padx=(4, 0))

    def _atur_jenis(self):
        makanan = self.jenis_var.get() == "Makanan"
        if self.kode_edit is None:
            self.station_var.set("Dapur Utama" if makanan else "Bar")
        self.sp_pedas.state(["!disabled"] if makanan else ["disabled"])
        self.cb_ukuran.state(["disabled"] if makanan else ["!disabled", "readonly"])

    def menu_baru(self):
        self.kode_edit = None
        self.form.configure(text="Tambah Menu Baru")
        self.btn_simpan.configure(text="Tambah Menu")
        self.btn_hapus.state(["disabled"])
        self.lbl_stok.configure(text="Stok awal")
        self.ent_stok.state(["!disabled"])
        self._set_kelola_stok(False)
        self.cb_jenis.state(["!disabled", "readonly"])
        self.ent_kode.state(["!disabled"])
        for v in (self.kode_var, self.nama_var, self.harga_var, self.stok_var,
                  self.jml_stok_var, self.bahan_var, self.jml_var):
            v.set("")
        self.lbl_hpp.configure(text="")
        self.jenis_var.set("Makanan")
        self.pedas_var.set("0")
        self.ukuran_var.set("M")
        self.station_var.set(STATION[0])
        self._resep = []
        self._render_resep()
        self._atur_jenis()
        if self.tree.selection():
            self.tree.selection_remove(*self.tree.selection())

    def _set_kelola_stok(self, tampil):
        for w in self._kontrol_stok:
            w.state(["!disabled"] if tampil else ["disabled"])

    def _pilih(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        try:
            m = self.svc.cari(sel[0])
        except KeyError:
            return
        self.kode_edit = m.kode
        self.form.configure(text=f"Ubah Menu {m.kode}")
        self.btn_simpan.configure(text="Simpan Perubahan")
        self.btn_hapus.state(["!disabled"])
        self.jenis_var.set(m.JENIS)
        self.kode_var.set(m.kode)
        self.nama_var.set(m.nama)
        self.harga_var.set(str(m.harga))
        self._tampilkan_stok(m)
        self.station_var.set(m.station)
        self.lbl_hpp.configure(text=f"HPP {rp(m.hpp)} per porsi | harga jual {rp(m.hitung_harga())} | "
                                    f"margin {rp(m.margin())}")
        if isinstance(m, Makanan):
            self.pedas_var.set(str(m.tingkat_pedas))
        if isinstance(m, Minuman):
            self.ukuran_var.set(m.ukuran)
        self._resep = [dict(r) for r in m.resep]
        self._render_resep()
        self.cb_jenis.state(["disabled"])
        self.ent_kode.state(["disabled"])
        self.lbl_stok.configure(text="Sisa stok")
        self.ent_stok.state(["disabled"])
        self._set_kelola_stok(True)
        self._atur_jenis()

    def _tampilkan_stok(self, m):
        self.stok_var.set(str(m.stok))

    @staticmethod
    def _angka(teks):
        teks = teks.strip().replace(",", ".")
        try:
            nilai = float(teks)
        except ValueError:
            raise ValueError("Isian harus berupa angka")
        return int(nilai) if nilai == int(nilai) else nilai

    def _render_resep(self):
        self.tree_resep.delete(*self.tree_resep.get_children())
        info = self.bahan_svc.info_bahan()
        for i, r in enumerate(self._resep):
            nama, satuan = info.get(r["bahan"], (r["bahan"], "?"))
            self.tree_resep.insert("", "end", iid=str(i),
                                   values=(f"{r['bahan']} - {nama}", f"{r['jumlah']:g}", satuan))

    def tambah_bahan(self):
        try:
            jumlah = self._angka(self.jml_var.get())
        except ValueError:
            messagebox.showerror("Resep", "Jumlah bahan harus berupa angka.")
            return
        bahan = self.bahan_var.get().split(" - ")[0].strip()
        if not bahan or jumlah <= 0:
            messagebox.showerror("Resep", "Pilih bahan dan isi takaran per porsi (> 0).")
            return
        if any(r["bahan"] == bahan for r in self._resep):
            messagebox.showerror("Resep", f"Bahan {bahan} sudah ada di resep. Hapus dulu untuk mengubah takaran.")
            return
        self._resep.append({"bahan": bahan, "jumlah": jumlah})
        self.bahan_var.set("")
        self.jml_var.set("")
        self._render_resep()

    def hapus_bahan(self):
        sel = self.tree_resep.selection()
        if sel:
            del self._resep[int(sel[0])]
            self._render_resep()

    @staticmethod
    def _bilangan(teks):
        digit = "".join(c for c in teks if c.isdigit() or c == "-")
        return int(digit)

    def simpan(self):
        try:
            harga = self._bilangan(self.harga_var.get())
            pedas = int(self.pedas_var.get() or 0)
            stok = self._bilangan(self.stok_var.get()) if self.kode_edit is None else None
        except ValueError:
            messagebox.showerror("Pengaturan Menu",
                                 "Harga, stok, dan tingkat pedas harus berupa angka.")
            return
        try:
            if self.kode_edit is None:
                m = self.svc.tambah(self.jenis_var.get(), self.kode_var.get(), self.nama_var.get(),
                                    harga, stok, self._resep, tingkat_pedas=pedas,
                                    ukuran=self.ukuran_var.get(), station=self.station_var.get())
                pesan = f"Menu {m.nama} ({m.kode}) ditambahkan dengan stok {m.stok}."
            else:
                extra = ({"tingkat_pedas": pedas} if self.jenis_var.get() == "Makanan"
                         else {"ukuran": self.ukuran_var.get()})
                m = self.svc.ubah(self.kode_edit, nama=self.nama_var.get(), harga=harga,
                                  resep=self._resep, station=self.station_var.get(), **extra)
                pesan = f"Menu {m.nama} ({m.kode}) diperbarui."
        except (ValueError, KeyError) as e:
            messagebox.showerror("Pengaturan Menu", pesan_error(e))
            return
        self.app.set_status(pesan)
        self.app.refresh_all()
        self.menu_baru()

    def _ubah_stok(self, fungsi, pesan):
        if self.kode_edit is None:
            return
        try:
            jumlah = self._bilangan(self.jml_stok_var.get())
        except ValueError:
            messagebox.showerror("Kelola Stok", "Jumlah harus berupa angka.")
            return
        try:
            sisa = fungsi(self.kode_edit, jumlah)
        except (ValueError, KeyError) as e:
            messagebox.showerror("Kelola Stok", pesan_error(e))
            return
        self.jml_stok_var.set("")
        self.app.set_status(f"{pesan} Sisa stok {self.kode_edit}: {sisa}.")
        self.app.refresh_all()
        self._tampilkan_stok(self.svc.cari(self.kode_edit))

    def tambah_stok(self):
        self._ubah_stok(self.svc.tambah_stok, "Stok ditambahkan.")

    def koreksi_stok(self):
        self._ubah_stok(self.svc.koreksi_stok, "Stok dikoreksi sesuai hitungan fisik.")

    def hapus(self):
        if self.kode_edit is None:
            return
        if not messagebox.askyesno("Hapus menu", f"Hapus menu {self.kode_edit}?"):
            return
        try:
            self.svc.hapus(self.kode_edit)
        except (ValueError, KeyError) as e:
            messagebox.showerror("Pengaturan Menu", pesan_error(e))
            return
        kode = self.kode_edit
        self.app.set_status(f"Menu {kode} dihapus.")
        self.app.refresh_all()
        self.menu_baru()

    def refresh(self):
        self.cb_bahan.configure(values=[f"{k} - {n} ({sat})"
                                        for k, (n, sat) in self.bahan_svc.info_bahan().items()])
        terpilih = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for m in self.svc.daftar():
            self.tree.insert("", "end", iid=m.kode, tags=("menipis",) if m.stok <= 5 else (),
                             values=(m.kode, m.JENIS, m.nama, rp(m.harga), rp(m.hpp), m.stok, m.station))
        if terpilih and self.tree.exists(terpilih[0]):
            self.tree.selection_set(terpilih[0])
