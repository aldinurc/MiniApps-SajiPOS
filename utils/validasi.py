METODE_BAYAR = ("TUNAI", "QRIS", "E-WALLET", "DEBIT")
JENIS_MENU = ("Makanan", "Minuman")
UKURAN_MINUMAN = ("M", "L")
STATION = ("Dapur Utama", "Bar")


def _int_asli(x):
    return isinstance(x, int) and not isinstance(x, bool)


def valid_kode(kode):
    """Kode menu: 3-6 karakter huruf/angka, contoh 'MKN01'."""
    return isinstance(kode, str) and kode.isalnum() and 3 <= len(kode) <= 6


def valid_jumlah(jumlah):
    return isinstance(jumlah, int) and 1 <= jumlah <= 99


def valid_meja(nomor):
    return isinstance(nomor, int) and 1 <= nomor <= 50


def valid_metode(metode):
    return isinstance(metode, str) and metode.upper() in METODE_BAYAR


def valid_uang(uang):
    return isinstance(uang, (int, float)) and uang > 0


def valid_nama(nama):
    return isinstance(nama, str) and 1 <= len(nama.strip()) <= 30


def valid_harga(harga):
    return _int_asli(harga) and 0 < harga <= 10_000_000


def valid_stok(stok):
    return _int_asli(stok) and 0 <= stok <= 9999


def valid_pedas(tingkat):
    return _int_asli(tingkat) and 0 <= tingkat <= 3


def valid_ukuran(ukuran):
    return ukuran in UKURAN_MINUMAN


def valid_jenis(jenis):
    return jenis in JENIS_MENU


def valid_station(station):
    return station in STATION


def valid_jumlah_bahan(jumlah):
    """Takaran / stok bahan baku: angka tidak negatif (boleh desimal)."""
    return (isinstance(jumlah, (int, float)) and not isinstance(jumlah, bool)
            and 0 <= jumlah <= 1_000_000)
