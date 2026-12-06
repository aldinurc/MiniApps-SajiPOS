"""Titik masuk dan inti aplikasi Resto Terpadu.

    python main.py          -> aplikasi GUI (Tkinter)
    python main.py --cli    -> versi terminal

Semua kode inti ada di sini: konfigurasi (.env), penyusunan backend (DataHarian memuat
data JSON sesuai hari ini), jendela utama GUI (RestoApp), dan versi terminal.
Folder gui/ hanya berisi tampilan tiap layar; logika bisnis ada di services/.
"""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from data_awal import bahan_awal, data_awal, supplier_awal
from services import (ConsoleMockNotifier, DataHarian, PenyimpananError, PyWhatKitNotifier,
                      WhatsAppService)
from utils.formatter import rupiah
from utils.kalender import LABEL_KUNCI, label_tanggal

try:
    import tkinter as tk
    from tkinter import ttk
except ImportError:
    tk = ttk = None

ROOT = Path(__file__).resolve().parent
CEK_EVALUASI_MS = 60_000


def muat_env(path=ROOT / ".env"):
    """Pembaca .env sederhana (tanpa pustaka tambahan)."""
    if not path.exists():
        return
    for baris in path.read_text(encoding="utf-8").splitlines():
        baris = baris.split("#", 1)[0].strip()
        if "=" in baris:
            k, v = baris.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def buat_notifier():
    """NOTIFIER di .env: whatsapp = gateway HTTP, pywhatkit = WhatsApp Web, selain itu simulasi."""
    jenis = os.getenv("NOTIFIER", "mock")
    if jenis == "whatsapp":
        return WhatsAppService(os.environ["WA_API_URL"], os.environ.get("WA_API_KEY", ""))
    if jenis == "pywhatkit":
        return PyWhatKitNotifier(
            wait_time=int(os.getenv("WA_WAIT_TIME", "15")),
            close_time=int(os.getenv("WA_CLOSE_TIME", "3")),
            thread=os.getenv("WA_THREAD", "1") != "0")
    return ConsoleMockNotifier()


def buat_data(folder=ROOT / "data"):
    muat_env()
    return DataHarian(folder=folder, menu_default=data_awal, bahan_default=bahan_awal,
                      supplier_default=supplier_awal, notifier=buat_notifier(),
                      telepon_owner=os.getenv("OWNER_WA", "0895377392229"))


class RestoApp(tk.Tk if tk else object):
    """Jendela utama: header, tab, status bar, dan penjadwal evaluasi tutup toko.

    Alur kasir: pilih meja -> pilih menu (+ catatan) -> Bayar -> dapur memasak (KDS)
    -> siap diantar -> kosongkan meja. Tab lain: denah meja, stok bahan & PO supplier,
    kas & shift, laporan, evaluasi, dan pengaturan menu (owner).
    """

    def __init__(self, data):
        super().__init__()
        from gui.tema import ACCENT, BG, buat_font, setup_style
        self._warna_aksen = ACCENT
        self.title("Resto Terpadu")
        self.geometry("1280x720")
        self.minsize(1100, 640)
        self.bg = BG
        self.configure(bg=BG)

        self.data = data
        self.pesanan_svc = data.pesanan_svc
        self.bayar_svc = data.bayar_svc
        self.kasir = data.kasir
        self.qr_dir = ROOT / "qr_output"

        self.status_var = tk.StringVar(value="Pilih meja untuk memulai pesanan.")
        self.fonts = buat_font(self)
        setup_style(self, self.fonts)
        self._build_header()
        self._build_status_bar()
        self._build_tabs()
        self.refresh_all()
        self.after(2000, self._cek_evaluasi_malam)

    def _build_header(self):
        bar = tk.Frame(self, bg=self._warna_aksen, height=56)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="RESTO TERPADU", bg=self._warna_aksen, fg="white",
                 font=self.fonts.title).pack(side="left", padx=20)
        tk.Label(bar, text="Sistem Kasir & Manajemen Pesanan", bg=self._warna_aksen,
                 fg="#ffe3d3").pack(side="left", padx=4, pady=(8, 0))
        info = f"{label_tanggal(self.data.tanggal)}  |  riwayat: {self.data.nama_file}"
        if self.data.kunci == "hari_libur":
            info += f"  |  HARI LIBUR: {self.data.alasan_holiday}"
        tk.Label(bar, text=info, bg=self._warna_aksen, fg="white").pack(side="right", padx=20)

    def _build_status_bar(self):
        bar = tk.Frame(self, bg="#e6ddd2")
        bar.pack(side="bottom", fill="x")
        tk.Label(bar, textvariable=self.status_var, bg="#e6ddd2", anchor="w",
                 padx=14, pady=6).pack(fill="x")

    def _build_tabs(self):
        from gui.bahan_view import BahanView
        from gui.daftar_view import DaftarView
        from gui.dapur_view import DapurView
        from gui.evaluasi_view import EvaluasiView
        from gui.kas_view import KasView
        from gui.kasir_view import KasirView
        from gui.laporan_view import LaporanView
        from gui.meja_view import MejaView
        from gui.pengaturan_view import PengaturanView

        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=12, pady=(10, 4))
        self.kasir_view = KasirView(self.nb, self)
        halaman = [("Kasir", self.kasir_view), ("Denah Meja", MejaView(self.nb, self)),
                   ("Dapur (KDS)", DapurView(self.nb, self)),
                   ("Semua Pesanan", DaftarView(self.nb, self)),
                   ("Stok Bahan & PO", BahanView(self.nb, self)),
                   ("Kas & Shift", KasView(self.nb, self)),
                   ("Laporan Owner", LaporanView(self.nb, self)),
                   ("Evaluasi & Prediksi", EvaluasiView(self.nb, self)),
                   ("Pengaturan Menu", PengaturanView(self.nb, self))]
        self.views = [v for _, v in halaman]
        for teks, v in halaman:
            self.nb.add(v, text=teks)

    def set_status(self, teks):
        self.status_var.set(teks)

    def refresh_all(self):
        for v in self.views:
            v.refresh()

    def buka_di_kasir(self, nomor_meja):
        self.nb.select(self.kasir_view)
        self.kasir_view.pilih_meja(nomor_meja)

    def selesai_bayar(self, trx):
        from gui.dialog import StrukWindow
        self.set_status(f"Pesanan #{trx.pesanan.id} (Meja {trx.pesanan.nomor_meja}) "
                        f"lunas - {rupiah(trx.total)} via {trx.metode}. Dikirim ke dapur.")
        self.kasir_view.selesai_bayar()
        self.refresh_all()
        StrukWindow(self, trx)

    def _cek_evaluasi_malam(self):
        """Pukul 22.00: laporan tutup toko, prediksi stok, dan draft PO dikirim otomatis."""
        if self.data.waktunya_evaluasi_malam(datetime.now()):
            pos = self.data.evaluasi_malam()
            self.set_status(f"Evaluasi tutup toko otomatis selesai: {len(pos)} draft PO. "
                            "Laporan dikirim ke WA owner.")
            self.refresh_all()
        self.after(CEK_EVALUASI_MS, self._cek_evaluasi_malam)


def jalankan_gui(data):
    if tk is None:
        print("Tkinter belum terpasang, GUI tidak bisa dibuka. "
              "Coba versi terminal:  python main.py --cli")
        return 1
    RestoApp(data).mainloop()
    return 0


def input_int(prompt):
    try:
        return int(input(prompt))
    except ValueError:
        raise ValueError("Input harus berupa angka")


def jalankan_cli(data):
    ps, bayar, kasir = data.pesanan_svc, data.bayar_svc, data.kasir
    print(f"{label_tanggal(data.tanggal)} | riwayat: {data.nama_file}")

    def lihat_menu():
        for m in ps.daftar_menu():
            print(f"{m}  [{m.station}] HPP Rp{m.hpp:,.0f}")

    def buat_pesanan():
        p = ps.buat_pesanan(input_int("Nomor meja: "))
        print(f"Pesanan #{p.id} dibuat untuk meja {p.nomor_meja}")

    def tambah_item():
        idp = input_int("ID pesanan: ")
        kode = input("Kode menu: ").strip().upper()
        jumlah = input_int("Jumlah: ")
        ps.tambah_item(idp, kode, jumlah, input("Catatan (boleh kosong): "))
        print("Item ditambahkan.")

    def lihat_pesanan():
        for p in ps.semua_pesanan(data.tanggal):
            print(f"#{p.id} meja {p.nomor_meja} [{p.status}] dapur: {p.status_dapur} "
                  f"total Rp{p.total:,}")
            for i in p.items:
                print(f"   - {i.nama} x{i.jumlah}" + (f" ({i.catatan})" if i.catatan else ""))

    def bayar_pesanan():
        idp = input_int("ID pesanan: ")
        metode = input("Metode (TUNAI/QRIS/E-WALLET/DEBIT): ")
        uang = input_int("Uang dibayar (non-tunai harus pas total): ")
        print(bayar.bayar(idp, metode, uang).struk())

    def batalkan():
        ps.batalkan(input_int("ID pesanan: "))
        print("Pesanan dibatalkan.")

    def denah():
        for m in data.meja_svc.daftar():
            if m.status != "Kosong":
                print(f"Meja {m.nomor}: {m.status}" + (f" (pesanan #{m.id_pesanan})" if m.id_pesanan else ""))
        print("(meja lain kosong)")

    def dapur():
        antrean = data.dapur.antrean_aktif()
        grup = data.dapur.kelompokkan_menu_sama(antrean)
        print("Masak sekaligus:", ", ".join(f"{n} x{q}" for n, q in grup.items()) or "-")
        for q in antrean:
            print(f"  pesanan #{q['id_pesanan']} meja {q['nomor_meja']} {q['nama']} x{q['jumlah']} "
                  f"[{q['station']}] {q['status_dapur']} ({int(q['detik'] // 60)} mnt, {q['prioritas']})")
        if antrean and input("Ubah status? (y/n): ").lower() == "y":
            idp = input_int("ID pesanan: ")
            kode = input("Kode menu: ").strip().upper()
            status = input("Status (Dimasak/Siap): ").strip().capitalize()
            print("Status pesanan:", data.dapur.ubah_status_item(idp, kode, status))

    def stok_bahan():
        for b in data.bahan_svc.daftar():
            print(f"  {b.kode} {b.nama:<14} {b.stok:>8.2f} {b.satuan}")

    def tambah_stok():
        jenis = input("Stok apa? (1 = menu/porsi, 2 = bahan baku): ").strip()
        kode = input("Kode: ").strip().upper()
        if jenis == "2":
            jumlah = float(input("Jumlah: ").replace(",", "."))
            print("Sisa:", data.bahan_svc.tambah_stok(kode, jumlah))
        else:
            print("Sisa:", data.menu_svc.tambah_stok(kode, input_int("Jumlah: ")))

    def prediksi():
        besok = data.tanggal + timedelta(days=1)
        print(f"Prediksi {label_tanggal(besok)} ({LABEL_KUNCI[data.kunci_untuk(besok)]}):")
        for p in data.evaluasi.prediksi_bahan(besok):
            print(f"  {p['nama']:<14} prediksi {p['prediksi']:>7g} {p['satuan']:<6} | "
                  f"sisa {p['stok']:>7g} | saran beli {p['saran_beli']:>6g}")

    def evaluasi_malam():
        pos = data.evaluasi_malam()
        print(f"Evaluasi selesai: {len(pos)} draft PO.")
        for po in pos:
            if input(f"Kirim PO {po.id} ke {po.supplier.nama}? (y/n): ").lower() == "y":
                data.predictor.setujui_po(po.id)

    def laporan():
        lap = data.laporan_hari_ini()
        print(data.laporan_svc.teks_tutup_toko(lap))

    aksi = {"1": ("Lihat menu", lihat_menu), "2": ("Buat pesanan baru", buat_pesanan),
            "3": ("Tambah item ke pesanan", tambah_item), "4": ("Lihat pesanan", lihat_pesanan),
            "5": ("Bayar pesanan", bayar_pesanan), "6": ("Batalkan pesanan", batalkan),
            "7": ("Denah meja", denah), "8": ("Antrean dapur", dapur),
            "9": ("Stok bahan baku", stok_bahan), "10": ("Tambah stok", tambah_stok),
            "11": ("Prediksi kebutuhan besok", prediksi),
            "12": ("Evaluasi tutup toko sekarang", evaluasi_malam),
            "13": ("Laporan hari ini", laporan)}
    while True:
        print("\n=== RESTO TERPADU ===")
        for k, (nama, _) in aksi.items():
            print(f"{k}. {nama}")
        print("0. Keluar")
        pilih = input("Pilih: ").strip()
        if pilih == "0":
            print("Terima kasih!")
            return 0
        if pilih not in aksi:
            print("Pilihan tidak dikenal.")
            continue
        try:
            aksi[pilih][1]()
        except (ValueError, KeyError) as e:
            print(f"[Error] {e.args[0] if e.args else e}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    try:
        data = buat_data()
    except PenyimpananError as e:
        print(f"[Error data] {e}")
        return 1
    return jalankan_cli(data) if "--cli" in argv else jalankan_gui(data)


if __name__ == "__main__":
    sys.exit(main())
