from datetime import datetime

from models import Pesanan, Transaksi
from utils import valid_metode, valid_uang

PAJAK = 0.10
SERVICE = 0.05


def hitung_tagihan(subtotal):
    service = int(subtotal * SERVICE)
    pajak = int(subtotal * PAJAK)
    return service, pajak, subtotal + service + pajak


class PembayaranService:
    def __init__(self, pesanan_service, on_ubah=None, inventory=None, dapur=None,
                 meja_service=None):
        self._pesanan_service = pesanan_service
        self._riwayat = []
        self._on_ubah = on_ubah
        self._inventory = inventory
        self._dapur = dapur
        self._meja = meja_service

    def bayar(self, id_pesanan, metode, uang):
        if not valid_metode(metode):
            raise ValueError("Metode harus TUNAI / QRIS / E-WALLET / DEBIT")
        if not valid_uang(uang):
            raise ValueError("Jumlah uang tidak valid")
        metode = metode.upper()
        pesanan = self._pesanan_service.get_pesanan(id_pesanan)
        if pesanan.status != Pesanan.STATUS_BARU or not pesanan.items:
            raise ValueError("Pesanan tidak dapat dibayar")

        subtotal = pesanan.total
        service, pajak, total = hitung_tagihan(subtotal)
        if uang < total:
            raise ValueError(f"Uang kurang: total Rp{total:,}")
        if metode != "TUNAI" and uang != total:
            raise ValueError(f"Pembayaran {metode} harus pas Rp{total:,} (nominal terkunci)")

        trx = Transaksi(pesanan, metode, subtotal, pajak, total, uang, service=service)
        pesanan.status = Pesanan.STATUS_LUNAS
        pesanan.waktu_bayar = trx.waktu
        self._riwayat.append(trx)
        if self._inventory:
            self._inventory.potong_dari_pesanan(pesanan)
        if self._meja:
            self._meja.atur_status(pesanan.nomor_meja, "Dimasak")
        if self._on_ubah:
            self._on_ubah()
        if self._dapur:
            self._dapur.notifikasi_pesanan_baru(pesanan)
        return trx

    def muat_riwayat(self, daftar_transaksi):
        self._riwayat = list(daftar_transaksi)

    def riwayat(self, tanggal=None):
        return [t for t in self._riwayat
                if tanggal is None or t.pesanan.tanggal == tanggal]
