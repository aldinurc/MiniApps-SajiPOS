"""Tab Denah Meja (lite, tanpa reservasi): status, gabung meja, pindah meja."""
import tkinter as tk
from tkinter import ttk, messagebox

from gui.tema import MEJA_DIPILIH, MEJA_WARNA, pesan_error

KOLOM = 10


class MejaView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.meja_svc = app.data.meja_svc
        self.kasir = app.kasir
        self.dipilih = None
        self.label = {}

        box = ttk.LabelFrame(self, text="Denah Meja", padding=10)
        box.pack(fill="both", expand=True)
        grid = tk.Frame(box, bg=app.bg)
        grid.pack(anchor="w")
        for n in sorted(self.meja_svc.status_semua()):
            lbl = tk.Label(grid, text=str(n), width=7, height=2, bd=1, relief="solid",
                           cursor="hand2", font=app.fonts.meja)
            lbl.grid(row=(n - 1) // KOLOM, column=(n - 1) % KOLOM, padx=3, pady=3)
            lbl.bind("<Button-1>", lambda e, nomor=n: self.pilih(nomor))
            self.label[n] = lbl

        legend = tk.Frame(box, bg=app.bg)
        legend.pack(anchor="w", pady=(10, 4))
        for teks, (bg, fg) in list(MEJA_WARNA.items()) + [("Dipilih", MEJA_DIPILIH)]:
            tk.Label(legend, text="  ", bg=bg, bd=1, relief="solid").pack(side="left")
            tk.Label(legend, text=teks, bg=app.bg).pack(side="left", padx=(3, 14))

        self.info = ttk.Label(box, text="Klik meja untuk memilih.", style="Head.TLabel")
        self.info.pack(anchor="w", pady=(8, 6))
        bar = ttk.Frame(box)
        bar.pack(anchor="w")
        ttk.Button(bar, text="Tandai Terisi (tamu duduk)", command=self.tandai_terisi).pack(side="left", padx=3)
        ttk.Button(bar, text="Kosongkan Meja (tamu selesai)", command=self.kosongkan).pack(side="left", padx=3)
        ttk.Label(bar, text="  Meja lain:").pack(side="left")
        self.target_var = tk.StringVar()
        self.cb_target = ttk.Combobox(bar, textvariable=self.target_var, width=5, state="readonly")
        self.cb_target.pack(side="left", padx=4)
        ttk.Button(bar, text="Pindah ke meja ini", command=self.pindah).pack(side="left", padx=3)
        ttk.Button(bar, text="Gabung dengan meja ini", command=self.gabung).pack(side="left", padx=3)
        ttk.Label(box, justify="left", foreground="#7a7a7a",
                  text="Kosong -> Terisi (tamu duduk) -> Belum Bayar (ada pesanan) -> Dimasak (sudah bayar) "
                       "-> Terisi (siap diantar) -> Kosong.\nStatus berubah otomatis dari kasir & dapur; "
                       "Pindah/Gabung dipakai untuk tamu yang berpindah atau menyatukan meja."
                  ).pack(anchor="w", pady=(10, 0))

    def pilih(self, nomor):
        self.dipilih = nomor
        self.refresh()

    def _aksi(self, fungsi, pesan):
        if self.dipilih is None:
            messagebox.showinfo("Denah Meja", "Pilih meja dulu.")
            return
        try:
            fungsi()
        except (ValueError, KeyError) as e:
            messagebox.showerror("Denah Meja", pesan_error(e))
            return
        self.app.set_status(pesan)
        self.app.refresh_all()

    def _target(self):
        try:
            return int(self.target_var.get())
        except ValueError:
            raise ValueError("Pilih nomor meja lain di kotak pilihan")

    def tandai_terisi(self):
        self._aksi(lambda: self.kasir.tandai_terisi(self.dipilih), f"Meja {self.dipilih} ditandai terisi.")

    def kosongkan(self):
        self._aksi(lambda: self.kasir.kosongkan_meja(self.dipilih), f"Meja {self.dipilih} dikosongkan.")

    def pindah(self):
        self._aksi(lambda: self._pindah(), "Meja dipindahkan.")

    def _pindah(self):
        tujuan = self._target()
        self.kasir.pindah_meja(self.dipilih, tujuan)
        self.dipilih = tujuan

    def gabung(self):
        self._aksi(lambda: self.kasir.gabung_meja(self.dipilih, self._target()), "Meja digabung.")

    def refresh(self):
        status = self.meja_svc.status_semua()
        self.cb_target.configure(values=[str(n) for n in sorted(status)])
        for n, lbl in self.label.items():
            bg, fg = MEJA_DIPILIH if n == self.dipilih else MEJA_WARNA[status[n]]
            lbl.configure(bg=bg, fg=fg)
        if self.dipilih is None:
            return
        m = self.meja_svc.get(self.dipilih)
        teks = f"Meja {m.nomor}: {m.status}"
        if m.id_pesanan:
            teks += f"  |  pesanan #{m.id_pesanan}"
        if m.gabung_ke:
            teks += f"  |  digabung ke meja {m.gabung_ke}"
        if m.gabungan:
            teks += f"  |  gabungan: {', '.join(map(str, m.gabungan))}"
        self.info.configure(text=teks)
