
NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
NAMA_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
              "Jul", "Agu", "Sep", "Okt", "Nov", "Des")

KUNCI_DATA = ("hari_biasa", "hari_libur")
NAMA_FILE = {k: k for k in KUNCI_DATA}
LABEL_KUNCI = {"hari_biasa": "Hari Biasa", "hari_libur": "Hari Libur"}

KUNCI_LAMA = {"senin": "hari_biasa", "selasa": "hari_biasa", "rabu": "hari_biasa",
              "kamis": "hari_biasa", "jumat": "hari_biasa",
              "sabtu": "hari_libur", "holiday": "hari_libur"}


def nama_hari(tanggal):
    return NAMA_HARI[tanggal.weekday()]


def kunci_hari(tanggal, libur=None):
    if tanggal.weekday() >= 5 or tanggal.isoformat() in (libur or {}):
        return "hari_libur"
    return "hari_biasa"


def alasan_holiday(tanggal, libur=None):
    ket = (libur or {}).get(tanggal.isoformat())
    if ket:
        return ket
    if tanggal.weekday() == 6:
        return "Hari Minggu"
    return "Hari Sabtu" if tanggal.weekday() == 5 else None


def label_tanggal(tanggal):
    return (f"{NAMA_HARI[tanggal.weekday()]}, {tanggal.day:02d} "
            f"{NAMA_BULAN[tanggal.month - 1]} {tanggal.year}")
