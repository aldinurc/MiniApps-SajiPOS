"""Abstraksi notifikasi (Loose Coupling): WhatsApp asli atau simulasi terminal."""
import json
import queue
import threading
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod

from utils.formatter import format_nomor_whatsapp


class INotificationService(ABC):
    @abstractmethod
    def kirim_pesan(self, telepon, teks, tombol=None):
        """Kirim pesan; tombol = label tombol balasan (opsional). Return True bila berhasil."""


class ConsoleMockNotifier(INotificationService):
    """Simulasi: cetak ke terminal. Dipakai saat demo & pengujian."""

    def __init__(self, cetak=True):
        self.terkirim = []
        self._cetak = cetak

    def kirim_pesan(self, telepon, teks, tombol=None):
        self.terkirim.append({"telepon": telepon, "teks": teks, "tombol": list(tombol or [])})
        if self._cetak:
            print(f"\n[WA -> {telepon}]\n{teks}")
            if tombol:
                print("   Tombol: " + " | ".join(f"[{t}]" for t in tombol))
        return True


class WhatsAppService(INotificationService):
    """Kirim lewat WhatsApp gateway HTTP (URL & API key dari .env).

    Payload JSON generik {target, message, buttons}; sesuaikan dengan provider
    yang dipakai (Fonnte, WA Cloud API, dsb.).
    """

    def __init__(self, api_url, api_key, penangan_tombol=None):
        self._api_url = api_url
        self._api_key = api_key
        self._penangan_tombol = penangan_tombol

    def kirim_pesan(self, telepon, teks, tombol=None):
        isi = json.dumps({"target": format_nomor_whatsapp(telepon), "message": teks,
                          "buttons": list(tombol or [])}).encode("utf-8")
        req = urllib.request.Request(self._api_url, data=isi, method="POST", headers={
            "Content-Type": "application/json", "Authorization": self._api_key})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return 200 <= resp.status < 300
        except (urllib.error.URLError, TimeoutError):
            return False

    def tangani_callback_tombol(self, payload):
        """Dipanggil webhook saat owner menekan tombol (mis. 'setujui:PO-...')."""
        if self._penangan_tombol:
            self._penangan_tombol(payload)


class PyWhatKitNotifier(INotificationService):
    """Kirim lewat WhatsApp Web memakai pywhatkit (tanpa API berbayar).

    Syarat: browser default sudah login ke web.whatsapp.com, komputer menyala dan
    layar tidak terkunci. Selama mengirim (+-20 detik) mouse/keyboard dikuasai
    program (pywhatkit memakai pyautogui di balik layar).

    - Tombol balasan tidak didukung WhatsApp Web, jadi dijadikan teks biasa.
    - Mode thread (default): kirim_pesan() langsung kembali dengan True (= masuk
      antrean) dan pesan dikirim satu per satu di thread terpisah, supaya GUI tidak
      membeku dan pesan tidak saling menimpa. True BUKAN jaminan pesan sudah sampai.
    - Mode sinkron (thread=False): kirim_pesan() menunggu sampai selesai dan
      mengembalikan hasil sebenarnya (False bila pywhatkit error).
    - `pengirim` (fungsi(nomor, teks, wait_time, close_time)) bisa diganti untuk pengujian.
    """

    def __init__(self, wait_time=15, close_time=3, jeda_antar_pesan=5,
                 thread=True, pengirim=None):
        self._wait_time = wait_time
        self._close_time = close_time
        self._jeda = jeda_antar_pesan
        self._thread = thread
        self._pengirim = pengirim or self._kirim_pywhatkit
        self._antrean = queue.Queue()
        self._pekerja = None
        self._kunci = threading.Lock()
        self.gagal = []

    @staticmethod
    def _kirim_pywhatkit(nomor, teks, wait_time, close_time):
        import pywhatkit
        pywhatkit.sendwhatmsg_instantly(nomor, teks, wait_time=wait_time,
                                        tab_close=True, close_time=close_time)

    @staticmethod
    def _susun_teks(teks, tombol):
        if tombol:
            teks += ("\n\nTindakan lewat aplikasi (tab Stok Bahan & PO):\n"
                     + "\n".join(f"- {t}" for t in tombol))
        return teks

    def _kirim_sekarang(self, nomor, teks):
        with self._kunci:
            try:
                self._pengirim(nomor, teks, self._wait_time, self._close_time)
                return True
            except Exception as e:
                self.gagal.append({"nomor": nomor, "teks": teks})
                print(f"[WA GAGAL -> {nomor}] {type(e).__name__}: {e}")
                return False

    def _jalankan_pekerja(self):
        while True:
            nomor, teks = self._antrean.get()
            try:
                self._kirim_sekarang(nomor, teks)
                time.sleep(self._jeda)
            finally:
                self._antrean.task_done()

    def kirim_pesan(self, telepon, teks, tombol=None):
        nomor = format_nomor_whatsapp(telepon)
        if not nomor:
            return False
        nomor = "+" + nomor
        teks = self._susun_teks(teks, tombol)
        if not self._thread:
            return self._kirim_sekarang(nomor, teks)
        if self._pekerja is None:
            self._pekerja = threading.Thread(target=self._jalankan_pekerja, daemon=True)
            self._pekerja.start()
        self._antrean.put((nomor, teks))
        return True

    def tunggu_selesai(self):
        """Blok sampai semua pesan di antrean selesai diproses (berguna di tes/CLI)."""
        self._antrean.join()
