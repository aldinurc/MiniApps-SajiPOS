import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from gui.tema import rp, pesan_error


class KasView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=8)
        self.app = app
        self.shift = app.data.shift_svc
        self.rowconfigure(2, weight=1)
        self.columnconfigure(0, weight=1)

        self.var_status = tk.StringVar()
        ttk.Label(self, textvariable=self.var_status, style="Head.TLabel", justify="left").grid(
            row=0, column=0, sticky="w", pady=(0, 8))
        bar = ttk.Frame(self)
        bar.grid(row=1, column=0, sticky="w", pady=(0, 8))
        for teks, fn in (("Buka Shift", self.buka), ("Kas Masuk", lambda: self.catat("masuk")),
                         ("Kas Keluar", lambda: self.catat("keluar")),
                         ("Tutup Shift", self.tutup)):
            ttk.Button(bar, text=teks, command=fn).pack(side="left", padx=(0, 6))

        self.tree = ttk.Treeview(self, columns=("id", "kasir", "dibuka", "modal", "tunai", "masuk",
                                                "keluar", "fisik", "selisih"),
                                 show="headings", selectmode="browse")
        for c, teks, w, anchor in (("id", "Shift", 80, "w"), ("kasir", "Kasir", 100, "w"),
                                   ("dibuka", "Dibuka", 140, "w"), ("modal", "Modal awal", 100, "e"),
                                   ("tunai", "Penjualan tunai", 120, "e"), ("masuk", "Kas masuk", 90, "e"),
                                   ("keluar", "Kas keluar", 90, "e"), ("fisik", "Uang fisik", 100, "e"),
                                   ("selisih", "Selisih", 90, "e")):
            self.tree.heading(c, text=teks)
            self.tree.column(c, width=w, anchor=anchor)
        self.tree.tag_configure("kurang", foreground="#c62828")
        self.tree.grid(row=2, column=0, sticky="nsew")
        ttk.Label(self, foreground="#7a7a7a", text="Selisih = uang fisik - (modal + penjualan tunai + kas masuk - "
                  "kas keluar). Negatif berarti laci kurang.").grid(row=3, column=0, sticky="w", pady=(8, 0))

    def _jalankan(self, fungsi, pesan):
        try:
            hasil = fungsi()
        except (ValueError, KeyError) as e:
            messagebox.showerror("Kas & Shift", pesan_error(e))
            return None
        self.app.set_status(pesan)
        self.refresh()
        return hasil

    def buka(self):
        kasir = simpledialog.askstring("Buka Shift", "Nama kasir:")
        if not kasir:
            return
        modal = simpledialog.askinteger("Buka Shift", "Modal awal laci (Rp):", minvalue=0)
        if modal is not None:
            self._jalankan(lambda: self.shift.buka_shift(kasir, modal), f"Shift dibuka oleh {kasir}.")

    def catat(self, jenis):
        jumlah = simpledialog.askinteger("Kas " + jenis, "Nominal (Rp):", minvalue=1)
        if not jumlah:
            return
        catatan = simpledialog.askstring("Kas " + jenis, "Keterangan:") or ""
        self._jalankan(lambda: self.shift.catat_kas(jenis, jumlah, catatan), f"Kas {jenis} {rp(jumlah)} dicatat.")

    def tutup(self):
        r = self.shift.ringkasan_berjalan()
        if r is None:
            messagebox.showinfo("Kas & Shift", "Tidak ada shift yang terbuka.")
            return
        fisik = simpledialog.askinteger(
            "Tutup Shift", f"Seharusnya ada {rp(r['uang_seharusnya'])} di laci.\nUang fisik (Rp):", minvalue=0)
        if fisik is None:
            return
        rekap = self._jalankan(lambda: self.shift.tutup_shift(fisik), "Shift ditutup.")
        if rekap:
            messagebox.showinfo("Rekap Shift", "\n".join([
                f"Modal awal       : {rp(rekap['modal_awal'])}",
                f"Penjualan tunai  : {rp(rekap['penjualan_tunai'])}",
                f"Kas masuk/keluar : {rp(rekap['kas_masuk'])} / {rp(rekap['kas_keluar'])}",
                f"Seharusnya       : {rp(rekap['uang_seharusnya'])}",
                f"Uang fisik       : {rp(rekap['uang_fisik'])}",
                f"Selisih          : {rp(rekap['selisih'])}"]))

    def refresh(self):
        r = self.shift.ringkasan_berjalan()
        if r:
            self.var_status.set(
                f"Shift {r['id']} terbuka - kasir {r['kasir']} | modal {rp(r['modal_awal'])} | "
                f"tunai {rp(r['penjualan_tunai'])} | seharusnya di laci {rp(r['uang_seharusnya'])}")
        else:
            self.var_status.set("Tidak ada shift terbuka. Klik Buka Shift untuk memulai.")
        self.tree.delete(*self.tree.get_children())
        for s in reversed(self.shift.semua()):
            selesai = not s.aktif
            self.tree.insert("", "end", iid=s.id, tags=("kurang",) if selesai and s.selisih() < 0 else (),
                             values=(s.id, s.kasir, s.dibuka.strftime("%d-%m-%Y %H:%M"), rp(s.modal_awal),
                                     rp(s.penjualan_tunai) if selesai else "-", rp(s.kas_masuk()),
                                     rp(s.kas_keluar()), rp(s.uang_fisik) if selesai else "-",
                                     rp(s.selisih()) if selesai else "-"))
