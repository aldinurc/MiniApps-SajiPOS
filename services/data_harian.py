from datetime import date, timedelta

from models import MenuItem, Meja, Pesanan, Transaksi, menu_dari_dict
from services.bahan_service import BahanService
from services.dapur_service import DapurService
from services.evaluasi_service import EvaluasiService
from services.kasir_service import KasirService
from services.laporan_service import LaporanService
from services.meja_service import JUMLAH_MEJA, MejaService
from services.menu_service import MenuService
from services.pembayaran_service import PembayaranService
from services.penyimpanan_service import PenyimpananJSON
from services.pesanan_service import PesananService
from services.prediktor_service import PredictorService
from services.riwayat_service import RiwayatService
from services.shift_service import ShiftService
from services.whatsapp_service import ConsoleMockNotifier
from utils.kalender import KUNCI_DATA, LABEL_KUNCI, NAMA_FILE, alasan_holiday, kunci_hari

JAM_EVALUASI_MALAM = 22


def siapkan_file_awal(p, menu_default=None, bahan_default=None, supplier_default=None):
    awal = {
        "menu": [m.ke_dict() for m in (menu_default() if menu_default else [])],
        "bahan": [b.ke_dict() for b in (bahan_default() if bahan_default else [])],
        "supplier": [s.ke_dict() for s in (supplier_default() if supplier_default else [])],
        "meja": [Meja(n).ke_dict() for n in range(1, JUMLAH_MEJA + 1)],
    }
    for nama in ("menu", "bahan", "supplier", "meja", "laporan", "log_stok",
                 "purchase_order", "shift"):
        if not p.ada_koleksi(nama):
            p.simpan_koleksi(nama, awal.get(nama, []))
    for kunci in KUNCI_DATA:
        if not p.ada_riwayat(kunci):
            isi = {"jenis_hari": kunci, "hari": LABEL_KUNCI[kunci], "riwayat": []}
            if kunci == "hari_libur":
                isi.update({"cuti_bersama_ikut_holiday": True, "daftar": []})
            p.simpan_riwayat(kunci, isi)


class DataHarian:
    def __init__(self, folder=None, tanggal=None, menu_default=None, bahan_default=None,
                 supplier_default=None, notifier=None, telepon_owner=""):
        self.penyimpanan = PenyimpananJSON(folder) if folder is not None else PenyimpananJSON()
        self.tanggal = tanggal or date.today()
        self.penyimpanan.migrasi_format_lama()
        self.libur = self.penyimpanan.muat_libur()
        self.kunci = self.kunci_untuk(self.tanggal)
        self.alasan_holiday = alasan_holiday(self.tanggal, self.libur)
        self.notifier = notifier or ConsoleMockNotifier()
        self.telepon_owner = telepon_owner
        self._stok_menu_hari = {}
        self._stok_bahan_hari = {}
        self._evaluasi_malam_tanggal = None

        siapkan_file_awal(self.penyimpanan, menu_default, bahan_default, supplier_default)
        p = self.penyimpanan
        self.meja_svc = MejaService(p)
        self.bahan_svc = BahanService(p, pencatat=self._catat_bahan, on_ubah=self.simpan)
        self.pesanan_svc = PesananService(on_ubah=self.simpan, tanggal=self.tanggal,
                                          biaya_bahan=self.bahan_svc.biaya_satuan,
                                          meja_service=self.meja_svc)
        self.dapur = DapurService(self.pesanan_svc, self.meja_svc)
        self.bayar_svc = PembayaranService(self.pesanan_svc, on_ubah=self.simpan,
                                           inventory=self.bahan_svc, dapur=self.dapur,
                                           meja_service=self.meja_svc)
        self.kasir = KasirService(self.pesanan_svc, self.meja_svc)
        self.menu_svc = MenuService(self.pesanan_svc, pencatat_stok=self._catat_stok_menu,
                                    bahan_service=self.bahan_svc)
        self.shift_svc = ShiftService(p, self.bayar_svc)
        self.riwayat = RiwayatService(p)
        self.laporan_svc = LaporanService(p, self.riwayat, self.pesanan_svc)
        self.predictor = PredictorService(p, self.notifier, self.bahan_svc, self.riwayat,
                                          self.kunci_untuk, self.tanggal)
        self.evaluasi = EvaluasiService(self.riwayat, self.laporan_svc, self.pesanan_svc,
                                        self.predictor, self.kunci_untuk, self.tanggal)
        self._muat()

    @property
    def nama_file(self):
        return f"{NAMA_FILE[self.kunci]}.json"

    def kunci_untuk(self, tanggal):
        return kunci_hari(tanggal, self.libur)

    def _catat_stok_menu(self, kode, jenis, delta, stok_sebelum):
        e = self._stok_menu_hari.setdefault(
            kode, {"stok_awal": 0 if jenis == "menu_baru" else stok_sebelum,
                   "tambahan": 0, "koreksi": 0})
        e["koreksi" if jenis == "koreksi" else "tambahan"] += delta

    def _catat_bahan(self, kode, jenis, delta, stok_sebelum):
        e = self._stok_bahan_hari.setdefault(
            kode, {"stok_awal": 0 if jenis == "bahan_baru" else stok_sebelum,
                   "pakai": 0, "restock": 0, "wastage": 0, "koreksi": 0})
        if jenis == "auto_deduct":
            e["pakai"] += -delta
        elif jenis == "wastage":
            e["wastage"] += -delta
        elif jenis == "opname":
            e["koreksi"] += delta
        else:
            e["restock"] += delta

    def _muat(self):
        biaya = self.bahan_svc.biaya_satuan()
        menu = [menu_dari_dict(m) for m in self.penyimpanan.muat_koleksi("menu")]
        for m in menu:
            m.perbarui_hpp(biaya)
        self.pesanan_svc.muat_menu(menu)
        katalog = {m.kode: m for m in menu}

        def cari_menu(kode, nama, harga):
            return katalog.get(kode) or MenuItem(kode, nama, harga, 0)

        data = self.penyimpanan.muat_hari_ini()
        pesanan = [Pesanan.dari_dict(p, cari_menu) for p in data.get("pesanan", [])]
        by_id = {p.id: p for p in pesanan}
        transaksi = [Transaksi.dari_dict(t, by_id[t["id_pesanan"]])
                     for t in data.get("transaksi", []) if t["id_pesanan"] in by_id]
        stok_menu = data.get("stok_menu_hari", {})
        stok_bahan = data.get("stok_bahan_hari", {})
        tanggal_lama = data.get("tanggal_aktif")
        hari_baru = tanggal_lama != self.tanggal.isoformat()

        if tanggal_lama and hari_baru:
            self._tutup_hari_lama(date.fromisoformat(tanggal_lama), menu, pesanan,
                                  transaksi, stok_menu, stok_bahan)
            pesanan, transaksi, stok_menu, stok_bahan = [], [], {}, {}
            self._evaluasi_malam_tanggal = None
        else:
            self._evaluasi_malam_tanggal = data.get("evaluasi_malam")
        if not stok_menu:
            stok_menu = {m.kode: {"stok_awal": m.stok, "tambahan": 0, "koreksi": 0} for m in menu}
        if not stok_bahan:
            stok_bahan = {b.kode: {"stok_awal": b.stok, "pakai": 0, "restock": 0,
                                   "wastage": 0, "koreksi": 0} for b in self.bahan_svc.daftar()}
        self._stok_menu_hari, self._stok_bahan_hari = stok_menu, stok_bahan
        self.pesanan_svc.muat_pesanan(pesanan)
        self.bayar_svc.muat_riwayat(transaksi)
        if hari_baru:
            self.simpan()

    def _tutup_hari_lama(self, tanggal_lama, menu, pesanan, transaksi, stok_menu, stok_bahan):
        for p in pesanan:
            if p.status == Pesanan.STATUS_BARU:
                for i in p.items:
                    i.menu.tambah_stok(i.jumlah)
                p.status = Pesanan.STATUS_BATAL
        self.meja_svc.reset_semua()
        kunci_lama = self.kunci_untuk(tanggal_lama)
        alasan = alasan_holiday(tanggal_lama, self.libur)
        self.riwayat.simpan_ringkasan(kunci_lama, RiwayatService.susun_ringkasan(
            tanggal_lama, kunci_lama, alasan, menu, self.bahan_svc.daftar(), transaksi,
            stok_menu, stok_bahan))
        self.laporan_svc.simpan_laporan(LaporanService.susun_laporan(
            tanggal_lama, kunci_lama, alasan, transaksi, pesanan))
        self.penyimpanan.arsipkan(tanggal_lama, {
            "tanggal": tanggal_lama.isoformat(),
            "pesanan": [p.ke_dict() for p in pesanan],
            "transaksi": [t.ke_dict() for t in transaksi]})

    def ringkasan_hari_ini(self):
        return RiwayatService.susun_ringkasan(
            self.tanggal, self.kunci, self.alasan_holiday, self.pesanan_svc.daftar_menu(),
            self.bahan_svc.daftar(), self.bayar_svc.riwayat(),
            self._stok_menu_hari, self._stok_bahan_hari)

    def laporan_hari_ini(self):
        return LaporanService.susun_laporan(
            self.tanggal, self.kunci, self.alasan_holiday, self.bayar_svc.riwayat(),
            self.pesanan_svc.semua_pesanan())

    def simpan(self):
        self.penyimpanan.simpan_koleksi(
            "menu", [m.ke_dict() for m in self.pesanan_svc.daftar_menu()])
        self.penyimpanan.simpan_hari_ini({
            "tanggal_aktif": self.tanggal.isoformat(),
            "evaluasi_malam": self._evaluasi_malam_tanggal,
            "stok_menu_hari": self._stok_menu_hari,
            "stok_bahan_hari": self._stok_bahan_hari,
            "pesanan": [p.ke_dict() for p in
                        sorted(self.pesanan_svc.semua_pesanan(), key=lambda p: p.id)],
            "transaksi": [t.ke_dict() for t in self.bayar_svc.riwayat()]})
        self.riwayat.simpan_ringkasan(self.kunci, self.ringkasan_hari_ini())
        self.laporan_svc.simpan_laporan(self.laporan_hari_ini())

    def sudah_evaluasi_malam(self):
        return self._evaluasi_malam_tanggal == self.tanggal.isoformat()

    def waktunya_evaluasi_malam(self, sekarang):
        return sekarang.hour >= JAM_EVALUASI_MALAM and not self.sudah_evaluasi_malam()

    def evaluasi_malam(self):
        laporan = self.laporan_hari_ini()
        self.laporan_svc.simpan_laporan(laporan)
        pos = self.predictor.jalankan_malam(self.telepon_owner,
                                            LaporanService.teks_tutup_toko(laporan))
        self._evaluasi_malam_tanggal = self.tanggal.isoformat()
        self.simpan()
        return pos
