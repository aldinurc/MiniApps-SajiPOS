from pathlib import Path

try:
    import qrcode
except ImportError:
    qrcode = None


def qr_tersedia():
    return qrcode is not None


def url_pesan_meja(nomor_meja, base="http://localhost:8000/pesan"):
    return f"{base}?meja={nomor_meja}"


def simpan_qr(isi, path):
    if qrcode is None:
        return False
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    qrcode.make(isi).save(path)
    return True
