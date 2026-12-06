"""Demo riwayat -> evaluasi -> prediksi bahan -> PO ke supplier.

Berjalan di folder sementara (data asli tidak berubah). Mensimulasikan 4 minggu penjualan,
lalu menjalankan evaluasi tutup toko seperti pukul 22.00.
"""
import shutil
import tempfile
from datetime import date, timedelta
from pathlib import Path

from data_awal import bahan_awal, data_awal, supplier_awal
from services import ConsoleMockNotifier, DataHarian, hitung_tagihan

folder = Path(tempfile.mkdtemp(prefix="resto_demo_"))
shutil.copy(Path("data") / "hari_libur.json", folder / "hari_libur.json")
notifier = ConsoleMockNotifier()


def buka(tanggal):
    return DataHarian(folder, tanggal, data_awal, bahan_awal, supplier_awal,
                      notifier=notifier, telepon_owner="081200000099")


mulai = date(2026, 11, 9)
for n in range(28):
    d = buka(mulai + timedelta(days=n))
    ramai = 2 if d.kunci == "hari_libur" else 1
    for kode, dasar in (("MKN01", 5), ("MKN02", 3), ("MNM01", 8)):
        porsi = dasar * ramai
        d.menu_svc.tambah_stok(kode, porsi)
        p = d.kasir.tambah_ke_meja(1 + n % 10, kode, porsi)
        d.bayar_svc.bayar(p.id, "TUNAI", hitung_tagihan(p.total)[2])
    d.bahan_svc.tambah_stok("BHN01", 2)

hari_ini = mulai + timedelta(days=32)
d = buka(hari_ini)
besok = hari_ini + timedelta(days=1)
print("Rata-rata per jenis hari:")
for k, r in d.evaluasi.rata_rata_per_jenis_hari().items():
    print(f"  {k:<8} {r['jumlah_hari']} hari | {r['rata_transaksi']:.1f} transaksi | "
          f"omzet {r['rata_omzet']:,.0f} | laba {r['rata_laba']:,.0f}")
print(f"\nPrediksi bahan baku {besok} ({d.kunci_untuk(besok)}):")
for p in d.evaluasi.prediksi_bahan(besok):
    if p["prediksi"]:
        print(f"  {p['nama']:<14} rata2 {p['rata_pakai']:>6g} -> prediksi {p['prediksi']:>6g} {p['satuan']:<6}"
              f"| sisa {p['stok']:>6g} | saran beli {p['saran_beli']:>5g}")
print("\n--- Evaluasi tutup toko 22.00 ---")
pos = d.evaluasi_malam()
for po in pos:
    d.predictor.setujui_po(po.id)
shutil.rmtree(folder)
