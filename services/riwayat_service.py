from utils.kalender import KUNCI_DATA, LABEL_KUNCI, nama_hari


class RiwayatService:
    def __init__(self, penyimpanan):
        self._p = penyimpanan

    def simpan_ringkasan(self, kunci, ringkasan):
        data = self._p.muat_riwayat(kunci)
        daftar = [r for r in data.get("riwayat", []) if r["tanggal"] != ringkasan["tanggal"]]
        daftar.append(ringkasan)
        daftar.sort(key=lambda r: r["tanggal"])
        data.update({"jenis_hari": kunci, "hari": LABEL_KUNCI[kunci], "riwayat": daftar})
        self._p.simpan_riwayat(kunci, data)

    def semua(self, kunci=None):
        hasil = []
        for k in ([kunci] if kunci else KUNCI_DATA):
            if self._p.ada_riwayat(k):
                hasil += self._p.muat_riwayat(k).get("riwayat", [])
        return sorted(hasil, key=lambda r: r["tanggal"])

    @staticmethod
    def susun_ringkasan(tanggal, kunci, alasan, daftar_menu, daftar_bahan, transaksi,
                        stok_menu_hari, stok_bahan_hari):
        trx = [t for t in transaksi if t.pesanan.tanggal == tanggal]
        per_menu = {}
        for t in trx:
            for i in t.pesanan.items:
                e = per_menu.setdefault(i.menu.kode, {"nama": i.nama, "terjual": 0, "pendapatan": 0})
                e["terjual"] += i.jumlah
                e["pendapatan"] += i.subtotal
        for m in daftar_menu:
            e = per_menu.setdefault(m.kode, {"nama": m.nama, "terjual": 0, "pendapatan": 0})
            e["nama"] = m.nama
            sh = stok_menu_hari.get(m.kode, {"stok_awal": m.stok, "tambahan": 0, "koreksi": 0})
            e.update({"stok_awal": sh["stok_awal"], "tambahan": sh["tambahan"],
                      "koreksi": sh["koreksi"], "stok_akhir": m.stok})
        per_bahan = {}
        for b in daftar_bahan:
            sh = stok_bahan_hari.get(b.kode, {"stok_awal": b.stok, "pakai": 0, "restock": 0,
                                              "wastage": 0, "koreksi": 0})
            per_bahan[b.kode] = {"nama": b.nama, "satuan": b.satuan,
                                 "stok_awal": round(sh["stok_awal"], 4),
                                 "pakai": round(sh["pakai"], 4), "restock": round(sh["restock"], 4),
                                 "wastage": round(sh["wastage"], 4),
                                 "koreksi": round(sh["koreksi"], 4),
                                 "stok_akhir": round(b.stok, 4)}
        per_jam = {}
        for t in trx:
            jam = f"{t.waktu.hour:02d}"
            per_jam[jam] = per_jam.get(jam, 0) + 1
        return {"tanggal": tanggal.isoformat(), "jenis_hari": kunci, "hari": nama_hari(tanggal),
                "alasan_holiday": alasan, "jumlah_transaksi": len(trx),
                "per_jam": dict(sorted(per_jam.items())),
                "per_menu": per_menu, "per_bahan": per_bahan}
