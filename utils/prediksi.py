"""Rumus prediksi kebutuhan: pola hari (jenis hari sama: biasa / libur) + safety stock 20%.

Statistik sederhana, bukan machine learning.
"""
PENYANGGA = 1.2
MAKS_HARI = 8
PENGALI_HARI = {"hari_libur": 1.4}


def pengali_hari(kunci):
    return PENGALI_HARI.get(kunci, 1.0)


def prediksi_kebutuhan(riwayat_jenis, riwayat_semua, kunci_target):
    """riwayat_jenis / riwayat_semua: daftar pemakaian harian (terlama -> terbaru).

    Return (rata_rata, prediksi_dengan_penyangga, basis).
    """
    if riwayat_jenis:
        data = riwayat_jenis[-MAKS_HARI:]
        rata, basis = sum(data) / len(data), "jenis hari"
    elif riwayat_semua:
        data = riwayat_semua[-MAKS_HARI:]
        rata = sum(data) / len(data) * pengali_hari(kunci_target)
        basis = "semua hari"
    else:
        return 0.0, 0.0, "belum ada data"
    return rata, rata * PENYANGGA, basis
