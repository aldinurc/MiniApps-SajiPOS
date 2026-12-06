"""Data awal (seed): menu + resep BOM, bahan baku, dan supplier.

Dipakai hanya saat file data belum ada; setelah itu owner mengubahnya lewat aplikasi.
"""
from models import Bahan, Makanan, Minuman, Supplier


def supplier_awal():
    return [Supplier("SUP01", "UD Pasar Segar", "081200000001"),
            Supplier("SUP02", "CV Minuman Nusantara", "081200000002")]


def bahan_awal():
    s1, s2 = supplier_awal()
    return [
        Bahan("BHN01", "Beras", "kg", 20, 13000, s1),
        Bahan("BHN02", "Daging ayam", "kg", 10, 38000, s1),
        Bahan("BHN03", "Telur", "butir", 120, 2200, s1),
        Bahan("BHN04", "Minyak goreng", "liter", 8, 18000, s1),
        Bahan("BHN05", "Bawang merah", "kg", 3, 35000, s1),
        Bahan("BHN06", "Cabai", "kg", 2, 60000, s1),
        Bahan("BHN07", "Kecap manis", "liter", 4, 25000, s1),
        Bahan("BHN08", "Bihun", "kg", 3, 20000, s1),
        Bahan("BHN09", "Teh", "kg", 1, 90000, s2),
        Bahan("BHN10", "Gula", "kg", 8, 16000, s2),
        Bahan("BHN11", "Jeruk", "kg", 6, 20000, s2),
        Bahan("BHN12", "Es batu", "kg", 20, 3000, s2),
    ]


def _r(bahan, jumlah):
    return {"bahan": bahan, "jumlah": jumlah}


def data_awal():
    """Menu awal. Resep = takaran bahan per 1 porsi."""
    return [
        Makanan("MKN01", "Nasi Goreng", 25000, 20, tingkat_pedas=2, resep=[
            _r("BHN01", 0.12), _r("BHN03", 1), _r("BHN05", 0.015),
            _r("BHN06", 0.01), _r("BHN07", 0.015), _r("BHN04", 0.02)]),
        Makanan("MKN02", "Soto Ayam", 22000, 15, tingkat_pedas=1, resep=[
            _r("BHN02", 0.1), _r("BHN08", 0.03), _r("BHN05", 0.01), _r("BHN04", 0.01)]),
        Makanan("MKN03", "Ayam Bakar", 30000, 10, tingkat_pedas=1, resep=[
            _r("BHN02", 0.25), _r("BHN07", 0.03), _r("BHN04", 0.02), _r("BHN01", 0.12)]),
        Minuman("MNM01", "Es Teh", 6000, 50, ukuran="M", resep=[
            _r("BHN09", 0.005), _r("BHN10", 0.02), _r("BHN12", 0.1)]),
        Minuman("MNM02", "Jus Jeruk", 12000, 30, ukuran="L", resep=[
            _r("BHN11", 0.3), _r("BHN10", 0.015), _r("BHN12", 0.08)]),
    ]
