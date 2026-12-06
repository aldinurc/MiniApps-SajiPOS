import tkinter as tk
from tkinter import ttk, messagebox

from gui.tema import BG, rp, pesan_error
from services.pembayaran_service import PAJAK, SERVICE, hitung_tagihan
from utils.qr_generator import qr_tersedia, simpan_qr
from utils.qris import buat_payload_qris
from utils.validasi import METODE_BAYAR


class BayarDialog(tk.Toplevel):
    def __init__(self, app, pesanan):
        super().__init__(app)
        self.app = app
        self.pesanan = pesanan
        self.title(f"Pembayaran Pesanan #{pesanan.id}")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(app)

        subtotal = pesanan.total
        service, pajak, self.total = hitung_tagihan(subtotal)

        body = ttk.Frame(self, padding=20)
        body.pack()
        ttk.Label(body, text=f"Meja {pesanan.nomor_meja}  -  Pesanan #{pesanan.id}",
                  style="Head.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        for r, (teks, nilai) in enumerate((("Subtotal", rp(subtotal)),
                                           (f"Service {int(SERVICE * 100)}%", rp(service)),
                                           (f"Pajak {int(PAJAK * 100)}%", rp(pajak))), start=1):
            ttk.Label(body, text=teks).grid(row=r, column=0, sticky="w")
            ttk.Label(body, text=nilai).grid(row=r, column=1, sticky="e")
        ttk.Label(body, text="TOTAL", style="Head.TLabel").grid(
            row=4, column=0, sticky="w", pady=(6, 12))
        ttk.Label(body, text=rp(self.total), style="Total.TLabel").grid(
            row=4, column=1, sticky="e", pady=(6, 12))

        ttk.Label(body, text="Metode").grid(row=5, column=0, sticky="w", pady=4)
        self.metode_var = tk.StringVar(value=METODE_BAYAR[0])
        ttk.Combobox(body, textvariable=self.metode_var, values=METODE_BAYAR,
                     state="readonly", width=14).grid(row=5, column=1, sticky="e", pady=4)
        self.metode_var.trace_add("write", self._atur_metode)

        ttk.Label(body, text="Uang dibayar (Rp)").grid(row=6, column=0, sticky="w", pady=4)
        self.uang_var = tk.StringVar()
        self.uang_var.trace_add("write", self._hitung)
        self.entry = ttk.Entry(body, textvariable=self.uang_var, width=16, justify="right")
        self.entry.grid(row=6, column=1, sticky="e", pady=4)
        self.btn_pas = ttk.Button(body, text="Uang pas", command=self._uang_pas)
        self.btn_pas.grid(row=7, column=1, sticky="e", pady=(0, 4))
        self.btn_qris = ttk.Button(body, text="Tampilkan QRIS", command=self._tampilkan_qris)
        self.btn_qris.grid(row=7, column=0, sticky="w", pady=(0, 4))

        self.lbl_kembali = ttk.Label(body, text="", style="Head.TLabel")
        self.lbl_kembali.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 12))
        tombol = ttk.Frame(body)
        tombol.grid(row=9, column=0, columnspan=2, sticky="e")
        ttk.Button(tombol, text="Batal", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(tombol, text="Bayar", style="Accent.TButton",
                   command=self._bayar).pack(side="left")

        self.bind("<Return>", lambda e: self._bayar())
        self.bind("<Escape>", lambda e: self.destroy())
        self._atur_metode()
        self.wait_visibility()
        self.grab_set()
        self.entry.focus_set()

    def _tunai(self):
        return self.metode_var.get() == "TUNAI"

    def _atur_metode(self, *_):
        if self._tunai():
            self.entry.state(["!disabled"])
            self.btn_pas.state(["!disabled"])
            self.btn_qris.state(["disabled"])
            self.uang_var.set("")
        else:
            self.uang_var.set(str(self.total))
            self.entry.state(["disabled"])
            self.btn_pas.state(["disabled"])
            self.btn_qris.state(["!disabled"] if self.metode_var.get() == "QRIS" else ["disabled"])
        self._hitung()

    def _uang(self):
        digit = "".join(c for c in self.uang_var.get() if c.isdigit())
        return int(digit) if digit else 0

    def _uang_pas(self):
        self.uang_var.set(str(self.total))

    def _hitung(self, *_):
        selisih = self._uang() - self.total
        if not self._tunai():
            self.lbl_kembali.configure(text="Nominal terkunci sesuai total tagihan",
                                       foreground="#2e7d32")
        elif selisih >= 0:
            self.lbl_kembali.configure(text=f"Kembalian: {rp(selisih)}", foreground="#2e7d32")
        else:
            self.lbl_kembali.configure(text=f"Kurang: {rp(-selisih)}", foreground="#b00020")

    def _tampilkan_qris(self):
        payload = buat_payload_qris(self.total, f"ORD{self.pesanan.id}")
        path = self.app.qr_dir / f"qris_pesanan_{self.pesanan.id}.png"
        tersimpan = simpan_qr(payload, str(path))
        info = (f"Gambar QR disimpan di:\n{path}" if tersimpan else
                "Pasang pustaka 'qrcode[pil]' untuk membuat gambar QR.")
        messagebox.showinfo("QRIS Dinamis (simulasi)",
                            f"Nominal terkunci: {rp(self.total)}\n\nPayload:\n{payload[:78]}...\n\n{info}",
                            parent=self)

    def _bayar(self):
        try:
            trx = self.app.bayar_svc.bayar(self.pesanan.id, self.metode_var.get(), self._uang())
        except (ValueError, KeyError) as e:
            messagebox.showerror("Pembayaran gagal", pesan_error(e), parent=self)
            return
        self.destroy()
        self.app.selesai_bayar(trx)


class StrukWindow(tk.Toplevel):
    def __init__(self, app, trx):
        super().__init__(app)
        self.title(f"Struk Pesanan #{trx.pesanan.id}")
        self.configure(bg=BG)
        self.transient(app)
        teks = tk.Text(self, width=48, height=18, font=("Courier", 10),
                       relief="flat", bg="white", padx=14, pady=12)
        teks.insert("1.0", trx.struk())
        teks.configure(state="disabled")
        teks.pack(padx=14, pady=(14, 8))
        ttk.Button(self, text="Tutup", style="Accent.TButton",
                   command=self.destroy).pack(pady=(0, 14))
        self.bind("<Escape>", lambda e: self.destroy())
