"""Kitchen Display System (BYOD): antrean per station, timer warna, Smart Prep Grouping."""
import tkinter as tk
from tkinter import ttk, messagebox

from gui.tema import WARNA_PRIORITAS, pesan_error
from utils.validasi import STATION

SEGAR_MS = 5000


class DapurView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.dapur = app.data.dapur
        self.station_var = tk.StringVar(value=STATION[0])
        self._antrean = {}

        atas = ttk.Frame(self)
        atas.pack(fill="x", pady=(0, 6))
        ttk.Label(atas, text="Station:", style="Head.TLabel").pack(side="left")
        cb = ttk.Combobox(atas, textvariable=self.station_var, values=STATION,
                          state="readonly", width=14)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Button(atas, text="Segarkan", command=self.refresh).pack(side="left")

        self.lbl_grup = ttk.Label(self, text="", style="Head.TLabel", wraplength=1000, justify="left")
        self.lbl_grup.pack(anchor="w", pady=(0, 6))

        self.tree = ttk.Treeview(self, columns=("meja", "menu", "qty", "catatan", "menit", "status"),
                                 show="headings", selectmode="browse")
        for c, teks, w, anchor in (("meja", "Meja", 60, "center"), ("menu", "Menu", 220, "w"),
                                   ("qty", "Qty", 50, "center"), ("catatan", "Catatan", 220, "w"),
                                   ("menit", "Menit", 70, "center"), ("status", "Status", 100, "center")):
            self.tree.heading(c, text=teks)
            self.tree.column(c, width=w, anchor=anchor)
        for warna, latar in WARNA_PRIORITAS.items():
            self.tree.tag_configure(warna, background=latar)
        self.tree.pack(fill="both", expand=True)

        bawah = ttk.Frame(self)
        bawah.pack(fill="x", pady=(8, 0))
        ttk.Button(bawah, text="Mulai Masak", command=lambda: self._ubah("Dimasak")).pack(side="left", padx=(0, 6))
        ttk.Button(bawah, text="Selesai Dimasak (Siap Diantar)", style="Accent.TButton",
                   command=lambda: self._ubah("Siap")).pack(side="left")
        ttk.Label(bawah, foreground="#7a7a7a",
                  text="   Hijau < 5 menit, kuning < 10 menit, merah >= 10 menit sejak dibayar. "
                       "Layar ini cukup dibuka di tablet/HP bekas (BYOD).").pack(side="left")

        self.dapur.subscribe(lambda _pesanan: self.after(0, self.refresh))
        self.after(SEGAR_MS, self._tick)

    def _tick(self):
        self.refresh()
        self.after(SEGAR_MS, self._tick)

    def _ubah(self, status):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Dapur", "Pilih item di antrean dulu.")
            return
        q = self._antrean[sel[0]]
        try:
            self.dapur.ubah_status_item(q["id_pesanan"], q["kode"], status, q["indeks"])
        except (ValueError, KeyError) as e:
            messagebox.showerror("Dapur", pesan_error(e))
            return
        self.app.set_status(f"{q['nama']} (meja {q['nomor_meja']}) -> {status}.")
        self.app.refresh_all()

    def refresh(self):
        antrean = self.dapur.antrean_aktif(self.station_var.get())
        grup = self.dapur.kelompokkan_menu_sama(antrean)
        self.lbl_grup.configure(text="Masak sekaligus: " + (
            ", ".join(f"{n} x{q}" for n, q in grup.items()) or "-"))
        terpilih = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        self._antrean = {}
        for q in antrean:
            iid = f"{q['id_pesanan']}-{q['indeks']}"
            self._antrean[iid] = q
            self.tree.insert("", "end", iid=iid, tags=(q["prioritas"],), values=(
                q["nomor_meja"], q["nama"], q["jumlah"], q["catatan"],
                int(q["detik"] // 60), q["status_dapur"]))
        if terpilih and self.tree.exists(terpilih[0]):
            self.tree.selection_set(terpilih[0])
