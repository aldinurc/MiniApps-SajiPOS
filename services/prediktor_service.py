"""Prediksi kebutuhan bahan baku besok + evaluasi malam + PO ke supplier via notifikasi.

Rumus: rata-rata pemakaian pada jenis hari yang sama (atau semua hari x pengali akhir
pekan/libur) + safety stock 20%. Statistik sederhana, bukan machine learning.
"""
import math
import uuid
from datetime import timedelta

from models import PurchaseOrder
from utils.prediksi import prediksi_kebutuhan


class PredictorService:
    def __init__(self, penyimpanan, notifier, bahan_service, riwayat_service,
                 kunci_untuk, hari_ini):
        self._p = penyimpanan
        self._notifier = notifier
        self._bahan = bahan_service
        self._riwayat = riwayat_service
        self._kunci_untuk = kunci_untuk
        self._hari_ini = hari_ini

    def _pakai_harian(self, kode, kunci=None, termasuk_hari_ini=False):
        batas = self._hari_ini.isoformat()
        hasil = []
        for r in self._riwayat.semua(kunci):
            if r["tanggal"] > batas or (r["tanggal"] == batas and not termasuk_hari_ini):
                continue
            if kode in r["per_bahan"]:
                hasil.append(r["per_bahan"][kode]["pakai"])
        return hasil

    def prediksi_bahan(self, bahan, tanggal_target, termasuk_hari_ini=False):
        kunci = self._kunci_untuk(tanggal_target)
        rata, pred, basis = prediksi_kebutuhan(
            self._pakai_harian(bahan.kode, kunci, termasuk_hari_ini),
            self._pakai_harian(bahan.kode, None, termasuk_hari_ini), kunci)
        pred = round(pred, 2)
        return {"kode": bahan.kode, "nama": bahan.nama, "satuan": bahan.satuan,
                "jenis_hari": kunci, "basis": basis, "rata_pakai": round(rata, 2),
                "prediksi": pred, "stok": round(bahan.stok, 2),
                "saran_beli": max(0, math.ceil((pred - bahan.stok) * 100 - 1e-9) / 100)}

    def prediksi_semua(self, tanggal_target, termasuk_hari_ini=False):
        return [self.prediksi_bahan(b, tanggal_target, termasuk_hari_ini)
                for b in self._bahan.daftar()]

    def evaluasi_malam(self, tanggal_target=None):
        """Bandingkan sisa stok vs prediksi besok; buat draft PO per supplier.
        Draft lama diganti, PO yang sudah disetujui/terkirim dibiarkan."""
        target = tanggal_target or (self._hari_ini + timedelta(days=1))
        per_supplier = {}
        for b in self._bahan.daftar():
            p = self.prediksi_bahan(b, target, termasuk_hari_ini=True)
            if b.supplier is None or not b.stok_kritis(p["prediksi"]):
                continue
            e = per_supplier.setdefault(b.supplier.id, {"supplier": b.supplier, "item": {}, "label": {}})
            e["item"][b.kode] = p["saran_beli"]
            e["label"][b.kode] = f"{b.nama} ({b.satuan})"
        pos = [PurchaseOrder("PO-" + uuid.uuid4().hex[:8].upper(), e["supplier"], e["item"], e["label"])
               for e in per_supplier.values()]
        sisa = [r for r in self._p.muat_koleksi("purchase_order") if r["status"] != "draft"]
        self._p.simpan_koleksi("purchase_order", sisa + [po.ke_dict() for po in pos])
        return pos

    def jalankan_malam(self, telepon_owner, teks_laporan):
        """Alur tutup toko: kirim laporan ke owner; bila stok kritis kirim juga alert + tombol PO."""
        pos = self.evaluasi_malam()
        self._notifier.kirim_pesan(telepon_owner, teks_laporan)
        if pos:
            baris = ["PERINGATAN STOK KRITIS untuk besok:"]
            for po in pos:
                baris.append(f"\n{po.supplier.nama} ({po.id}):")
                baris += [f"- {po.label[k]}: {j:g}" for k, j in po.item.items()]
            self._notifier.kirim_pesan(telepon_owner, "\n".join(baris),
                                       [f"Pesan ke Supplier: {po.id}" for po in pos])
        return pos

    def daftar_po(self):
        sup = self._bahan.daftar_supplier()
        return [PurchaseOrder.dari_dict(d, sup)
                for d in reversed(self._p.muat_koleksi("purchase_order"))]

    def setujui_po(self, id_po):
        """Owner menekan 'Pesan ke Supplier' -> PO dikirim ke WhatsApp supplier."""
        sup = self._bahan.daftar_supplier()
        catatan = self._p.muat_koleksi("purchase_order")
        for idx, d in enumerate(catatan):
            if d["id"] != id_po:
                continue
            po = PurchaseOrder.dari_dict(d, sup)
            po.setujui()
            if self._notifier.kirim_pesan(po.supplier.whatsapp, po.teks_whatsapp()):
                po.tandai_terkirim()
            catatan[idx] = po.ke_dict()
            self._p.simpan_koleksi("purchase_order", catatan)
            return po.status == "terkirim"
        raise KeyError(f"PO {id_po} tidak ditemukan")
